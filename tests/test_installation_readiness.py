"""Fault-injection and real HTTP checks for local installation safety."""
from pathlib import Path
import hashlib
import json
import os
import importlib.util
import subprocess
import sys
import socket
import tempfile
import threading
import unittest
from unittest.mock import patch
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from app.core import installation as I, release_package as R, update


def write(root,name,value):
    p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(value,encoding='utf-8')


def package(root,tag):
    for name in ['start.py','app/main.py','перевірки/напрями_екрана_03.py','app/core/рушій/напрями_екрана_03.py','перевірки/y0_factual_data_truth.py','docs/method.json']:
        write(root,name,tag+' '+name)
    files={p.relative_to(root).as_posix():R.sha(p) for p in root.rglob('*') if p.is_file()}
    manifest={'schema_version':2,'scope':'ALL_TRACKED_RELEASE_FILES','commit':tag,'files_sha256':files}
    write(root,'RELEASE_MANIFEST.json',json.dumps(manifest));write(root,'RELEASE_COMMIT.txt',tag)


def snapshot(root):
    return {p.relative_to(root).as_posix():p.read_bytes() for p in root.rglob('*') if p.is_file() and p.name!='.fieldfactor-runtime.lock'}


class ReleaseSafety(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.target=self.root/'installed';self.new=self.root/'package';self.backup=self.root/'backup'
        package(self.target,'a'*40);package(self.new,'b'*40)
        with socket.socket() as s:s.bind(('127.0.0.1',0));self.port=s.getsockname()[1]
        write(self.target,'налаштування.json',json.dumps({'порт':self.port,'відкривати_браузер':False}))
        write(self.target,'робота/farm/facts.json','private original')
        write(self.target,'runtime/python.exe','preserve runtime')
        write(self.target,'.git/HEAD','preserve git')

    def test_complete_update_keeps_private_state_and_verified_backup(self):
        before=snapshot(self.target)
        result=R.install(self.new,self.target,self.backup,'b'*40)
        self.assertEqual(result['state'],'INSTALLED')
        R.verify(self.target,'b'*40)
        for name in ['налаштування.json','робота/farm/facts.json','runtime/python.exe','.git/HEAD']:
            self.assertEqual((self.target/name).read_bytes(),before[name])
        self.assertEqual(snapshot(self.backup/'installation'),before)

    def test_failure_restores_old_program_without_rewriting_facts(self):
        before=snapshot(self.target)
        def fail(i):
            if i==2:raise OSError('injected disk failure')
        with self.assertRaisesRegex(OSError,'injected'):
            R.install(self.new,self.target,self.backup,'b'*40,_after_replace=fail)
        self.assertEqual(snapshot(self.target),before)
        self.assertEqual(json.loads((self.backup/'transaction.json').read_text())['state'],'ROLLED_BACK')

    def test_interruption_has_explicit_recovery(self):
        before=snapshot(self.target)
        def interrupt(i):
            if i==1:raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):
            R.install(self.new,self.target,self.backup,'b'*40,_after_replace=interrupt)
        self.assertTrue((self.target/'.fieldfactor-update-pending.json').exists())
        R.recover(self.target,self.backup)
        self.assertEqual(snapshot(self.target),before)

    def test_modified_missing_and_extra_dependency_rejected_before_writes(self):
        before=snapshot(self.target)
        for mode in ['changed','missing','extra']:
            file=self.new/'перевірки/y0_factual_data_truth.py';original=file.read_bytes()
            extra=self.new/'перевірки/obsolete.py'
            if mode=='changed':file.write_text('stale')
            elif mode=='missing':file.unlink()
            else:extra.write_text('stale executable')
            with self.assertRaises(ValueError):R.install(self.new,self.target,self.backup,'b'*40)
            self.assertEqual(snapshot(self.target),before)
            file.write_bytes(original)
            if extra.exists():extra.unlink()

    def test_recovery_refuses_damaged_backup_before_restoring_any_file(self):
        def interrupt(i):
            if i==1:raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):
            R.install(self.new,self.target,self.backup,'b'*40,_after_replace=interrupt)
        write(self.backup/'installation','app/main.py','damaged backup')
        before=snapshot(self.target)
        with self.assertRaisesRegex(ValueError,'backup mismatch'):
            R.recover(self.target,self.backup)
        self.assertEqual(snapshot(self.target),before)

    def test_external_data_path_requires_its_own_backup(self):
        write(self.target,'налаштування.json',json.dumps({'порт':self.port,'тека_результатів':str(self.root/'external')}))
        with self.assertRaisesRegex(ValueError,'External data'):
            R.install(self.new,self.target,self.backup,'b'*40)
        self.assertFalse(self.backup.exists())

    def test_runtime_mismatch_cannot_be_silently_accepted(self):
        write(self.new,'runtime/python.exe','tested portable runtime')
        runtime={'runtime/python.exe':R.sha(self.new/'runtime/python.exe')}
        write(self.new,R.RUNTIME_META,json.dumps(runtime))
        m=json.loads((self.new/R.META[0]).read_text());m['runtime_manifest_sha256']=R.sha(self.new/R.RUNTIME_META)
        write(self.new,R.META[0],json.dumps(m))
        with self.assertRaisesRegex(ValueError,'Runtime differs'):
            R.install(self.new,self.target,self.backup,'b'*40)
        self.assertFalse(self.backup.exists())

    def test_paths_and_wrong_release_fail_closed(self):
        for name in ['../outside','/absolute','робота/facts.json','runtime/python.exe','налаштування.json','app/../../outside','C:/outside']:
            with self.assertRaises(ValueError):R.safe_file(self.target,name)
        with self.assertRaises(ValueError):R.install(self.new,self.target,self.backup,'c'*40)
        with self.assertRaises(ValueError):R.install(self.new,self.target,self.target/'backup','b'*40)

    def test_process_lock_and_busy_port_prevent_install(self):
        with I.installation_lock(self.target):
            with self.assertRaises(RuntimeError):R.install(self.new,self.target,self.backup,'b'*40)
        with socket.socket() as s:
            s.bind(('127.0.0.1',self.port));s.listen()
            with self.assertRaises(RuntimeError):R.install(self.new,self.target,self.backup,'b'*40)
        self.assertFalse(self.backup.exists())

    def test_old_update_button_cannot_partially_replace_files(self):
        before=snapshot(self.target)
        with patch.object(update,'_запит',side_effect=AssertionError('must not download')):
            self.assertEqual(update.поставити(str(self.target),{},'1')['стан'],'CONTROLLED_PACKAGE_REQUIRED')
        self.assertEqual(snapshot(self.target),before)


class BuildSafety(unittest.TestCase):
    def test_complete_build_excludes_local_state_and_keeps_external_modules(self):
        source_file=Path(__file__).resolve().parents[1]/'setup/build_release.py'
        spec=importlib.util.spec_from_file_location('build_release_test',source_file)
        builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);source=root/'source';runtime=root/'runtime';target=root/'build'
            for name in ['start.py','app/main.py','перевірки/напрями_екрана_03.py','app/core/рушій/напрями_екрана_03.py','перевірки/y0_factual_data_truth.py','docs/method.json','налаштування.json','.claude/launch.json','.codex/settings.json']:
                write(source,name,'fixture')
            write(runtime,'python.exe','synthetic runtime for packaging test')
            def git(*args):subprocess.run(['git','-C',str(source),*args],check=True,capture_output=True)
            git('init');git('add','.');git('-c','user.name=Test','-c','user.email=test@example.invalid','commit','-m','fixture')
            result=builder.build(source,target,runtime);R.verify(target,result['commit'])
            self.assertEqual(len(result['files_sha256']),6)
            self.assertTrue((target/'перевірки/y0_factual_data_truth.py').is_file())
            for name in ['налаштування.json','.claude','.codex']:self.assertFalse((target/name).exists())
            write(source,'робота/private.json','never package');git('add','.')
            git('-c','user.name=Test','-c','user.email=test@example.invalid','commit','-m','bad fixture')
            with self.assertRaisesRegex(ValueError,'Private/local state'):
                builder.build(source,root/'rejected',runtime)
            self.assertFalse((root/'rejected').exists())


class StartupSafety(unittest.TestCase):
    def test_reuses_only_matching_installation(self):
        from app import main
        with tempfile.TemporaryDirectory() as temporary:
            base=Path(temporary);settings={'відкривати_браузер':False}
            write(base,'налаштування.json',json.dumps(settings))
            payload=I.identity(base,settings)
            class Handler(BaseHTTPRequestHandler):
                def do_GET(self):
                    self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(json.dumps(payload).encode())
                def log_message(self,*args):pass
            server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with patch.dict(os.environ,PORT=str(server.server_port)):
                    with patch.object(main,'_запустити_під_замком',side_effect=AssertionError('must reuse')):
                        main.запустити(str(base))
                    payload['installation_root']='another installation'
                    with self.assertRaisesRegex(RuntimeError,'Порт .* зайнятий'):
                        main.запустити(str(base))
                self.assertNotEqual(I.identity(base,settings)['installation_root'],payload['installation_root'])
            finally:server.shutdown();server.server_close();thread.join()

    def test_pending_update_prevents_start(self):
        from app import main
        with tempfile.TemporaryDirectory() as temporary:
            write(Path(temporary),'.fieldfactor-update-pending.json','{}')
            with self.assertRaisesRegex(RuntimeError,'перерване'):main.запустити(temporary)


if __name__=='__main__':unittest.main()

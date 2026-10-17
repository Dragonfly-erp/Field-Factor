#!/usr/bin/env python3
"""Validate SHA manifest, no missing files, two fully-preserved source ZIPs.
Read-only; zero product writes/network access. Run: python VERIFY_COMPLETE_PACKAGE.py
"""
from __future__ import annotations
import hashlib,sys,json,zipfile
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()

def check():
    manifest={}
    for raw in (ROOT/'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines():
        if not raw.strip() or raw.startswith('#'):continue
        d,rel=raw.split('  ',1)
        pos=PurePosixPath(rel)
        assert not pos.is_absolute() and '..' not in pos.parts and '\\' not in rel,'Unsafe pathname'
        assert rel not in manifest,'Duplicate manifest pathname'
        manifest[rel]=d
        p=ROOT/rel
        assert p.is_file(),f'Missing: {rel}'
        assert sha(p.read_bytes())==d,f'SHA mismatch: {rel}'
    actual={p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file()}
    assert actual==set(manifest)|{'SHA256SUMS.txt'},f'Unmanifested/missing files {list(actual.symmetric_difference(set(manifest)|{"SHA256SUMS.txt"}))[:8]}'
    receipts=json.loads((ROOT/'machine/SOURCE_BYTE_IDENTITIES.json').read_text(encoding='utf-8'))
    details=[]
    for key,folder in [('source_R2_2_archive','PREVIOUS_R2_2'),('source_G01_G02_archive','PREVIOUS_G01_G02')]:
        r=receipts[key]; p=ROOT/r['path']
        assert sha(p.read_bytes())==r['sha256']
        with zipfile.ZipFile(p) as z:
            assert z.testzip() is None
            infos=[i for i in z.infolist() if not i.is_dir()]
            assert len(infos)==r['file_count']
            originals={i.filename for i in infos}
            expanded={p.relative_to(ROOT/folder).as_posix() for p in (ROOT/folder).rglob('*') if p.is_file()}
            assert expanded==originals, f'{folder}: expanded paths differ'
            for i in infos:
                assert sha((ROOT/folder/i.filename).read_bytes())==sha(z.read(i)),f'Original file changed: {folder}/{i.filename}'
        details.append({'archive':p.name,'files_preserved':len(infos),'sha256':r['sha256']})
    rr=receipts['r2_numeric_rules'];gr=receipts['g01_g02_rules']
    assert sha((ROOT/rr['path']).read_bytes())==rr['sha256']
    assert sha((ROOT/gr['path']).read_bytes())==gr['sha256']
    approval=json.loads((ROOT/'machine/OWNER_NUMERIC_APPROVAL.json').read_text(encoding='utf-8'))
    assert approval['decision_status']=='OWNER_APPROVED_EXPERT_LOW'
    assert set(approval['decision_ids'])=={'OC-01','OC-02','OC-03','G01','G02'}
    assert not approval['semantics']['github_merge_authorized'] and not approval['semantics']['deploy_authorized']
    return {'status':'PASS','manifest_verified_files':len(manifest),'original_source_archives':details,'numeric_approval':'OWNER_APPROVED_EXPERT_LOW','product_runtime_tests':'NOT_RUN'}

if __name__=='__main__':
    try:print(json.dumps(check(),ensure_ascii=False,indent=2))
    except Exception as e:print(json.dumps({'status':'FAIL','error':str(e)},ensure_ascii=False));sys.exit(1)

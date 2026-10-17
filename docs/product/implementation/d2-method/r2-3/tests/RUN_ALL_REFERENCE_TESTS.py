#!/usr/bin/env python3
"""Run three already available original numeric/guard suites + Owner overlay checks.
Original 183 files NEVER modified: mutable baseline test reports go to temp copy.
No GitHub, no farm data and no browser involved.
"""
from __future__ import annotations
import os,sys,json,shutil,tempfile,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'PREVIOUS_R2_2/PREVIOUS_PACKAGE/D2_R2_1_CONTEXT_EXTENSION_2026-10-17/BASELINE_R2'
GUARD=ROOT/'PREVIOUS_G01_G02/tests/run_guards.py'
OWNER=ROOT/'tests/VERIFY_APPROVAL_AND_NUMERICS.py'

def call(path,env=None):
    e=dict(os.environ,PYTHONDONTWRITEBYTECODE='1')
    if env:e.update(env)
    p=subprocess.run([sys.executable,'-B',str(path)],env=e,capture_output=True,text=True,timeout=180)
    if p.returncode:
        print(json.dumps({'script':str(path),'status':'FAIL','stdout':p.stdout[-4000:],'stderr':p.stderr[-2000:]},ensure_ascii=False))
        raise RuntimeError('Reference test failure: '+str(path))
    return json.loads(p.stdout.strip().splitlines()[-1])

def main():
    # The two numeric tests write JSON into checks/: run them only on a temporary copy.
    with tempfile.TemporaryDirectory(prefix='fieldfactor-r2-approved-reference-') as tmp:
        t=Path(tmp)/'baseline_r2'; shutil.copytree(BASE,t)
        numeric=call(t/'checks/check_numeric.py')
        behavior=call(t/'checks/check_behavior.py')
    guard=call(GUARD)
    owner=call(OWNER)
    assert numeric['status']==behavior['status']==guard['status']==owner['status']=='PASS'
    assert numeric['vectors']==24 and numeric['numeric_assertions']==512
    assert behavior['behavior_assertions']==731
    assert guard['expected_behavior_cases']==27 and guard['total_assertions']==33
    assert owner['checks']>=46
    res={'status':'PASS','owner_numeric_approval':'APPROVED_EXPERT_LOW',
         'r2_numeric_vectors':numeric['vectors'],'r2_numeric_assertions':numeric['numeric_assertions'],
         'r2_behavior_assertions':behavior['behavior_assertions'],
         'g01_g02_synthetic_cases':guard['expected_behavior_cases'],
         'g01_g02_assertions':guard['total_assertions'],
         'owner_binding_checks':owner['checks'],
         'full_fieldfactor_runtime_tests':'NOT_RUN',
         'real_farm_source_tests':'NOT_RUN',
         'browser':'NOT_RUN',
         'merge':'NOT_AUTHORIZED', 'deploy':'NOT_AUTHORIZED',
         'original_files_modified':False}
    print(json.dumps(res,ensure_ascii=False,indent=2));return 0

if __name__=='__main__':
    try:sys.exit(main())
    except Exception as e:print(json.dumps({'status':'FAIL','error':str(e)},ensure_ascii=False));sys.exit(1)

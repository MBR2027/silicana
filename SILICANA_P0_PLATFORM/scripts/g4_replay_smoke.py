"""Prove two-stage API transaction and restart persistence with TEST FIXTURES.
This is not a generative AI demonstration or silicon design qualification.
"""
from __future__ import annotations
import json
import os
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'services/api'),str(ROOT/'scripts'),str(ROOT/'sds-core/src')]
from fastapi.testclient import TestClient
from app import app
from db_migrate import migrate
from test_progressive import STAGE1,STAGE2,submit

migrate();client=TestClient(app)
initial=client.get('/api/v1/projects/sw1/sds').json()
assert not any(initial['authorizations'].values())
r=client.post('/api/v1/projects/sw1/progressive/sessions');assert r.status_code==201,r.text
session=r.json()['session_id'];url=f'/api/v1/projects/sw1/progressive/sessions/{session}'
response=client.post(url+'/stage1',json=submit(deepcopy(STAGE1)));assert response.status_code==201,response.text
stage2=deepcopy(STAGE2);stage2['upstream_candidate_sha256']=response.json()['candidate_sha256']
response=client.post(url+'/stage2',json=submit(stage2));assert response.status_code==201,response.text
current=client.get(url).json()
assert current['stage']=='COMPLETE_UNREVIEWED'
assert current['generative_ai_demonstrated'] is False
assert current['writeback_authorized'] is False
assert current['stage2']['validated']['upstream_candidate_sha256']==current['stage1']['validated']['candidate_sha256']
assert client.get('/api/v1/projects/sw1/sds').json()['file_sha256']==initial['file_sha256']
# Explicit second process opens the same existing database and re-verifies event integrity.
script=("import json; from app import app; from fastapi.testclient import TestClient; "
       f"r=TestClient(app).get('{url}');assert r.status_code==200,r.text; "
       "assert r.json()['stage']=='COMPLETE_UNREVIEWED'; "
       "assert r.json()['generative_ai_demonstrated'] is False;print('CROSS_PROCESS_READBACK_PASS')")
env=os.environ.copy();env['PYTHONPATH']=os.pathsep.join([str(ROOT/'services/api'),str(ROOT/'sds-core/src'),str(ROOT/'scripts')])
p=subprocess.run([sys.executable,'-c',script],env=env,text=True,capture_output=True)
assert p.returncode==0,p.stdout+p.stderr
print(json.dumps({'result':'RESEARCH_WORKFLOW_FIXTURE_PASS','session_id':session,
                  'stage1_sha256':current['stage1']['validated']['candidate_sha256'],
                  'stage2_sha256':current['stage2']['validated']['candidate_sha256'],
                  'cross_process_readback':p.stdout.strip(),'ai_generated':False,
                  'independent_semantic_qa':False,'sds_unchanged':True},indent=2))

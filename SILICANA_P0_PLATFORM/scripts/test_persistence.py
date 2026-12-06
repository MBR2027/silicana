"""Isolated SQLite executable qualification of explicit schema and evidence export/restore."""
import json,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'sds-core/src'
API=ROOT/'services/api'
def cli(args,db,check=True):
 env=os.environ.copy();env.update(SILICANA_MODE='internal',SILICANA_DB_URL='sqlite:///'+str(db),PYTHONPATH=str(API)+os.pathsep+str(SRC))
 return subprocess.run([sys.executable,*args],cwd=ROOT,env=env,text=True,capture_output=True,check=check)
with tempfile.TemporaryDirectory() as tmp:
 base=Path(tmp);origin=base/'origin.db';target=base/'target.db';backup=base/'backup.json'
 assert 'CREATED' in cli(['scripts/db_migrate.py'],origin).stdout
 assert 'ALREADY_CURRENT' in cli(['scripts/db_migrate.py'],origin).stdout
 assert 'CREATED' in cli(['scripts/db_migrate.py'],target).stdout
 add='''from fastapi.testclient import TestClient
from app import app
c=TestClient(app)
pin=c.get('/api/v1/projects/sw1/sds').json()['engineering_digest']
r=c.post('/api/v1/projects/sw1/proposals',json={'parent_engineering_digest':pin,'scope_id':'SUBSYS:INGRESS','field_path':'node.name','proposed_value':'Export-restore candidate','rationale':'offline test'})
assert r.status_code==201,r.text
print(r.json()['id'])'''
 pid=cli(['-c',add],origin).stdout.strip()
 assert pid
 assert 'EXPORTED 1 proposals, 1 events' in cli(['scripts/research_archive.py','backup',str(backup)],origin).stdout
 tampered=base/'tampered.json';obj=json.loads(backup.read_text());obj['data']['proposals'][0]['payload']['proposed_value']='FORGED';tampered.write_text(json.dumps(obj))
 result=cli(['scripts/research_archive.py','restore',str(tampered)],target,False)
 assert result.returncode!=0 and 'ARCHIVE_HASH_MISMATCH' in result.stderr,result.stderr
 assert 'RESTORED 1 proposals, 1 events' in cli(['scripts/research_archive.py','restore',str(backup)],target).stdout
 read='''from fastapi.testclient import TestClient
from app import app
c=TestClient(app)
p=c.get('/api/v1/projects/sw1/proposals')
e=c.get('/api/v1/projects/sw1/events')
assert p.status_code==200 and e.status_code==200
assert len(p.json())==1 and len(e.json())==1
assert p.json()[0]['record']['proposed_value']=='Export-restore candidate'
print('RESTORE_READBACK_PASS')'''
 assert 'RESTORE_READBACK_PASS' in cli(['-c',read],target).stdout
 # Re-import must be blocked.
 fail=cli(['scripts/research_archive.py','restore',str(backup)],target,False)
 assert fail.returncode!=0 and 'RESTORE_TARGET_NOT_EMPTY' in fail.stderr
 print('PERSISTENCE_TEST_PASS: schema version, idempotent migration, backup, reject tamper, restore, readback, reject overwrite')

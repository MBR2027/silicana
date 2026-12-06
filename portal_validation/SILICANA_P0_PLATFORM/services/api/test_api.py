import json
import os
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from engineering import engineering_digest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'services/api'))
sys.path.insert(0,str(ROOT/'sds-core/src'))
from app import app, PARENT
# Explicit bootstrap for research regression; production callers run db_migrate.py.
from db_migrate import migrate
migrate()

class StudioTests(unittest.TestCase):
    def setUp(self):self.client=TestClient(app)
    def test_parent_valid_research_only(self):
        r=self.client.get('/api/v1/projects/sw1/sds');self.assertEqual(r.status_code,200)
        d=r.json();self.assertEqual(len(d['nodes']),26);self.assertEqual(len(d['edges']),25)
        self.assertEqual(d['maturity'],'EXPLORATION');self.assertFalse(any(d['authorizations'].values()))
        self.assertEqual(d['engineering_digest'],engineering_digest(json.loads(PARENT.read_text())))
    def test_scope_uses_real_graph(self):
        self.assertEqual(self.client.get('/api/v1/projects/sw1/scopes/SUBSYS:INGRESS').status_code,200)
        self.assertEqual(self.client.get('/api/v1/projects/sw1/scopes/MISSING').status_code,404)
    def test_proposal_persists_and_parent_does_not_change(self):
        source=PARENT.read_bytes();pin=self.client.get('/api/v1/projects/sw1/sds').json()['engineering_digest']
        p={'parent_engineering_digest':pin,'scope_id':'SUBSYS:INGRESS','field_path':'node.name','proposed_value':'Ingress Lab Candidate','rationale':'Research naming experiment'}
        r=self.client.post('/api/v1/projects/sw1/proposals',json=p)
        self.assertEqual(r.status_code,201,r.text)
        v=r.json();self.assertEqual(v['status'],'PROPOSED'); self.assertEqual(PARENT.read_bytes(),source)
        read=self.client.get('/api/v1/projects/sw1/proposals/'+v['id']);self.assertEqual(read.status_code,200)
        self.assertEqual(read.json()['record_sha256'],v['record_sha256'])
        self.assertTrue(any(e['proposal_id']==v['id'] for e in self.client.get('/api/v1/projects/sw1/events').json()))
    def test_scoped_requirement_intake_is_durable_and_not_sds(self):
        source=PARENT.read_bytes()
        pin=self.client.get('/api/v1/projects/sw1/sds').json()['engineering_digest']
        req={'parent_engineering_digest':pin,'scope_id':'SUBSYS:INGRESS',
            'field_path':'research.requirement_note',
            'proposed_value':'Ingress classification latency target requires customer clarification.',
            'rationale':'Customer-zero functional contract discovery'}
        response=self.client.post('/api/v1/projects/sw1/proposals',json=req)
        self.assertEqual(response.status_code,201,response.text)
        result=response.json()
        self.assertEqual(result['status'],'PROPOSED')
        self.assertIsNone(result['record']['candidate_engineering_digest'])
        self.assertEqual(result['record']['authority'],'NONE')
        self.assertEqual(result['record']['validation_scope'],'RESEARCH_NOTE_ONLY_NOT_CANONICAL_SDS_AMENDMENT')
        read=self.client.get('/api/v1/projects/sw1/proposals/'+result['id'])
        self.assertEqual(read.status_code,200)
        self.assertEqual(read.json()['record']['proposed_value'],req['proposed_value'])
        self.assertEqual(source,PARENT.read_bytes())
        bad=self.client.post('/api/v1/projects/sw1/proposals',json={**req,'scope_id':'MISSING'})
        self.assertEqual(bad.status_code,404)
        bad=self.client.post('/api/v1/projects/sw1/proposals',json={**req,'field_path':'authorizations.dispatch'})
        self.assertEqual(bad.status_code,403)
        bad=self.client.post('/api/v1/projects/sw1/proposals',json={**req,'parent_engineering_digest':'0'*64})
        self.assertEqual(bad.status_code,409)

    def test_invalid_requests_denied(self):
        pin=self.client.get('/api/v1/projects/sw1/sds').json()['engineering_digest']
        p={'parent_engineering_digest':pin,'scope_id':'SUBSYS:INGRESS','field_path':'node.name','proposed_value':'x','rationale':'test'}
        self.assertEqual(self.client.post('/api/v1/projects/sw1/proposals',json={**p,'parent_engineering_digest':'f'*64}).status_code,409)
        self.assertEqual(self.client.post('/api/v1/projects/sw1/proposals',json={**p,'field_path':'authorizations.dmc_dispatch'}).status_code,403)
        self.assertEqual(self.client.post('/api/v1/projects/sw1/proposals',json={**p,'status':'ACCEPTED'}).status_code,422)
        self.assertEqual(self.client.post('/api/v1/projects/sw1/proposals',json={**p,'scope_id':'UNKNOWN'}).status_code,404)
    def test_reject_tampered_parent_file(self):
        from unittest.mock import patch
        import app as api
        with tempfile.TemporaryDirectory() as tmp:
            tampered=Path(tmp)/'parent.json'
            obj=json.loads(PARENT.read_text());obj['nodes'][0]['name']='TAMPERED'
            tampered.write_text(json.dumps(obj))
            with patch.object(api,'PARENT',tampered):
                self.assertEqual(self.client.get('/api/v1/projects/sw1/sds').status_code,409)
                self.assertEqual(self.client.get('/api/v1/health').status_code,409)

    def test_api_readback_in_new_python_process(self):
        pin=self.client.get('/api/v1/projects/sw1/sds').json()['engineering_digest']
        p={'parent_engineering_digest':pin,'scope_id':'SUBSYS:MGMT','field_path':'node.name',
           'proposed_value':'Management research note','rationale':'Restart persistence test'}
        resp=self.client.post('/api/v1/projects/sw1/proposals',json=p)
        self.assertEqual(resp.status_code,201,resp.text)
        identifier=resp.json()['id']
        command='from fastapi.testclient import TestClient; from app import app; import json; import sys; r=TestClient(app).get("/api/v1/projects/sw1/proposals/"+sys.argv[1]); print(json.dumps(r.json())); sys.exit(0 if r.status_code==200 else 2)'
        env=os.environ.copy();env['PYTHONPATH']=str(ROOT/'services/api')+os.pathsep+str(ROOT/'sds-core/src')
        proc=subprocess.run([sys.executable,'-c',command,identifier],cwd=ROOT,env=env,text=True,capture_output=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        self.assertEqual(json.loads(proc.stdout)['id'],identifier)

    def test_health(self):
        self.assertFalse(self.client.get('/api/v1/health').json()['paid_ai_enabled'])

class BrowserBackendTests(unittest.TestCase):
    def setUp(self): self.client=TestClient(app)
    def test_ui_assets_from_real_server(self):
        page=self.client.get('/')
        self.assertEqual(page.status_code,200)
        self.assertIn('studio.js',page.text)
        self.assertIn('default-src',page.headers['content-security-policy'])
        for url in ['/studio/studio.js','/studio/studio.css','/studio/vendor/react.production.min.js','/studio/vendor/react-dom.production.min.js']:
            self.assertEqual(self.client.get(url).status_code,200,url)
    def test_list_proposals_reads_research_database(self):
        r=self.client.get('/api/v1/projects/sw1/proposals')
        self.assertEqual(r.status_code,200)
        self.assertIsInstance(r.json(),list)
        self.assertTrue(all(p['status'] in ('PROPOSED','INVALID') for p in r.json()))
    def test_list_events_and_proposals_are_consistent(self):
        pin=self.client.get('/api/v1/projects/sw1/sds').json()['engineering_digest']
        response=self.client.post('/api/v1/projects/sw1/proposals',json={
            'parent_engineering_digest':pin,'scope_id':'SUBSYS:INGRESS','field_path':'node.name',
            'proposed_value':'Named Candidate UI','rationale':'UI list persistence proof'})
        self.assertEqual(response.status_code,201)
        identifier=response.json()['id']
        records=self.client.get('/api/v1/projects/sw1/proposals').json()
        self.assertTrue(any(p['id']==identifier for p in records))
        events=self.client.get('/api/v1/projects/sw1/events').json()
        self.assertTrue(any(e['proposal_id']==identifier for e in events))

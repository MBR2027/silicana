"""Research note -> schema checked SDS candidate, without authority or parent mutation."""
import json
import sys
import unittest
from pathlib import Path
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'services/api'))
sys.path.insert(0, str(ROOT/'sds-core/src'))
sys.path.insert(0, str(ROOT/'scripts'))
from app import app, PARENT, digest_obj
from db_migrate import migrate
from engineering import engineering_digest
from unified_sds import validate
migrate()

class CandidatePreparationTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.before = PARENT.read_bytes()
        self.pin = self.client.get('/api/v1/projects/sw1/sds').json()['engineering_digest']
    def note(self):
        r = self.client.post('/api/v1/projects/sw1/proposals', json={
            'parent_engineering_digest': self.pin, 'scope_id': 'SUBSYS:INGRESS',
            'field_path': 'research.requirement_note',
            'proposed_value': 'Accepted ingress beats shall not be lost or duplicated under backpressure.',
            'rationale': 'Customer-zero candidate; boundaries and proof remain unresolved.'})
        self.assertEqual(r.status_code,201,r.text)
        return r.json()
    def test_research_candidate_snapshot_is_schema_valid_and_unapproved(self):
        n = self.note()
        r = self.client.post(f"/api/v1/projects/sw1/proposals/{n['id']}/sds-candidate")
        self.assertEqual(r.status_code,201,r.text)
        v = r.json()
        self.assertEqual(v['status'], 'PROPOSED')
        rec=v['record']; snap=rec['candidate_snapshot']
        self.assertEqual(rec['source_proposal_id'],n['id'])
        self.assertEqual(rec['validation_scope'],'CANONICAL_SDS_SCHEMA_CANDIDATE_ONLY')
        self.assertEqual(rec['semantic_qualification'],'NOT_PERFORMED')
        self.assertEqual(rec['authority'],'NONE')
        self.assertEqual(rec['validation_issues'],validate(snap))
        self.assertFalse([i for i in validate(snap) if i.get('severity')=='ERROR'])
        self.assertEqual(snap['engineering_digest'],engineering_digest(snap))
        self.assertFalse(any(snap['authorizations'].values()))
        self.assertEqual(snap['maturity'],'EXPLORATION')
        self.assertEqual(rec['candidate_snapshot_sha256'],digest_obj(snap))
        self.assertEqual(len(snap['nodes']),27)
        self.assertEqual(len(snap['edges']),26)
        self.assertEqual(self.before,PARENT.read_bytes())
        response=self.client.get('/api/v1/projects/sw1/proposals/'+v['id'])
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()['record']['candidate_snapshot_sha256'],rec['candidate_snapshot_sha256'])
        events=self.client.get('/api/v1/projects/sw1/events').json()
        self.assertTrue(any(e['proposal_id']==v['id'] and e['kind']=='RESEARCH_SDS_REQUIREMENT_CANDIDATE_PREPARED' for e in events))
        repeat=self.client.post(f"/api/v1/projects/sw1/proposals/{n['id']}/sds-candidate")
        self.assertEqual(repeat.status_code,201)
        self.assertTrue(repeat.json()['already_prepared'])
        self.assertEqual(repeat.json()['id'],v['id'])
    def test_reject_nonrequirement_and_tampering_and_bad_ids(self):
        self.assertEqual(self.client.post('/api/v1/projects/sw1/proposals/missing/sds-candidate').status_code,404)
        r=self.client.post('/api/v1/projects/sw1/proposals',json={
            'parent_engineering_digest':self.pin,'scope_id':'SUBSYS:INGRESS',
            'field_path':'node.name','proposed_value':'Ingress Lab', 'rationale':'research'})
        self.assertEqual(r.status_code,201)
        self.assertEqual(self.client.post('/api/v1/projects/sw1/proposals/'+r.json()['id']+'/sds-candidate').status_code,422)
        self.assertEqual(self.before,PARENT.read_bytes())

if __name__ == '__main__': unittest.main()

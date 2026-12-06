import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import app, E1_DIR, load_e1_evidence, PARENT
from db_migrate import migrate
import app as api

class E1ResearchBridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): migrate()
    def setUp(self):self.client=TestClient(app)
    def test_read_only_evidence_has_no_authority(self):
        response=self.client.get('/api/v1/projects/sw1/e1/research')
        self.assertEqual(response.status_code,200,response.text)
        data=response.json()
        self.assertEqual(data['authority'],'NO_AUTHORITY_GRANTED')
        self.assertFalse(data['sds_writeback_authorized'])
        self.assertFalse(data['rtl_authorized'])
        self.assertFalse(data['generative_ai_demonstrated'])
        self.assertEqual(data['semantic_qualification_status'],'STRUCTURAL_ONLY_CANDIDATE')
        self.assertGreaterEqual(len(data['options']),2)
    def test_traceability_pinned(self):
        summary=self.client.get('/api/v1/projects/sw1/e1/research').json()
        r=self.client.get('/api/v1/projects/sw1/e1/traceability')
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(summary['contract_digest'],r.json()['contract_digest'])
    def test_changed_evidence_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            import shutil
            target=Path(tmp)/'e1_ab'
            shutil.copytree(E1_DIR,target)
            p=target/'microarch/alternatives.json'
            p.write_text(p.read_text().replace('Registered-read FIFO','unverified claim'))
            with patch.object(api,'E1_DIR',target):
                self.assertEqual(self.client.get('/api/v1/projects/sw1/e1/research').status_code,409)
    def test_changed_pin_rejected_even_with_refreshed_file_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            import hashlib,shutil
            target=Path(tmp)/'e1_ab';shutil.copytree(E1_DIR,target)
            f=target/'microarch/selected_proposal.json'
            proposal=json.loads(f.read_text());proposal['parent_pin']['engineering_digest']='0'*64
            f.write_text(json.dumps(proposal))
            m=target/'SOURCE_PIN.json';manifest=json.loads(m.read_text())
            manifest['file_sha256']['microarch/selected_proposal.json']=hashlib.sha256(f.read_bytes()).hexdigest()
            m.write_text(json.dumps(manifest))
            with patch.object(api,'E1_DIR',target):
                self.assertEqual(self.client.get('/api/v1/projects/sw1/e1/research').status_code,409)
    def test_research_endpoints_have_no_write_methods(self):
        self.assertEqual(self.client.post('/api/v1/projects/sw1/e1/research',json={}).status_code,405)
        self.assertEqual(self.client.post('/api/v1/projects/sw1/e1/traceability',json={}).status_code,405)

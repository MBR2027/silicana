"""PORTAL-REQ-QUAL-006: advisory report and non-authoritative clarification."""
import json
import sys
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'services/api'))
sys.path.insert(0, str(ROOT / 'sds-core/src'))
sys.path.insert(0, str(ROOT / 'scripts'))
from app import app, PARENT, Proposal, digest_obj, engine  # noqa: E402
from db_migrate import migrate  # noqa: E402

migrate()


class AdvisoryReviewTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.before = PARENT.read_bytes()
        self.sds = self.client.get('/api/v1/projects/sw1/sds').json()

    def make_candidate(self, scope='SUBSYS:INGRESS'):
        note = self.client.post('/api/v1/projects/sw1/proposals', json={
            'parent_engineering_digest': self.sds['engineering_digest'],
            'scope_id': scope, 'field_path': 'research.requirement_note',
            'proposed_value': 'Ingress buffering shall preserve the ordering of accepted transactions under downstream backpressure, without loss or duplication.',
            'rationale': 'Interfaces, transaction boundaries and verification remain open.'})
        self.assertEqual(note.status_code, 201, note.text)
        candidate = self.client.post(f"/api/v1/projects/sw1/proposals/{note.json()['id']}/sds-candidate")
        self.assertEqual(candidate.status_code, 201, candidate.text)
        return note.json(), candidate.json()

    def make_review(self):
        note, candidate = self.make_candidate()
        response = self.client.post(f"/api/v1/projects/sw1/proposals/{candidate['id']}/requirement-review")
        self.assertEqual(response.status_code, 201, response.text)
        return note, candidate, response.json()

    def test_report_has_pinned_evidence_unresolved_gaps_and_no_authority(self):
        note, candidate, report = self.make_review()
        r = report['record']
        self.assertEqual(report['status'], 'PROPOSED')
        self.assertEqual(r['candidate_id'], candidate['id'])
        self.assertEqual(r['source_note_id'], note['id'])
        self.assertEqual(r['source_note_record_sha256'], note['record_sha256'])
        self.assertEqual(r['candidate_snapshot_sha256'], candidate['record']['candidate_snapshot_sha256'])
        self.assertEqual(r['sds_parent_engineering_digest'], self.sds['engineering_digest'])
        self.assertEqual(r['sds_parent_file_sha256'], self.sds['file_sha256'])
        self.assertEqual(r['semantic_qualification'], 'NOT_SEMANTICALLY_QUALIFIED')
        self.assertEqual(r['reviewer_identity'], 'UNREVIEWED')
        self.assertEqual(r['authority'], 'NONE')
        self.assertEqual(r['review']['qualification_outcome'], 'NOT_SEMANTICALLY_QUALIFIED')
        self.assertTrue(r['review']['automatic_observations']['literal_term_presence_only']['ordering'])
        self.assertTrue(r['review']['automatic_observations']['literal_term_presence_only']['backpressure'])
        self.assertFalse(r['review']['automatic_observations']['literal_term_presence_only']['reset'])
        states = {f['key']: f['state'] for f in r['review']['findings']}
        self.assertEqual(states['canonical_scope_anchor'], 'ESTABLISHED')
        self.assertEqual(states['acceptance_boundary'], 'REQUIRES_CUSTOMER_CLARIFICATION')
        self.assertEqual(states['sds_consistency'], 'UNRESOLVED')
        self.assertEqual(states['verification_acceptance'], 'UNRESOLVED')
        self.assertFalse(any(v == 'ACCEPTED' for v in states.values()))
        persisted = self.client.get('/api/v1/projects/sw1/proposals/' + report['id'])
        self.assertEqual(persisted.status_code, 200)
        self.assertEqual(persisted.json()['record_sha256'], report['record_sha256'])
        repeat = self.client.post(f"/api/v1/projects/sw1/proposals/{candidate['id']}/requirement-review")
        self.assertEqual(repeat.status_code, 201)
        self.assertTrue(repeat.json()['already_prepared'])
        self.assertEqual(repeat.json()['id'], report['id'])
        self.assertEqual(self.before, PARENT.read_bytes())
        self.assertTrue(any(e['kind'] == 'RESEARCH_REQUIREMENT_ADVISORY_RECORDED'
                            and e['proposal_id'] == report['id']
                            for e in self.client.get('/api/v1/projects/sw1/events').json()))

    def test_human_clarification_remains_advisory_and_linked(self):
        _, candidate, report = self.make_review()
        path = f"/api/v1/projects/sw1/proposals/{report['id']}/review-response"
        rejected = self.client.post(path, json={'clarification_text': 'Approve', 'status': 'ACCEPTED'})
        self.assertEqual(rejected.status_code, 422)
        empty = self.client.post(path, json={'clarification_text': '   '})
        self.assertEqual(empty.status_code, 422)
        response = self.client.post(path, json={'clarification_text': 'Customer must define valid/ready acceptance boundary.'})
        self.assertEqual(response.status_code, 201, response.text)
        rr = response.json()['record']
        self.assertEqual(rr['report_id'], report['id'])
        self.assertEqual(rr['candidate_id'], candidate['id'])
        self.assertEqual(rr['authority'], 'NONE')
        self.assertEqual(rr['semantic_qualification'], 'NOT_SEMANTICALLY_QUALIFIED')
        self.assertEqual(response.json()['status'], 'PROPOSED')
        self.assertEqual(self.client.get('/api/v1/projects/sw1/proposals/' + report['id']).json()['record_sha256'], report['record_sha256'])
        self.assertEqual(self.before, PARENT.read_bytes())

    def test_invalid_identity_scope_and_wrong_type_are_denied(self):
        self.assertEqual(self.client.post('/api/v1/projects/sw1/proposals/not-a-record/requirement-review').status_code, 404)
        note, candidate = self.make_candidate(scope='SUBSYS:EGRESS')
        self.assertEqual(self.client.post(f"/api/v1/projects/sw1/proposals/{candidate['id']}/requirement-review").status_code, 422)
        self.assertEqual(self.client.post(f"/api/v1/projects/sw1/proposals/{note['id']}/requirement-review").status_code, 422)
        self.assertEqual(self.before, PARENT.read_bytes())

    def test_tampered_candidate_snapshot_and_stale_pin_denied(self):
        _, candidate = self.make_candidate()
        endpoint = f"/api/v1/projects/sw1/proposals/{candidate['id']}/requirement-review"
        with Session(engine) as session:
            p = session.get(Proposal, candidate['id'])
            old_payload, old_sha, old_pin = p.payload, p.content_sha256, p.parent_file_sha256
            try:
                altered = json.loads(old_payload)
                altered['candidate_snapshot_sha256'] = '0'*64
                p.payload = json.dumps(altered, sort_keys=True)
                p.content_sha256 = digest_obj(altered)
                session.commit()
                self.assertEqual(self.client.post(endpoint).status_code, 409)
                p.payload, p.content_sha256 = old_payload, old_sha
                p.parent_file_sha256 = '0'*64
                session.commit()
                self.assertEqual(self.client.post(endpoint).status_code, 409)
            finally:
                p.payload, p.content_sha256, p.parent_file_sha256 = old_payload, old_sha, old_pin
                session.commit()
        self.assertEqual(self.before, PARENT.read_bytes())


if __name__ == '__main__':
    unittest.main()

import copy
import unittest
from fastapi.testclient import TestClient
from app import app
from db_migrate import migrate

STAGE1={
 'architecture':'registered-read FIFO candidate','fifo_depth_beats':32,'bypass':False,
 'minimum_output_latency_cycles':1,'ordering':'FIFO',
 'rationale':'Explore registered output timing with no bypass and preserved order.',
 'assumptions':['External contract remains research-only'],
 'alternatives':['First word fall through requires timing qualification'],
 'evidence_plan':['Simulate throughput under stalls','Check reset clearing'],
}
STAGE2={
 'upstream_candidate_sha256':'', 'status_occupancy_source':'fifo_occupancy_pre_edge',
 'rx_beats_event':'s_valid_and_s_ready','tx_packets_event':'m_valid_and_m_ready_and_m_last',
 'reset_behavior':'sync_active_low_clear',
 'interaction_rationale':'CSR reads use pre-edge occupancy. Counters track completed handshakes.',
 'dependencies':['FIFO_OCCUPANCY','FIFO_RESET'],'conflicts':[],
 'requalification_plan':['Requalify status on FIFO organization change'],
 'evidence_plan':['Test status at empty/full boundaries'],
}
def submit(candidate):return {'candidate':candidate,'provenance':'TEST_FIXTURE','model_id':'fixture-not-ai'}
class ProgressiveTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):migrate()
 def setUp(self):
  self.client=TestClient(app)
  r=self.client.post('/api/v1/projects/sw1/progressive/sessions');self.assertEqual(r.status_code,201,r.text)
  self.sid=r.json()['session_id'];self.parent_digest=self.client.get('/api/v1/projects/sw1/sds').json()['engineering_digest']
 def endpoint(self,which):return f'/api/v1/projects/sw1/progressive/sessions/{self.sid}/{which}'
 def first(self):
  r=self.client.post(self.endpoint('stage1'),json=submit(STAGE1));self.assertEqual(r.status_code,201,r.text);return r.json()
 def test_workflow_and_pinned_dependency(self):
  packet=self.client.get(self.endpoint('next')).json()
  self.assertEqual(packet['stage'],'BUFFERING');self.assertEqual(packet['prompt_packet']['authority'],'NO_AUTHORITY_GRANTED')
  first=self.first();nextp=self.client.get(self.endpoint('next')).json()
  self.assertEqual(nextp['stage'],'CSR_STATUS')
  self.assertEqual(nextp['prompt_packet']['upstream_stage1']['candidate_sha256'],first['candidate_sha256'])
  second=copy.deepcopy(STAGE2);second['upstream_candidate_sha256']=first['candidate_sha256']
  r=self.client.post(self.endpoint('stage2'),json=submit(second));self.assertEqual(r.status_code,201,r.text)
  state=self.client.get(self.endpoint('')).json() if False else self.client.get(self.endpoint('')[:-1]).json()
  self.assertEqual(state['stage'],'COMPLETE_UNREVIEWED');self.assertFalse(state['generative_ai_demonstrated'])
  self.assertFalse(state['writeback_authorized']);self.assertFalse(state['founder_approval'])
  self.assertEqual(self.client.post(self.endpoint('stage2'),json=submit(second)).status_code,409)
 def test_reject_stale_upstream(self):
  self.first();second=copy.deepcopy(STAGE2);second['upstream_candidate_sha256']='f'*64
  r=self.client.post(self.endpoint('stage2'),json=submit(second));self.assertEqual(r.status_code,422)
 def test_reject_contract_violation(self):
  bad=copy.deepcopy(STAGE1);bad['fifo_depth_beats']=64
  self.assertEqual(self.client.post(self.endpoint('stage1'),json=submit(bad)).status_code,422)
  bad=copy.deepcopy(STAGE1);bad['minimum_output_latency_cycles']=True
  self.assertEqual(self.client.post(self.endpoint('stage1'),json=submit(bad)).status_code,422)
 def test_reject_premature_stage2(self):
  self.assertEqual(self.client.post(self.endpoint('stage2'),json=submit(STAGE2)).status_code,409)
 def test_default_local_ai_disabled(self):
  from unittest.mock import patch
  with patch.dict('os.environ',{'SILICANA_LOCAL_AI_ENABLED':'0'}):
   response=self.client.post(self.endpoint('local-generate'),json={'stage':'BUFFERING'})
  self.assertEqual(response.status_code,403);self.assertIn('LOCAL_AI_DISABLED',response.text)
 def test_no_authority_or_canonical_mutation(self):
  original=self.client.get('/api/v1/projects/sw1/sds').json()
  self.first()
  after=self.client.get('/api/v1/projects/sw1/sds').json()
  self.assertEqual(original['engineering_digest'],after['engineering_digest'])
  self.assertEqual(original['file_sha256'],after['file_sha256'])
  self.assertFalse(any(after['authorizations'].values()))
 def test_fixture_is_not_ai_claim(self):
  self.first();data=self.client.get(self.endpoint('')[:-1]).json()
  self.assertFalse(data['generative_ai_demonstrated'])
 def test_boolean_depth_rejected(self):
  bad=copy.deepcopy(STAGE1);bad['fifo_depth_beats']=True
  self.assertEqual(self.client.post(self.endpoint('stage1'),json=submit(bad)).status_code,422)

class ProgressiveSessionListTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):migrate()
 def test_recover_session_without_memorized_id(self):
  client=TestClient(app)
  started=client.post('/api/v1/projects/sw1/progressive/sessions').json()
  listing=client.get('/api/v1/projects/sw1/progressive/sessions')
  self.assertEqual(listing.status_code,200,listing.text)
  self.assertIn(started['session_id'],[x['session_id'] for x in listing.json()])
  self.assertEqual(client.get('/api/v1/projects/sw1/progressive/sessions/'+started['session_id']).status_code,200)

"""Bounded G1.3 trust-anchor and corner/mode matrix tests; no production trust claims."""
import base64,copy,hashlib,json,sys,unittest
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from test_g12_metric_evidence import measured_fixture
from test_g11_sds_stage_contracts import evidence,SCOPE
from governor_g1 import GovernorG1,GovernorError
from evidence_metrics import validate_metric_rule,evaluate_metric_report,EvidenceMetricError
from evidence_attestation import verify_report_attestation,AttestationError,BINDING_FIELDS
from engineering import engineering_digest
from authority import grant_scope_authority
from stage_contracts import check_stage_contracts

RULE={'type':'CONDITION_MATRIX','conditions':[
 {'id':'FUNC-SS','selectors':{'mode':'functional','corner':'SS_0p72V_125C'},'metric':'wns','comparison':'>=','threshold':0.0,'unit':'ns'},
 {'id':'FUNC-FF','selectors':{'mode':'functional','corner':'FF_0p88V_m40C'},'metric':'wns','comparison':'>=','threshold':0.0,'unit':'ns'},
]}

def report():
 return {'report_type':'rtl_qa_scorecard','conditions':[
  {'id':'FUNC-SS','selectors':{'mode':'functional','corner':'SS_0p72V_125C'},'metrics':{'wns':{'value':0.05,'unit':'ns'}}},
  {'id':'FUNC-FF','selectors':{'mode':'functional','corner':'FF_0p88V_m40C'},'metrics':{'wns':{'value':0.0,'unit':'ns'}}},
 ]}

def configured():
 s=measured_fixture()
 s['stage_contracts'][0]['exit_obligations'][0]['acceptance_rule']=copy.deepcopy(RULE)
 s['authorization_log']=[];s['scope_authorizations']={}
 s['engineering_digest']=engineering_digest(s)
 for gate in ('PRODUCT_INTENT','IMPLEMENTATION'):
  s=grant_scope_authority(s,gate=gate,scope_node_ids=SCOPE,actor='test-reviewer',actor_class='AUTHENTICATED_REVIEWER',auth_context='SILICANA_TEST_AUTH_CONTEXT_V1')
 key=Ed25519PrivateKey.generate()
 pub=key.public_key().public_bytes(encoding=serialization.Encoding.Raw,format=serialization.PublicFormat.Raw)
 trust={'test-fixture-signer':{'public_key':pub,'allowed_tools':['fixture-sta']}}
 g=GovernorG1(s,evidence_trust_store=trust)
 g.register_governed('A',SCOPE,stage_contract_id='STAGE-A-RTL',activity='RTL')
 g.qualify_entry_governed('A',evidence(g));g.start('A')
 return g,key

def signed(g,key, rep=None, signer='test-fixture-signer',tool='fixture-sta'):
 rec=evidence(g,'exit');e=rec['RTL_EXIT']
 raw=json.dumps(rep if rep is not None else report(),sort_keys=True,separators=(',',':')).encode()
 e['artifact_base64']=base64.b64encode(raw).decode()
 e['artifact_digest']=hashlib.sha256(raw).hexdigest();e['result']='MATRIX_EVALUATED'
 att={'signer_id':signer,'tool_id':tool,'run_id':'fixture-run-001',
      'claims':{field:e[field] for field in BINDING_FIELDS}}
 canonical=json.dumps(att,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
 att['signature']=base64.b64encode(key.sign(canonical)).decode();e['tool_attestation']=att
 return rec

class MatrixTests(unittest.TestCase):
 def test_matrix_success_with_independent_key(self):
  g,key=configured();self.assertEqual(g.submit_review_governed('A',signed(g,key))['state'],'UNDER_REVIEW')
 def test_exact_threshold_is_inclusive(self):
  self.assertEqual(evaluate_metric_report(RULE,{'result':'MATRIX_EVALUATED',**signed(*configured())['RTL_EXIT']},'rtl_qa_scorecard')['outcome'],'PASS')
 def test_missing_corner_rejected(self):
  g,key=configured();rep=report();rep['conditions'].pop()
  with self.assertRaises(GovernorError):g.submit_review_governed('A',signed(g,key,rep))
 def test_unexpected_corner_rejected(self):
  g,key=configured();rep=report();rep['conditions'].append(copy.deepcopy(rep['conditions'][0]));rep['conditions'][-1]['id']='EXTRA'
  with self.assertRaises(GovernorError):g.submit_review_governed('A',signed(g,key,rep))
 def test_wrong_corner_selectors_rejected(self):
  g,key=configured();rep=report();rep['conditions'][0]['selectors']['corner']='TT_0p8V_25C'
  with self.assertRaises(GovernorError):g.submit_review_governed('A',signed(g,key,rep))
 def test_failing_corner_rejected_even_if_other_passes(self):
  g,key=configured();rep=report();rep['conditions'][1]['metrics']['wns']['value']=-0.001
  with self.assertRaises(GovernorError):g.submit_review_governed('A',signed(g,key,rep))
 def test_wrong_units_rejected(self):
  g,key=configured();rep=report();rep['conditions'][1]['metrics']['wns']['unit']='ps'
  with self.assertRaises(GovernorError):g.submit_review_governed('A',signed(g,key,rep))
 def test_no_trust_anchor_rejected(self):
  g,key=configured();g._evidence_trust_store={}
  with self.assertRaises(GovernorError):g.submit_review_governed('A',signed(g,key))
 def test_untrusted_signer_rejected(self):
  g,key=configured()
  with self.assertRaises(GovernorError):g.submit_review_governed('A',signed(g,key,signer='attacker'))
 def test_unallowed_tool_rejected(self):
  g,key=configured()
  with self.assertRaises(GovernorError):g.submit_review_governed('A',signed(g,key,tool='unknown-eda'))
 def test_wrong_signing_key_rejected(self):
  g,key=configured()
  with self.assertRaises(GovernorError):g.submit_review_governed('A',signed(g,Ed25519PrivateKey.generate()))
 def test_signed_report_tampering_rejected(self):
  g,key=configured();r=signed(g,key);e=r['RTL_EXIT'];rep=report();rep['conditions'][0]['metrics']['wns']['value']=0.7
  raw=json.dumps(rep).encode();e['artifact_base64']=base64.b64encode(raw).decode();e['artifact_digest']=hashlib.sha256(raw).hexdigest()
  with self.assertRaises(GovernorError):g.submit_review_governed('A',r)
 def test_signature_tampering_rejected(self):
  g,key=configured();r=signed(g,key);r['RTL_EXIT']['tool_attestation']['signature']=base64.b64encode(b'0'*64).decode()
  with self.assertRaises(GovernorError):g.submit_review_governed('A',r)
 def test_declared_pass_only_rejected(self):
  g,key=configured();r=signed(g,key);r['RTL_EXIT']['result']='PASS'
  with self.assertRaises(GovernorError):g.submit_review_governed('A',r)
 def test_contract_validation_and_digest_sensitive(self):
  s=measured_fixture();s['stage_contracts'][0]['exit_obligations'][0]['acceptance_rule']=copy.deepcopy(RULE)
  self.assertEqual(check_stage_contracts(s),[])
  prior=engineering_digest(s);s['stage_contracts'][0]['exit_obligations'][0]['acceptance_rule']['conditions'][0]['threshold']=0.04
  self.assertNotEqual(prior,engineering_digest(s))
 def test_duplicate_condition_id_invalid(self):
  r=copy.deepcopy(RULE);r['conditions'][1]['id']=r['conditions'][0]['id']
  with self.assertRaises(EvidenceMetricError):validate_metric_rule(r)

if __name__=='__main__':unittest.main()

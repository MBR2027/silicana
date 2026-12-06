"""G1.2 bounded metric reports; source bytes are prototype fixtures, not authenticated EDA runs."""
import base64,copy,hashlib,json,math,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from test_g11_sds_stage_contracts import fixture, SCOPE, evidence
from engineering import engineering_digest
from authority import grant_scope_authority
from governor_g1 import GovernorG1, GovernorError
from stage_contracts import check_stage_contracts
from evidence_metrics import evaluate_metric_report, EvidenceMetricError


def measured_fixture(rule=None):
    s=fixture()
    s['stage_contracts'][0]['exit_obligations'][0]['acceptance_rule']=(rule or {'type':'METRIC','metric':'wns','comparison':'>=','threshold':0.0,'unit':'ns'})
    s['authorization_log']=[];s['scope_authorizations']={}
    s['engineering_digest']=engineering_digest(s)
    for gate in ('PRODUCT_INTENT','IMPLEMENTATION'):
        s=grant_scope_authority(s,gate=gate,scope_node_ids=SCOPE,actor='test-reviewer',
               actor_class='AUTHENTICATED_REVIEWER',auth_context='SILICANA_TEST_AUTH_CONTEXT_V1')
    return s

def make_gov(rule=None):
    g=GovernorG1(measured_fixture(rule));g.register_governed('A',SCOPE,stage_contract_id='STAGE-A-RTL',activity='RTL')
    g.qualify_entry_governed('A',evidence(g));g.start('A');return g

def signed_record(g, value=0.1, unit='ns', metric='wns'):
    record=evidence(g,'exit')
    e=record['RTL_EXIT']
    raw=json.dumps({'report_type':'rtl_qa_scorecard','metrics':{metric:{'value':value,'unit':unit}}},sort_keys=True).encode()
    e['artifact_base64']=base64.b64encode(raw).decode('ascii')
    e['artifact_digest']=hashlib.sha256(raw).hexdigest()
    e['result']='METRIC_EVALUATED'
    return record

class G12MetricEvidenceTests(unittest.TestCase):
    def test_source_bound_metric_success(self):
        g=make_gov();result=g.submit_review_governed('A',signed_record(g,0.1));self.assertEqual(result['state'],'UNDER_REVIEW')
    def test_inclusive_threshold_boundary(self):
        g=make_gov();self.assertEqual(g.submit_review_governed('A',signed_record(g,0))['state'],'UNDER_REVIEW')
    def test_metric_below_threshold_rejected(self):
        g=make_gov();
        with self.assertRaises(GovernorError):g.submit_review_governed('A',signed_record(g,-0.001))
    def test_wrong_units_rejected(self):
        g=make_gov()
        with self.assertRaises(GovernorError):g.submit_review_governed('A',signed_record(g,0.2,'ps'))
    def test_wrong_metric_rejected(self):
        g=make_gov()
        with self.assertRaises(GovernorError):g.submit_review_governed('A',signed_record(g,0.2,metric='area'))
    def test_tampered_report_bytes_rejected(self):
        g=make_gov();rec=signed_record(g);rec['RTL_EXIT']['artifact_base64']=base64.b64encode(b'{}').decode()
        with self.assertRaises(GovernorError):g.submit_review_governed('A',rec)
    def test_caller_pass_flag_cannot_replace_metric(self):
        g=make_gov();rec=signed_record(g);rec['RTL_EXIT']['result']='PASS'
        with self.assertRaises(GovernorError):g.submit_review_governed('A',rec)
    def test_missing_report_rejected(self):
        g=make_gov();rec=signed_record(g);del rec['RTL_EXIT']['artifact_base64']
        with self.assertRaises(GovernorError):g.submit_review_governed('A',rec)
    def test_wrong_report_type_rejected(self):
        g=make_gov();rec=signed_record(g);e=rec['RTL_EXIT'];raw=json.loads(base64.b64decode(e['artifact_base64']));raw['report_type']='other';raw=json.dumps(raw).encode();e['artifact_base64']=base64.b64encode(raw).decode();e['artifact_digest']=hashlib.sha256(raw).hexdigest()
        with self.assertRaises(GovernorError):g.submit_review_governed('A',rec)
    def test_invalid_contract_nonfinite_threshold(self):
        s=measured_fixture();s['stage_contracts'][0]['exit_obligations'][0]['acceptance_rule']['threshold']=float('nan')
        self.assertTrue(check_stage_contracts(s))
    def test_invalid_contract_operator(self):
        s=measured_fixture();s['stage_contracts'][0]['exit_obligations'][0]['acceptance_rule']['comparison']='eval'
        self.assertTrue(check_stage_contracts(s))
    def test_reject_nonfinite_measured_value(self):
        g=make_gov()
        with self.assertRaises(GovernorError):g.submit_review_governed('A',signed_record(g,True))
    def test_wrong_stage_pin_rejected(self):
        g=make_gov();rec=signed_record(g);rec['RTL_EXIT']['stage_contract_digest']='0'*64
        with self.assertRaises(GovernorError):g.submit_review_governed('A',rec)
    def test_strict_comparison_and_max_bound(self):
        rule={'type':'METRIC','metric':'power','comparison':'<','threshold':0.5,'unit':'W'}
        g=make_gov(rule)
        with self.assertRaises(GovernorError):g.submit_review_governed('A',signed_record(g,0.5,'W','power'))
        self.assertEqual(g.submit_review_governed('A',signed_record(g,0.49,'W','power'))['state'],'UNDER_REVIEW')
    def test_change_rule_changes_pin(self):
        s=measured_fixture();d=engineering_digest(s)
        s['stage_contracts'][0]['exit_obligations'][0]['acceptance_rule']['threshold']=0.2
        self.assertNotEqual(d,engineering_digest(s))
    def test_reject_duplicate_keys_in_report(self):
        g=make_gov();rec=signed_record(g);e=rec['RTL_EXIT'];raw=b'{"report_type":"rtl_qa_scorecard","metrics":{"wns":{"value":0.1,"value":100,"unit":"ns"}}}'
        e['artifact_base64']=base64.b64encode(raw).decode();e['artifact_digest']=hashlib.sha256(raw).hexdigest()
        with self.assertRaises(GovernorError):g.submit_review_governed('A',rec)

if __name__=='__main__':unittest.main()

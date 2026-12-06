"""G1.1: SDS-native stage contract binding; all evidence/reviews test-fixture only."""
import copy, json, sys, unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from engineering import engineering_digest
from authority import grant_scope_authority, is_scope_authorized
from stage_contracts import project_stage_contract, StageContractError
from governor_g1 import GovernorG1, GovernorError
from unified_sds import validate

SCOPE=['BLOCK:A','IP:1']

def contract():
    return {'id':'STAGE-A-RTL','source_revision':0,'activity':'RTL','scope_node_ids':SCOPE,
      'entry_obligations':[{'id':'RTL_ENTRY','evidence_kind':'architecture_review','acceptance_rule':'PASS'}],
      'exit_obligations':[{'id':'RTL_EXIT','evidence_kind':'rtl_qa_scorecard','acceptance_rule':'PASS'}],
      'reviewer_role':'ENGINEERING_REVIEWER','allow_provisional':True,
      'permitted_freedoms':['Internal pipelining within frozen interface contract']}

def fixture():
    s=json.loads((R/'fixtures/I24_SYNTHETIC_TWO_SCOPE_NOT_HARDWARE_EVIDENCE.json').read_text())
    s['stage_contracts']=[contract()]
    s['authorization_log']=[];s['scope_authorizations']={}
    s['engineering_digest']=engineering_digest(s)
    for gate in ('PRODUCT_INTENT','IMPLEMENTATION'):
        s=grant_scope_authority(s,gate=gate,scope_node_ids=SCOPE,actor='test-reviewer',
           actor_class='AUTHENTICATED_REVIEWER',auth_context='SILICANA_TEST_AUTH_CONTEXT_V1')
    return s

def evidence(g,phase='entry', kind=None):
    a=g.activities['A']; c=a.governed_contract
    o=c['contract'][phase+'_obligations'][0]
    return {o['id']:{'evidence_ref':'fixture://'+o['id'],'evidence_kind':kind or o['evidence_kind'],
      'result':'PASS','artifact_digest':'a'*64,'tool_version':'fixture-tool@v1',
      'execution_context':'G1.1 synthetic simulation','sds_revision':c['sds_revision'],
      'sds_engineering_digest':c['sds_engineering_digest'],'scope_fingerprint':c['scope_fingerprint'],
      'stage_contract_digest':c['contract_digest']}}

def gov():
    g=GovernorG1(fixture());g.register_governed('A',SCOPE,stage_contract_id='STAGE-A-RTL',activity='RTL');return g

class G11Tests(unittest.TestCase):
    def test_contract_sds_valid_and_pinned(self):
        s=fixture();self.assertFalse([x for x in validate(s) if x['severity']=='ERROR'])
        c=project_stage_contract(s,contract_id='STAGE-A-RTL',scope_node_ids=SCOPE,activity='RTL',expected_revision=0,expected_engineering_digest=engineering_digest(s))
        self.assertEqual(c['contract']['reviewer_role'],'ENGINEERING_REVIEWER')
    def test_legacy_policy_cannot_bypass_governed_entry(self):
        g=gov()
        with self.assertRaises(GovernorError):g.qualify_entry('A',{'RTL_ENTRY':'fake'},simulation_policy_ack=True)
    def test_missing_stage_contract_fail_closed(self):
        g=GovernorG1(fixture())
        with self.assertRaises(GovernorError):g.register_governed('A',SCOPE,stage_contract_id='MISSING',activity='RTL')
    def test_wrong_scope_or_stage_rejected(self):
        g=GovernorG1(fixture())
        for scope,stage in [(SCOPE,'PHYSICAL'),(['BLOCK:B','IP:2'],'RTL')]:
            with self.assertRaises(GovernorError):g.register_governed('A',scope,stage_contract_id='STAGE-A-RTL',activity=stage)
    def test_invalid_contract_rejected_by_validator(self):
        s=fixture();s['stage_contracts'][0]['exit_obligations']=[];s['engineering_digest']=engineering_digest(s)
        self.assertIn('STAGE_CONTRACT_INVALID',{x['code'] for x in validate(s)})
    def test_missing_evidence_rejected(self):
        with self.assertRaises(GovernorError):gov().qualify_entry_governed('A',{})
    def test_wrong_evidence_kind_rejected(self):
        g=gov()
        with self.assertRaises(GovernorError):g.qualify_entry_governed('A',evidence(g,kind='unrelated'))
    def test_stale_evidence_pin_rejected(self):
        g=gov();e=evidence(g);e['RTL_ENTRY']['sds_engineering_digest']='0'*64
        with self.assertRaises(GovernorError):g.qualify_entry_governed('A',e)
    def test_governed_valid_lifecycle_simulation_only(self):
        g=gov();s=g.qualify_entry_governed('A',evidence(g));self.assertEqual(s['state'],'AUTHORIZED')
        self.assertFalse(s['dispatch_authorized']);g.start('A');g.provisional('A')
        with self.assertRaises(GovernorError):g.submit_review('A',{'RTL_EXIT':'fake'})
        g.submit_review_governed('A',evidence(g,'exit'))
        with self.assertRaises(GovernorError):g.accept('A',independent_review_confirmed=True)
        a=g.activities['A'];c=a.governed_contract
        review={'review_id':'fixture-review-1','reviewer_role':'ENGINEERING_REVIEWER','decision':'APPROVE',
            'sds_revision':c['sds_revision'],'sds_engineering_digest':c['sds_engineering_digest'],
            'stage_contract_digest':c['contract_digest'],'exit_evidence_digests':dict(a.exit_evidence)}
        self.assertEqual(g.accept_governed('A',review)['state'],'ACCEPTED')
        self.assertFalse(g.snapshot('A')['production_acceptance'])
    def test_wrong_reviewer_role_rejected(self):
        g=gov();g.qualify_entry_governed('A',evidence(g));g.start('A');g.submit_review_governed('A',evidence(g,'exit'))
        a=g.activities['A'];c=a.governed_contract
        review={'review_id':'r','reviewer_role':'UNAUTHORIZED','decision':'APPROVE',
            'sds_revision':c['sds_revision'],'sds_engineering_digest':c['sds_engineering_digest'],
            'stage_contract_digest':c['contract_digest'],'exit_evidence_digests':dict(a.exit_evidence)}
        with self.assertRaises(GovernorError):g.accept_governed('A',review)
    def test_stale_source_authorization_blocks_registration(self):
        s=fixture();next(n for n in s['nodes'] if n['id']=='BLOCK:A')['name']='revised'
        s['engineering_digest']=engineering_digest(s)
        g=GovernorG1(s);g.register_governed('A',SCOPE,stage_contract_id='STAGE-A-RTL',activity='RTL')
        with self.assertRaises(GovernorError):g.qualify_entry_governed('A',evidence(g))
    def test_regeneration_stable(self):
        import subprocess
        p=R/'src/unified_sds.schema.json';before=p.read_bytes()
        subprocess.run([sys.executable,str(R/'src/build_schema.py')],check=True,capture_output=True)
        self.assertEqual(before,p.read_bytes())
    def test_old_v04_stage_contracts_prohibited(self):
        s=fixture();s['schema_version']='silicana-sds-v0.4-unified-candidate'
        self.assertTrue(any(x['severity']=='ERROR' for x in validate(s)))
    def test_all_five_activity_profiles_are_schema_acceptable(self):
        from stage_contracts import ACTIVITIES, check_stage_contracts
        for stage in sorted(ACTIVITIES):
            s=fixture();s['stage_contracts'][0]['activity']=stage
            self.assertEqual(check_stage_contracts(s),[])
    def test_duplicate_contract_id_rejected(self):
        s=fixture();s['stage_contracts'].append(copy.deepcopy(s['stage_contracts'][0]))
        self.assertTrue(any('duplicated' in x for x in __import__('stage_contracts').check_stage_contracts(s)))
    def test_changed_contract_rejects_old_source_digest(self):
        s=fixture();old=engineering_digest(s)
        s['stage_contracts'][0]['reviewer_role']='DIFFERENT_REVIEWER'
        with self.assertRaises(StageContractError):
            project_stage_contract(s,contract_id='STAGE-A-RTL',scope_node_ids=SCOPE,
                activity='RTL',expected_revision=0,expected_engineering_digest=old)
    def test_governed_exit_requires_exact_evidence_kind(self):
        g=gov();g.qualify_entry_governed('A',evidence(g));g.start('A')
        with self.assertRaises(GovernorError):g.submit_review_governed('A',evidence(g,'exit',kind='lint_only'))
    def test_no_other_stage_policy_bypass(self):
        g=gov();g.qualify_entry_governed('A',evidence(g));g.start('A');g.submit_review_governed('A',evidence(g,'exit'))
        with self.assertRaises(GovernorError):g.accept('A',independent_review_confirmed=True)
    def test_caller_sds_unchanged(self):
        s=fixture();original=copy.deepcopy(s);g=GovernorG1(s);g.register_governed('A',SCOPE,stage_contract_id='STAGE-A-RTL',activity='RTL')
        self.assertEqual(s,original)

if __name__=='__main__':unittest.main()

"""I2.5 independent semantic/profile negative and positive tests (synthetic only)."""
import copy
import json
from pathlib import Path
import unittest

from contract_profiles import evaluate_contract_profiles, DOMAINS
from contract_completeness import evaluate_implementation_completeness
from engineering import engineering_digest
from work_packages import project_work_package

BASE = Path(__file__).resolve().parents[1]


def sample():
    d = json.loads((BASE/'fixtures/I24_SYNTHETIC_TWO_SCOPE_NOT_HARDWARE_EVIDENCE.json').read_text())
    d['nodes'].append({'id':'PWR:0','kind':'POWER_DOMAIN','name':'synthetic power',
                       'status':'CANDIDATE','origin':'ENGINEERING_PROPOSAL','source_refs':[],
                       'source_line':None,'data':{}})
    d['nodes'].append({'id':'REQ:GENERAL','kind':'REQUIREMENT','name':'synthetic qualification requirement',
                       'status':'CANDIDATE','origin':'ENGINEERING_PROPOSAL','source_refs':[],
                       'source_line':None,'data':{'text':'NOT a qualified tool result'}})
    q = 'REQ:GENERAL'
    c = {
      'power': {'domain_refs':['PWR:0'], 'modes':[{'mode':'ACTIVE','state':'ON','voltage_v':0.8}], 'isolation_policy_ref':q},
      'cdc': {'assessment':'NO_CROSSINGS','analysis_requirement_ref':q},
      'rdc': {'assessment':'NO_CROSSINGS','analysis_requirement_ref':q},
      'dft': {'strategy':'scan proposed','coverage_target_percent':95,'verification_requirement_ref':q},
      'timing': {'clock_ref':'CLK:0','period_ns':10,'constraint_artifact_ref':q,'timing_check_requirement_ref':q},
      'performance': {'measurements':[{'metric':'latency','workload_ref':q,'start_event':'request','end_event':'response',
                                      'statistic':'P99','limit':250,'unit':'ns','acceptance_requirement_ref':q}]},
      'security': {'threat_model_ref':q,'access_control_policy_ref':q,'verification_requirement_ref':q},
      'interrupts': {'applicability':'NO_INTERRUPTS','rationale':'Block has no interrupt outputs','review_requirement_ref':q},
      'interconnect': {'topology_ref':q,'flows':[{'source_ref':'BLOCK:A','destination_ref':'IP:1',
                         'protocol':'example-only','width_bits':32,'verification_requirement_ref':q}]},
      'qa': {'checks':{k:{'acceptance_requirement_ref':q,'evidence_type':'tool output pending','review_owner':'DV'}
                        for k in ('lint','cdc_rdc','synthesis_timing','functional','pr_scorecard')}}
    }
    next(n for n in d['nodes'] if n['id']=='BLOCK:A')['data'].update(
        {'contract_profile':'digital_subsystem_v1','engineering_contracts':c})
    d['engineering_digest'] = engineering_digest(d)
    return d


class TestProfiles(unittest.TestCase):
    scope = ['BLOCK:A','IP:1']

    def result(self, d):
        return evaluate_contract_profiles(d,self.scope)

    def test_01_full_declared_profile_structurally_specified(self):
        r=self.result(sample())
        self.assertEqual(len(r),len(DOMAINS))
        self.assertTrue(all(x.severity=='SPECIFIED' for x in r))

    def test_02_missing_each_domain_is_a_blocker(self):
        for domain in DOMAINS:
            with self.subTest(domain=domain):
                d=sample();del next(n for n in d['nodes'] if n['id']=='BLOCK:A')['data']['engineering_contracts'][domain]
                self.assertTrue(any(f.area==domain and f.severity=='BLOCKER' for f in self.result(d)))

    def test_03_unsupported_profile_fails_closed(self):
        d=sample();next(n for n in d['nodes'] if n['id']=='BLOCK:A')['data']['contract_profile']='arbitrary'
        self.assertTrue(any(x.severity=='BLOCKER' for x in self.result(d)))

    def test_04_fake_reference_is_not_accepted(self):
        d=sample();next(n for n in d['nodes'] if n['id']=='BLOCK:A')['data']['engineering_contracts']['security']['threat_model_ref']='FAKE:DOC'
        self.assertTrue(any(x.area=='security' and x.severity=='BLOCKER' for x in self.result(d)))

    def test_05_clock_must_be_real_clock_node(self):
        d=sample();next(n for n in d['nodes'] if n['id']=='BLOCK:A')['data']['engineering_contracts']['timing']['clock_ref']='PWR:0'
        self.assertTrue(any(x.area=='timing' and x.severity=='BLOCKER' for x in self.result(d)))

    def test_06_power_domain_type_required(self):
        d=sample();next(n for n in d['nodes'] if n['id']=='BLOCK:A')['data']['engineering_contracts']['power']['domain_refs']=['CLK:0']
        self.assertTrue(any(x.area=='power' and x.severity=='BLOCKER' for x in self.result(d)))

    def test_07_cdc_missing_verification_ref_fails(self):
        d=sample();next(n for n in d['nodes'] if n['id']=='BLOCK:A')['data']['engineering_contracts']['cdc']={'assessment':'NO_CROSSINGS'}
        self.assertTrue(any(x.area=='cdc' and x.severity=='BLOCKER' for x in self.result(d)))

    def test_08_rdc_crossing_bad_domain_fails(self):
        d=sample();next(n for n in d['nodes'] if n['id']=='BLOCK:A')['data']['engineering_contracts']['rdc']={
            'assessment':'CROSSINGS_PRESENT','crossings':[{'source_domain_ref':'CLK:0','destination_domain_ref':'RST:0',
                                                          'mitigation':'synchronizer','verification_requirement_ref':'REQ:GENERAL'}]}
        self.assertTrue(any(x.area=='rdc' and x.severity=='BLOCKER' for x in self.result(d)))

    def test_09_dft_percentage_range(self):
        d=sample();next(n for n in d['nodes'] if n['id']=='BLOCK:A')['data']['engineering_contracts']['dft']['coverage_target_percent']=110
        self.assertTrue(any(x.area=='dft' and x.severity=='BLOCKER' for x in self.result(d)))

    def test_10_perf_p99_requires_measurement_bounds(self):
        d=sample();del next(n for n in d['nodes'] if n['id']=='BLOCK:A')['data']['engineering_contracts']['performance']['measurements'][0]['start_event']
        self.assertTrue(any(x.area=='performance' and x.severity=='BLOCKER' for x in self.result(d)))

    def test_11_interrupt_routes_target_exist(self):
        d=sample();next(n for n in d['nodes'] if n['id']=='BLOCK:A')['data']['engineering_contracts']['interrupts']={
            'applicability':'INTERRUPTS_PRESENT','routes':[{'source_ref':'BLOCK:A','target_ref':'MISSING',
                                                          'signal':'irq','verification_requirement_ref':'REQ:GENERAL'}]}
        self.assertTrue(any(x.area=='interrupts' and x.severity=='BLOCKER' for x in self.result(d)))

    def test_12_qa_must_include_pr_scorecard(self):
        d=sample();del next(n for n in d['nodes'] if n['id']=='BLOCK:A')['data']['engineering_contracts']['qa']['checks']['pr_scorecard']
        self.assertTrue(any(x.area=='qa' and x.severity=='BLOCKER' for x in self.result(d)))

    def test_13_integration_blocks_missing_profile_contract(self):
        d=sample();del next(n for n in d['nodes'] if n['id']=='BLOCK:A')['data']['engineering_contracts']['security']
        report=evaluate_implementation_completeness(d,self.scope)
        self.assertFalse(report.ok_for_implementation())
        self.assertTrue(any(x.area=='profile_security' for x in report.blockers))

    def test_14_existing_legacy_without_profile_not_falsely_qualified(self):
        d=sample();next(n for n in d['nodes'] if n['id']=='BLOCK:A')['data'].pop('contract_profile')
        report=evaluate_implementation_completeness(d,self.scope)
        self.assertFalse(any(x.area.startswith('profile_') for x in report.findings))

    def test_15_work_package_remains_non_dispatchable_and_labels_profile(self):
        d=sample()
        prior=copy.deepcopy(d)
        wp=project_work_package(d,scope_node_ids=self.scope,expected_revision=d['revision'],
                                expected_engineering_digest=engineering_digest(d))
        self.assertFalse(wp['governance']['dispatch_authorized'])
        self.assertEqual(wp['contract_profile_assessment']['scope_profile_coverage'],'DECLARED_ONLY')
        self.assertEqual(d,prior)

    def test_16_stale_grant_remains_blocked_with_profile(self):
        d=sample()
        wp=project_work_package(d,scope_node_ids=self.scope,expected_revision=d['revision'],
                                expected_engineering_digest=engineering_digest(d))
        self.assertEqual(wp['governance']['state'],'BLOCKED')
        self.assertTrue(any(x['code']=='IMPLEMENTATION_AUTHORITY' for x in wp['governance']['blockers']))

    def test_18_work_package_includes_traceable_qa_scorecard_requirements(self):
        d=sample()
        wp=project_work_package(d,scope_node_ids=self.scope,expected_revision=d['revision'],
                                expected_engineering_digest=engineering_digest(d))
        qa=wp['declared_profile_qa_contracts']
        self.assertEqual(len(qa), 1)
        self.assertEqual(qa[0]['source_node_id'], 'BLOCK:A')
        self.assertEqual(qa[0]['source_origin'], 'CUSTOMER_SOURCE')
        self.assertIn('pr_scorecard', qa[0]['checks'])
        self.assertFalse(wp['governance']['dispatch_authorized'])

    def test_17_unknown_domain_blocks(self):
        d=sample();next(n for n in d['nodes'] if n['id']=='BLOCK:A')['data']['engineering_contracts']['quantum_magic']={'yes':True}
        self.assertTrue(any(x.area=='profile' and x.severity=='BLOCKER' for x in self.result(d)))

if __name__=='__main__':unittest.main()

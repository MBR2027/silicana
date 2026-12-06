"""I2.6 synthetic precise integration-contract checks, never hardware signoff."""
import copy
import json
from pathlib import Path
import unittest

from engineering import engineering_digest
from exact_integration import evaluate_exact_integration
from contract_completeness import evaluate_implementation_completeness
from work_packages import project_work_package

ROOT=Path(__file__).resolve().parents[1]


def example():
    d=json.loads((ROOT/'fixtures/I24_SYNTHETIC_TWO_SCOPE_NOT_HARDWARE_EVIDENCE.json').read_text())
    d['source_catalog'].append({'id':'SUPPLIER-LICENSE-TEST', 'locator':'synthetic:test-only',
                                'revision':'TEST','source_sha256':None,'verification':'SYNTHETIC_NOT_CUSTODY'})
    d['nodes'].append({'id':'IPCONTRACT:1','kind':'IP_CONTRACT','name':'synthetic binding contract',
                       'origin':'ENGINEERING_PROPOSAL','status':'CANDIDATE','source_refs':[], 'source_line':None,
                       'data':{'vendor':'Acme','version':'1.0.0','configuration':'TEST',
                               'rights_source_ref':'SUPPLIER-LICENSE-TEST','views_manifest_sha256':'a'*64}})
    for n in d['nodes']:
        if n['id']=='IP:1': n['data']['contract_ref']='IPCONTRACT:1'
        if n['id']=='PORT:BLOCKA':n['data'].update({'protocol':'AXI-LITE','direction':'OUT','width_bits':32})
        if n['id']=='PORT:IP1':n['data'].update({'protocol':'AXI-LITE','direction':'IN','width_bits':32})
        if n['id']=='BLOCK:A':
            n['data']['integration_contract_profile']='exact_digital_integration_v1'
            n['data']['exact_integration_contract']={
                'required_port_ids':['PORT:BLOCKA'],'ip_instance_ids':['IP:1'],
                'clock_domain_ref':'CLK:0','reset_domain_ref':'RST:0',
                'address_region_ids':[], 'address_map_policy':'NO_MAP'}
    d['edges'].append({'id':'EXACT-CONNECT-1','kind':'CONNECTS_TO','src':'PORT:BLOCKA','dst':'PORT:IP1',
                       'data':{},'source_refs':[],'source_line':None})
    d['engineering_digest']=engineering_digest(d)
    return d


class TestExactIntegration(unittest.TestCase):
    def findings(self,d):return evaluate_exact_integration(d,['BLOCK:A','IP:1'])
    def errors(self,d):return [f.message for f in self.findings(d) if f.severity=='BLOCKER']

    def test_01_structural_reference_pass(self):
        d=example(); self.assertEqual(self.errors(d),[])
        self.assertEqual(len(self.findings(d)),4)

    def test_02_unrecognized_profile_rejected(self):
        d=example();next(n for n in d['nodes'] if n['id']=='BLOCK:A')['data']['integration_contract_profile']='fake'
        self.assertTrue(self.errors(d))

    def test_03_unqualified_binding_state_not_enough(self):
        d=example();next(n for n in d['nodes'] if n['id']=='IP:1')['data'].pop('contract_ref')
        self.assertIn('missing typed IP_INSTANCE/IP_CONTRACT',str(self.errors(d)))

    def test_04_fake_supplier_rights_source_blocked(self):
        d=example();next(n for n in d['nodes'] if n['id']=='IPCONTRACT:1')['data']['rights_source_ref']='FABRICATED'
        self.assertIn('rights_source_ref',str(self.errors(d)))

    def test_05_version_mismatch_blocked(self):
        d=example();next(n for n in d['nodes'] if n['id']=='IPCONTRACT:1')['data']['version']='BAD'
        self.assertIn('conflicts',str(self.errors(d)))

    def test_06_fake_connectivity_edge_not_sufficient(self):
        d=example();d['edges']=[e for e in d['edges'] if e['id']!='EXACT-CONNECT-1']
        self.assertIn('PORT-to-PORT',str(self.errors(d)))

    def test_07_protocol_and_width_mismatch(self):
        d=example();next(n for n in d['nodes'] if n['id']=='PORT:IP1')['data']['width_bits']=64
        self.assertIn('protocol/width mismatch',str(self.errors(d)))

    def test_08_direction_mismatch(self):
        d=example();next(n for n in d['nodes'] if n['id']=='PORT:IP1')['data']['direction']='OUT'
        self.assertIn('OUT requires IN/INOUT peer',str(self.errors(d)))

    def test_09_clock_and_reset_refs_required(self):
        d=example();next(n for n in d['nodes'] if n['id']=='BLOCK:A')['data']['exact_integration_contract']['reset_domain_ref']='CLK:0'
        self.assertIn('typed RESET_DOMAIN',str(self.errors(d)))

    def test_10_missing_declared_port_inventory(self):
        d=example();next(n for n in d['nodes'] if n['id']=='BLOCK:A')['data']['exact_integration_contract']['required_port_ids']=[]
        self.assertIn('complete inventory',str(self.errors(d)))

    def test_11_missing_address_map_policy(self):
        d=example();next(n for n in d['nodes'] if n['id']=='BLOCK:A')['data']['exact_integration_contract']['address_map_policy']='UNKNOWN'
        self.assertIn('address_map_policy',str(self.errors(d)))

    def test_12_address_region_overlap(self):
        d=example()
        ids=[]
        for i,base in enumerate((0x1000,0x1000)):
            rid=f'ADDR:{i}'; ids.append(rid)
            d['nodes'].append({'id':rid,'kind':'ADDRESS_REGION','name':rid,'origin':'ENGINEERING_PROPOSAL',
                               'status':'CANDIDATE','source_refs':[],'source_line':None,
                               'data':{'owner':'BLOCK:A','base':base,'size_bytes':0x1000,
                                       'access':'RW','csr_definition_ref':'IPCONTRACT:1'}})
        c=next(n for n in d['nodes'] if n['id']=='BLOCK:A')['data']['exact_integration_contract']
        c['address_region_ids']=ids;c['address_map_policy']='MAPPED'
        self.assertIn('ADDRESS_OVERLAP',str(self.errors(d)))

    def test_13_incomplete_strict_profile_blocks_gate(self):
        d=example();next(n for n in d['nodes'] if n['id']=='IP:1')['data'].pop('contract_ref')
        r=evaluate_implementation_completeness(d,['BLOCK:A','IP:1'])
        self.assertFalse(r.ok_for_implementation())
        self.assertTrue(any(f.area=='exact_ip_qualified_definition' for f in r.blockers))

    def test_14_projection_never_dispatches_and_stale_auth_blocked(self):
        d=example();prior=copy.deepcopy(d)
        wp=project_work_package(d,scope_node_ids=['BLOCK:A','IP:1'],expected_revision=d['revision'],
                                expected_engineering_digest=engineering_digest(d))
        self.assertEqual(d,prior)
        self.assertFalse(wp['governance']['dispatch_authorized'])
        self.assertFalse(wp['governance']['implementation_authorized'])

    def test_15_missing_integration_contract_block(self):
        d=example();next(n for n in d['nodes'] if n['id']=='BLOCK:A')['data'].pop('exact_integration_contract')
        self.assertIn('exact_integration_contract',str(self.errors(d)))

if __name__=='__main__':unittest.main()

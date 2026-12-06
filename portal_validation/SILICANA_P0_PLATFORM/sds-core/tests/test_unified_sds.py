"""Adversarial tests for candidate model semantics (not implementation completeness)."""
from pathlib import Path
import unittest,json,sys,copy,hashlib
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'src'))
import unified_sds as u
FACTS=json.loads((ROOT/'fixtures/earlgrey_verified_excerpt.json').read_text())
LEGACY_PATH=ROOT/'fixtures/legacy_s013_sds_v03.json'
LEGACY=json.loads(LEGACY_PATH.read_text())
class SDSUnified(unittest.TestCase):
    def setUp(self): self.s=u.make_supplier_sds(FACTS)
    def codes(self,s=None,severity='ERROR'):
        return [x['code'] for x in u.validate(self.s if s is None else s) if x['severity']==severity]
    def node(self,kind):return next(n for n in self.s['nodes'] if n['kind']==kind)
    def route(self):return next(e for e in self.s['edges'] if e['kind']=='ROUTE_TO')
    def test_01_source_unification_valid(self):self.assertEqual(self.codes(),[])
    def test_02_public_source_not_approved(self):self.assertFalse(self.s['authorizations']['customer_approved'])
    def test_03_no_dispatch(self):self.assertFalse(self.s['authorizations']['dmc_dispatch'])
    def test_04_schema_distinguishes_fabric_endpoint(self):self.assertEqual(len([n for n in self.s['nodes'] if n['kind']=='FABRIC_ENDPOINT']),6)
    def test_05_six_true_subset_routes(self):self.assertEqual(len([e for e in self.s['edges'] if e['kind']=='ROUTE_TO']),6)
    def test_06_no_false_ibex_to_peri_route(self):
        self.assertFalse(any(e['src']=='EP:rv_core_ibex.corei' and e['dst']=='EP:peri' for e in self.s['edges']))
    def test_07_four_known_bases(self):
        self.assertEqual(sorted(n['data']['base'] for n in self.s['nodes'] if n['kind']=='ADDRESS_ANCHOR'), [0x40000000,0x40010000,0x40020000,0x40030000])
    def test_08_never_invent_region_sizes(self):
        self.assertTrue(all(n['data']['size_bytes'] is None for n in self.s['nodes'] if n['kind']=='ADDRESS_ANCHOR'))
    def test_09_unknown_extent_blocks(self):self.assertEqual(self.codes(severity='BLOCKER').count('ADDRESS_EXTENT_UNKNOWN'),4)
    def test_10_mutable_master_rejected_as_pin(self):self.assertEqual(self.codes(severity='BLOCKER').count('SOURCE_NOT_PINNED'),2)
    def test_11_unresolved_clock_binding_blocks(self):self.assertEqual(self.codes(severity='BLOCKER').count('DOMAIN_MAPPING_UNKNOWN'),6)
    def test_12_duplicate_node(self):
        self.s['nodes'].append(copy.deepcopy(self.s['nodes'][0]));self.assertIn('DUPLICATE_NODE_ID',self.codes())
    def test_13_duplicate_edge(self):
        self.s['edges'].append(copy.deepcopy(self.s['edges'][0]));self.assertIn('DUPLICATE_EDGE_ID',self.codes())
    def test_14_dangling_route(self):
        self.route()['dst']='EP:missing';self.assertIn('DANGLING_EDGE',self.codes())
    def test_15_reverse_role_route(self):
        e=self.route();e['src'],e['dst']=e['dst'],e['src'];self.assertIn('ROUTE_ROLE',self.codes())
    def test_16_duplicate_route(self):
        cp=copy.deepcopy(self.route());cp['id']='NEW_EDGE';self.s['edges'].append(cp);self.assertIn('DUPLICATE_ROUTE',self.codes())
    def test_17_wrong_endpoint_owner(self):
        ep=self.node('FABRIC_ENDPOINT');ep['data']['fabric_ref']='BAD';self.assertIn('FABRIC_REF',self.codes())
    def test_18_missing_reset_is_error(self):
        ep=self.node('FABRIC_ENDPOINT');ep['data']['reset_port']='';self.assertIn('FABRIC_DOMAIN_PORT_UNKNOWN',self.codes())
    def test_19_unsupported_source_provenance(self):
        ep=self.node('FABRIC_ENDPOINT');ep['source_refs']=['FAKE'];self.assertIn('UNKNOWN_SOURCE_REF',self.codes())
    def test_20_illegal_authority_rejected_by_schema(self):
        self.s['authorizations']['dmc_dispatch']=True;self.assertIn('SCHEMA',self.codes())
    def test_21_multiple_parents(self):
        self.s['edges'].append({'id':'NEW','kind':'CONTAINS','src':'FAB:MAIN','dst':'PD:Main','source_refs':['TOP'],'source_line':14,'data':{}})
        self.assertIn('MULTIPLE_PARENTS',self.codes())
    def test_22_cycle(self):
        self.s['edges'].append({'id':'NEW','kind':'CONTAINS','src':'FAB:MAIN','dst':'SOC:EARLGREY','source_refs':['XBAR'],'source_line':3,'data':{}})
        self.assertIn('CONTAINMENT_CYCLE',self.codes())
    def test_23_duplicate_address_base(self):
        ns=[n for n in self.s['nodes'] if n['kind']=='ADDRESS_ANCHOR'];ns[1]['data']['base']=ns[0]['data']['base']
        self.assertIn('DUPLICATE_ADDRESS_BASE',self.codes())
    def test_24_unknown_base_invalid(self):
        self.node('ADDRESS_ANCHOR')['data']['base']='somewhere';self.assertIn('INVALID_ADDRESS_BASE',self.codes())
    def test_25_cross_extent_overlap_when_known(self):
        ns=[n for n in self.s['nodes'] if n['kind']=='ADDRESS_ANCHOR'];ns[0]['data']['size_bytes']=0x11000;ns[1]['data']['size_bytes']=0x1000
        self.assertIn('ADDRESS_OVERLAP',self.codes())
    def test_26_known_clock_reset_port_is_not_bogus_domain_binding(self):
        self.assertTrue(all(n['data']['domain_binding']=='UNRESOLVED' for n in self.s['nodes'] if n['kind']=='FABRIC_ENDPOINT'))
    def test_27_input_intent_separate_project(self):
        c=u.make_intake_sds(LEGACY,hashlib.sha256(LEGACY_PATH.read_bytes()).hexdigest())
        self.assertNotEqual(c['project_id'],self.s['project_id'])
        self.assertEqual(len(c['intake']['records']),31)
        self.assertEqual(c['nodes'],[])
        self.assertEqual(self.codes(c),[])
    def test_28_intake_records_immutable(self):
        c=u.make_intake_sds(LEGACY,hashlib.sha256(LEGACY_PATH.read_bytes()).hexdigest())
        c['intake']['records'][0]['data']['locator']='tampered.md'
        self.assertIn('INTAKE_MUTATED',self.codes(c))
    def test_29_intake_cannot_forge_approval(self):
        c=u.make_intake_sds(LEGACY,'hash');c['intake']['approved']=True
        self.assertIn('SCHEMA',self.codes(c))
    def test_30_cross_project_source_ref_rejected(self):
        self.node('PRODUCT')['source_refs']=['SRC-CUSTOMER-001']
        self.assertIn('UNKNOWN_SOURCE_REF',self.codes())
    def test_31_bad_schema_node_kind(self):
        self.node('PRODUCT')['kind']='MAGIC';self.assertIn('SCHEMA',self.codes())
    def test_32_missing_csr_block_rejected(self):
        self.s['nodes'].append({'id':'REG:X','kind':'REGISTER','name':'x','status':'CANDIDATE','origin':'ENGINEERING_PROPOSAL','source_refs':[],'source_line':None,'data':{'block_ref':'NO_SUCH'}})
        self.assertIn('REGISTER_BLOCK_REF',self.codes())
    def test_33_unknown_source_line_mismatch(self):
        self.node('PRODUCT')['source_refs']=[];self.assertIn('SOURCE_LOCATION_MISMATCH',self.codes()) # A source line with no source identity must fail
    def test_34_legacy_ref_cannot_claim_supplier_line(self):
        c=u.make_intake_sds(LEGACY,'hash');c['nodes'].append({'id':'TEST','kind':'PRODUCT','name':'x','status':'CANDIDATE','origin':'CUSTOMER_SOURCE','source_refs':['PRODUCT-001'],'source_line':4,'data':{}})
        self.assertIn('SOURCE_LOCATION_MISMATCH',self.codes(c))
    def test_35_root_sds_is_single_object(self):
        self.assertEqual(set(self.s).issuperset({'intake','source_catalog','nodes','edges','authorizations'}),True)
if __name__=='__main__':unittest.main(verbosity=2)

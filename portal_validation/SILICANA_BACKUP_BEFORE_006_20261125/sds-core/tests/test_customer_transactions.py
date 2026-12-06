import copy,json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'src'))
import unified_sds as u
import customer_transactions as c

class CustomerTransactions(unittest.TestCase):
    def setUp(self):self.s=c.create('TEST-PROJECT','Test Product')
    def tx(self,op):
        self.s=c.transaction(self.s,op,self.s['revision'],u.sha(self.s))
        return self.s
    def test_01_new_project_valid(self):self.assertFalse([x for x in u.validate(self.s) if x['severity']=='ERROR'])
    def test_02_new_project_unapproved(self):self.assertFalse(any(self.s['authorizations'].values()))
    def test_03_new_product_preserves_entered_provenance(self):
        n=self.s['nodes'][0];self.assertEqual(n['source_refs'],['STUDIO-EVENT-00001'])
    def test_04_customer_directive_append_and_hash(self):
        old=u.sha(self.s);self.tx({'action':'DECLARE_PLANE','plane':'CONTROL'});
        self.assertNotEqual(old,u.sha(self.s));self.assertEqual(self.s['revision'],1)
        self.assertEqual(self.s['intake']['records_sha256'],u.sha(self.s['intake']['records']))
    def test_05_customer_intent_capture(self):
        self.tx({'action':'ADD_REQUIREMENT','statement':'Measured latency target to be defined by customer'})
        self.assertEqual(next(n for n in self.s['nodes'] if n['kind']=='REQUIREMENT')['data']['measure_definition'],'NOT_PARSED')
    def test_06_unknown_vendor_version_not_invented(self):
        self.tx({'action':'NOMINATE_IP','name':'UCIe PHY','mandate':'MANDATED'})
        d=self.s['nodes'][-1]['data'];self.assertIsNone(d['vendor']);self.assertIsNone(d['version']);self.assertEqual(d['technology'],'UNKNOWN')
    def test_07_mandated_replacement_rejected(self):
        self.tx({'action':'NOMINATE_IP','name':'UCIe PHY','mandate':'MANDATED'});before=u.sha(self.s)
        with self.assertRaisesRegex(c.Rejected,'MANDATED'):
            self.tx({'action':'PROPOSE_IP_REPLACEMENT','ip_id':'IP:0001','new_ip_name':'Other PHY'})
        self.assertEqual(before,u.sha(self.s))
    def test_08_preferred_replacement_is_only_proposal(self):
        self.tx({'action':'NOMINATE_IP','name':'CPU','mandate':'PREFERRED'})
        self.tx({'action':'PROPOSE_IP_REPLACEMENT','ip_id':'IP:0001','new_ip_name':'Alternative CPU'})
        d=self.s['nodes'][-1]
        self.assertEqual(d['kind'],'DECISION');self.assertEqual(d['status'],'UNRESOLVED')
        self.assertEqual(self.s['nodes'][1]['name'],'CPU')
        self.assertFalse(any(self.s['authorizations'].values()))
    def test_09_directed_flow_uses_distinct_kind(self):
        self.tx({'action':'NOMINATE_IP','name':'A','mandate':'MANDATED'})
        self.tx({'action':'NOMINATE_IP','name':'B','mandate':'MANDATED'})
        self.tx({'action':'INTENDED_FLOW','src':'IP:0001','dst':'IP:0002'})
        flows=[e for e in self.s['edges'] if e['kind']=='INTENDED_FLOW']
        self.assertEqual(len(flows),1);self.assertEqual(flows[0]['data']['protocol'],None)
        self.assertIn('FLOW_NOT_ELABORATED',[i['code'] for i in u.validate(self.s)])
    def test_10_flow_unknown_ip_rejected(self):
        with self.assertRaises(c.Rejected):self.tx({'action':'INTENDED_FLOW','src':'IP:0001','dst':'IP:0002'})
    def test_11_assign_ip_requires_declared_plane(self):
        with self.assertRaises(c.Rejected):self.tx({'action':'NOMINATE_IP','name':'CPU','mandate':'MANDATED','plane':'CONTROL'})
    def test_12_ip_plane_hierarchy(self):
        self.tx({'action':'DECLARE_PLANE','plane':'CONTROL'})
        self.tx({'action':'NOMINATE_IP','name':'CPU','mandate':'MANDATED','plane':'CONTROL'})
        self.assertTrue(any(e['kind']=='CONTAINS' and e['src']=='PLANE:CONTROL' and e['dst']=='IP:0001' for e in self.s['edges']))
    def test_13_stale_revision_rejected(self):
        with self.assertRaisesRegex(c.Rejected,'Stale'):c.transaction(self.s,{'action':'DECLARE_PLANE','plane':'CONTROL'},44,u.sha(self.s))
    def test_14_stale_hash_rejected(self):
        with self.assertRaisesRegex(c.Rejected,'Stale'):c.transaction(self.s,{'action':'DECLARE_PLANE','plane':'CONTROL'},0,'bogus')
    def test_15_forged_authority_action_rejected(self):
        with self.assertRaises(c.Rejected):self.tx({'action':'APPROVE_GOLDEN'})
    def test_16_duplicate_ip_name_rejected(self):
        self.tx({'action':'NOMINATE_IP','name':'CPU','mandate':'MANDATED'})
        with self.assertRaises(c.Rejected):self.tx({'action':'NOMINATE_IP','name':'cpu','mandate':'PREFERRED'})
    def test_17_unknown_fields_rejected(self):
        with self.assertRaises(c.Rejected):self.tx({'action':'DECLARE_PLANE','plane':'CONTROL','authorization':True})
    def test_18_duplicate_plane_rejected(self):
        self.tx({'action':'DECLARE_PLANE','plane':'CONTROL'})
        with self.assertRaises(c.Rejected):self.tx({'action':'DECLARE_PLANE','plane':'CONTROL'})
    def test_19_duplicate_flow_rejected(self):
        for name in ('A','B'):self.tx({'action':'NOMINATE_IP','name':name,'mandate':'OPEN'})
        o={'action':'INTENDED_FLOW','src':'IP:0001','dst':'IP:0002'}
        self.tx(o)
        with self.assertRaises(c.Rejected):self.tx(o)
    def test_20_mutated_directives_blocked(self):
        self.tx({'action':'NOMINATE_IP','name':'CPU','mandate':'MANDATED'})
        self.s['intake']['records'][1]['data']['entered']['name']='FORGED'
        self.assertIn('INTAKE_MUTATED',[i['code'] for i in u.validate(self.s)])
    def test_21_store_atomic_history_persists(self):
        with tempfile.TemporaryDirectory() as d:
            store=c.LocalStore(Path(d)/'state.json')
            state=store.initialize('TEMP','Product');old=u.sha(state)
            state=store.commit({'action':'DECLARE_PLANE','plane':'CONTROL'},0,old)
            loaded=store.load()
            self.assertEqual(loaded['sds'],state)
            self.assertEqual(loaded['history'][1]['previous_sha256'],old)
    def test_22_store_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            store=c.LocalStore(Path(d)/'state.json');store.initialize('A','Product')
            with self.assertRaises(c.Rejected):store.initialize('B','Other')
    def test_23_store_detects_tampered_state(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'state.json';store=c.LocalStore(path)
            store.initialize('A','Product');p=json.loads(path.read_text());p['sds']['nodes'][0]['name']='Tampered'
            path.write_text(json.dumps(p))
            with self.assertRaisesRegex(c.Rejected,'audit log'):store.load()
    def test_24_store_detects_audit_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'state.json';store=c.LocalStore(path)
            store.initialize('A','Product');p=json.loads(path.read_text());p['history'][0]['result_sha256']='other'
            path.write_text(json.dumps(p))
            with self.assertRaisesRegex(c.Rejected,'audit log'):store.load()
    def test_25_storage_rejects_stale_concurrent_writer(self):
        with tempfile.TemporaryDirectory() as d:
            store=c.LocalStore(Path(d)/'state.json');s=store.initialize('A','Product')
            store.commit({'action':'DECLARE_PLANE','plane':'CONTROL'},0,u.sha(s))
            with self.assertRaisesRegex(c.Rejected,'Stale'):
                store.commit({'action':'DECLARE_PLANE','plane':'DATAPATH'},0,u.sha(s))
    def test_26_new_flow_bad_role_rejected(self):
        self.tx({'action':'DECLARE_PLANE','plane':'CONTROL'})
        s=copy.deepcopy(self.s)
        s['edges'].append({'id':'FORGED','kind':'INTENDED_FLOW','src':'PRODUCT:ROOT','dst':'PLANE:CONTROL','source_refs':['STUDIO-EVENT-00001'],'source_line':None,'data':{'intent_state':'CUSTOMER_DIRECTED_UNVERIFIED'}})
        self.assertIn('FLOW_NOT_IP_INSTANCE',[i['code'] for i in u.validate(s)])
    def test_27_forged_flow_approval_rejected(self):
        self.tx({'action':'NOMINATE_IP','name':'A','mandate':'OPEN'})
        self.tx({'action':'NOMINATE_IP','name':'B','mandate':'OPEN'})
        self.tx({'action':'INTENDED_FLOW','src':'IP:0001','dst':'IP:0002'})
        edge=next(e for e in self.s['edges'] if e['kind']=='INTENDED_FLOW')
        edge['data']['intent_state']='VERIFIED'
        self.assertIn('UNSUPPORTED_FLOW_CLAIM',[i['code'] for i in u.validate(self.s)])
    def test_28_all_canon_fields_preserved(self):
        self.tx({'action':'NOMINATE_IP','name':'CPU','mandate':'MANDATED'})
        self.assertEqual(self.s['schema_version'],'silicana-sds-v0.4-unified-candidate')
        self.assertEqual(self.s['authorizations']['dmc_dispatch'],False)
        self.assertEqual(self.s['coverage']['ip_qualification_complete'],False)
    def test_29_no_hidden_generation(self):
        self.tx({'action':'NOMINATE_IP','name':'UCIe Controller','mandate':'MANDATED'})
        self.assertEqual([n['kind'] for n in self.s['nodes']],['PRODUCT','IP_INSTANCE'])
    def test_30_questions_truthfully_report_missing(self):
        self.tx({'action':'NOMINATE_IP','name':'UCIe PHY','mandate':'MANDATED'})
        q=c.questions(self.s)
        self.assertTrue(any('missing vendor' in x for x in q))
        self.assertTrue(any('interfaces' in x for x in q))

if __name__=='__main__':unittest.main(verbosity=2)

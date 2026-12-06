import copy, json, pathlib, sys, unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'src'))
from microarch_elaboration import validate_proposal, prepare_review, apply_reviewed_writeback, canonical_hash, ElaborationError
from unified_sds import validate
ROOT=pathlib.Path(__file__).resolve().parents[2]

class ElaborationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent=json.loads((ROOT/'SLC002_PARENT_PINNED_EXPLORATION.json').read_text())
        cls.proposal=json.loads((ROOT/'SLC002_MICROARCH_PROPOSAL.json').read_text())
    def reviewed(self):
        p=copy.deepcopy(self.proposal); review=prepare_review(self.parent,p)
        review.update(independent_semantic_review='PASS',decision='RECOMMEND_ACCEPT_RESEARCH',reviewer_id='synthetic-reviewer',review_evidence_ref='SYNTHETIC-REVIEW-ONLY')
        approval={'authority_role':'FOUNDER','approver_id':'synthetic-founder','proposal_sha256':canonical_hash(p), 'decision':'APPROVE_RESEARCH_ELABORATION','approval_record_id':'SYNTHETIC-APPROVAL-ONLY'}
        return p,review,approval
    def test_01_mechanical_preflight(self):
        self.assertEqual(validate_proposal(self.parent,self.proposal),[])
        self.assertEqual(prepare_review(self.parent,self.proposal)['mechanical_gate'],'PASS')
    def test_02_default_no_writeback(self):
        review=prepare_review(self.parent,self.proposal)
        with self.assertRaises(ElaborationError):apply_reviewed_writeback(self.parent,self.proposal,review,{})
    def test_03_reject_stale_parent(self):
        altered=copy.deepcopy(self.parent); altered['revision']+=1
        self.assertTrue(validate_proposal(altered,self.proposal))
    def test_04_reject_changed_choice(self):
        p=copy.deepcopy(self.proposal);p['choices']['SL-005']['decision']='FIFO=64';
        _,review,approval=self.reviewed()
        with self.assertRaises(ElaborationError):apply_reviewed_writeback(self.parent,p,review,approval)
    def test_05_reject_missing_fields(self):
        p=copy.deepcopy(self.proposal);del p['choices']['SL-004']
        self.assertIn('CHOICE_IDS_INCOMPLETE',validate_proposal(self.parent,p))
    def test_06_reject_unsafe_fifo(self):
        p=copy.deepcopy(self.proposal);p['decision_details']['fifo']['depth_beats']=0
        self.assertIn('FIFO_CONTRACT_MISMATCH',validate_proposal(self.parent,p))
    def test_07_reject_unsafe_csr(self):
        p=copy.deepcopy(self.proposal);p['decision_details']['csr_transport']['registers'].pop()
        self.assertIn('CSR_REGISTER_SET_MISMATCH',validate_proposal(self.parent,p))
    def test_08_reject_self_review(self):
        p,r,a=self.reviewed();r['reviewer_id']='founder'
        with self.assertRaises(ElaborationError):apply_reviewed_writeback(self.parent,p,r,a)
    def test_09_synthetic_writeback_adds_typed_nodes_no_authority(self):
        p,r,a=self.reviewed();result=apply_reviewed_writeback(self.parent,p,r,a)
        self.assertEqual(result['revision'],self.parent['revision']+1)
        self.assertEqual(len(result['nodes']),len(self.parent['nodes'])+7)
        self.assertEqual(len(result['edges']),len(self.parent['edges'])+7)
        self.assertEqual(result['authorizations'],self.parent['authorizations'])
        self.assertEqual(result['coverage'],self.parent['coverage'])
        self.assertEqual(result['maturity'],'EXPLORATION')
        self.assertEqual([i for i in validate(result) if i['severity']=='ERROR'],[])
        self.assertFalse(any(result['authorizations'].values()))
        self.assertNotEqual(result['engineering_digest'],self.parent['engineering_digest'])
    def test_10_duplicate_writeback_blocked(self):
        p,r,a=self.reviewed(); result=apply_reviewed_writeback(self.parent,p,r,a)
        p['parent_pin']['revision']=result['revision'];p['parent_pin']['engineering_digest']=result['engineering_digest']
        r['proposal_sha256']=canonical_hash(p);r['parent_engineering_digest']=result['engineering_digest'];a['proposal_sha256']=canonical_hash(p)
        with self.assertRaises(ElaborationError):apply_reviewed_writeback(result,p,r,a)
    def test_11_reject_unauthorized_parent(self):
        parent=copy.deepcopy(self.parent);parent['authorizations']['dmc_dispatch']=True
        self.assertTrue(validate_proposal(parent,self.proposal))
    def test_12_reject_missing_independent_review(self):
        p,r,a=self.reviewed();r['independent_semantic_review']='NOT_PERFORMED'
        with self.assertRaises(ElaborationError):apply_reviewed_writeback(self.parent,p,r,a)
    def test_13_reject_wrong_approval_hash(self):
        p,r,a=self.reviewed();a['proposal_sha256']='0'*64
        with self.assertRaises(ElaborationError):apply_reviewed_writeback(self.parent,p,r,a)
    def test_14_original_unchanged(self):
        p,r,a=self.reviewed();before=canonical_hash(self.parent);apply_reviewed_writeback(self.parent,p,r,a)
        self.assertEqual(canonical_hash(self.parent),before)
    def test_15_tbd_denied(self):
        p=copy.deepcopy(self.proposal);p['choices']['SL-002']['decision']='TBD'
        self.assertIn('UNRESOLVED_SLICE_BEHAVIOR',validate_proposal(self.parent,p))

if __name__=='__main__':unittest.main()

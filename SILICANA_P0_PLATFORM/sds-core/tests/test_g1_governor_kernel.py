"""G1 tests: simulated, non-dispatching activity control only."""
import copy, json, unittest, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from governor_g1 import GovernorG1, StagePolicy, GovernorError
from engineering import engineering_digest
FIXTURE=ROOT/'fixtures/I24_SYNTHETIC_TWO_SCOPE_NOT_HARDWARE_EVIDENCE.json'

def get_sds(): return json.loads(FIXTURE.read_text())
def policy(provisional=False): return StagePolicy('RTL',('G1_SIM_ENTRY',),('G1_SIM_EXIT',),provisional)
def setup(two=False):
    g=GovernorG1(get_sds());g.register('A',['BLOCK:A','IP:1'],policy(True))
    if two:g.register('B',['BLOCK:B','IP:2'],policy())
    return g

def ready(g,k='A'):
    return g.qualify_entry(k,{'G1_SIM_ENTRY':'TEST_ONLY_ENTRY'},simulation_policy_ack=True)

class TestG1(unittest.TestCase):
    def test_baseline_starts_blocked(self):
        g=setup();self.assertEqual(g.snapshot('A')['state'],'BLOCKED');self.assertFalse(g.snapshot('A')['dispatch_authorized'])
    def test_no_real_dispatch_from_simulated_authorization(self):
        g=setup();self.assertFalse(ready(g)['dispatch_authorized']);self.assertEqual(g.snapshot('A')['state'],'AUTHORIZED')
    def test_no_start_before_entry(self):
        with self.assertRaises(GovernorError):setup().start('A')
    def test_no_entry_without_explicit_policy_ack(self):
        with self.assertRaises(GovernorError):setup().qualify_entry('A',{'G1_SIM_ENTRY':'x'})
    def test_no_entry_without_complete_evidence(self):
        with self.assertRaises(GovernorError):setup().qualify_entry('A',{},simulation_policy_ack=True)
    def test_no_accept_before_review(self):
        g=setup();ready(g);g.start('A')
        with self.assertRaises(GovernorError):g.accept('A',independent_review_confirmed=True)
    def test_no_review_without_exit_evidence(self):
        g=setup();ready(g);g.start('A')
        with self.assertRaises(GovernorError):g.submit_review('A',{})
    def test_provisional_then_review_then_simulated_acceptance(self):
        g=setup();ready(g);g.start('A');g.provisional('A');g.submit_review('A',{'G1_SIM_EXIT':'TEST_ONLY_EXIT'})
        self.assertEqual(g.accept('A',independent_review_confirmed=True)['state'],'ACCEPTED')
        self.assertFalse(g.snapshot('A')['production_acceptance'])
    def test_provisional_requires_policy(self):
        g=setup(True);ready(g,'B');g.start('B')
        with self.assertRaises(GovernorError):g.provisional('B')
    def test_changed_upstream_selectively_holds_downstream(self):
        g=setup(True);ready(g,'A');ready(g,'B');g.start('A');g.start('B')
        nxt=get_sds();nxt['revision']=1;next(n for n in nxt['nodes'] if n['id']=='BLOCK:B')['name']='changed'
        nxt['engineering_digest']=engineering_digest(nxt)
        out=g.propose_change(nxt,dependency_mapping_complete=True)
        self.assertEqual(out['affected_activity_ids'],['B'])
        self.assertEqual(g.snapshot('A')['state'],'IN_PROGRESS')
        self.assertEqual(g.snapshot('B')['state'],'STALE')
    def test_upstream_change_holds_both(self):
        g=setup(True);ready(g,'A');ready(g,'B')
        nxt=get_sds();nxt['revision']=1;next(n for n in nxt['nodes'] if n['id']=='BLOCK:A')['name']='changed'
        nxt['engineering_digest']=engineering_digest(nxt)
        out=g.propose_change(nxt,dependency_mapping_complete=True)
        self.assertEqual(out['affected_activity_ids'],['A','B'])
    def test_unknown_mapping_holds_all(self):
        g=setup(True);nxt=get_sds();nxt['revision']=1
        out=g.propose_change(nxt,dependency_mapping_complete=False)
        self.assertEqual(out['affected_activity_ids'],['A','B'])
    def test_proposed_change_does_not_mutate_sds(self):
        original=get_sds();g=GovernorG1(original);g.register('A',['BLOCK:A','IP:1'],policy())
        before=copy.deepcopy(original);nxt=copy.deepcopy(original);nxt['revision']=1
        g.propose_change(nxt);self.assertEqual(original,before)
    def test_stale_authorization_blocks_entry(self):
        s=get_sds();next(n for n in s['nodes'] if n['id']=='BLOCK:A')['name']='changed';s['engineering_digest']=engineering_digest(s)
        g=GovernorG1(s);g.register('A',['BLOCK:A','IP:1'],policy())
        with self.assertRaises(GovernorError):g.qualify_entry('A',{'G1_SIM_ENTRY':'x'},simulation_policy_ack=True)
    def test_stale_cannot_resume_on_old_revision(self):
        g=setup();ready(g)
        nxt=get_sds();nxt['revision']=1
        g.propose_change(nxt,dependency_mapping_complete=False)
        with self.assertRaises(GovernorError):g.qualify_entry('A',{'G1_SIM_ENTRY':'x'},simulation_policy_ack=True)
    def test_stage_contract_must_define_evidence(self):
        with self.assertRaises(GovernorError):StagePolicy('RTL',(),('X',))
    def test_event_digests_and_stable_snapshot(self):
        g=setup();self.assertEqual(len(g.events),1);self.assertEqual(len(g.events[0]['event_digest']),64)
        self.assertEqual(g.snapshot('A'),g.snapshot('A'))
    def test_unknown_activity_rejected(self):
        with self.assertRaises(GovernorError):setup().start('missing')
    def test_wrong_project_change_rejected(self):
        g=setup();nxt=get_sds();nxt['project_id']='another';nxt['revision']=1
        with self.assertRaises(GovernorError):g.propose_change(nxt)
    def test_no_false_physical_gate(self):
        g=GovernorG1(get_sds());g.register('PHY',['BLOCK:A','IP:1'],StagePolicy('PHYSICAL',('G1_PHYSICAL_ENTRY',),('G1_PHYSICAL_EXIT',)))
        self.assertEqual(g.snapshot('PHY')['state'],'BLOCKED')
        self.assertFalse(g.snapshot('PHY')['dispatch_authorized'])

if __name__=='__main__':unittest.main()

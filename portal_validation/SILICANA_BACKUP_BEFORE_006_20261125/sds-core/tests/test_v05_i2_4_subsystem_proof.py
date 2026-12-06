"""I2.4: bounded synthetic subsystem; no claim of hardware qualification."""
import copy
import json
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from engineering import engineering_digest
from authority import is_scope_authorized
from subsystem_proof import (analyze_subsystem, compare_subsystem_revisions,
                             SubsystemProofInputError)

FIXTURE = ROOT/'fixtures/I24_SYNTHETIC_TWO_SCOPE_NOT_HARDWARE_EVIDENCE.json'
SCOPES={'A':['BLOCK:A','IP:1'],'B':['BLOCK:B','IP:2']}

def load(): return json.loads(FIXTURE.read_text())
def report(d, scopes=None, digest=None, revision=None):
    return analyze_subsystem(d, scopes=SCOPES if scopes is None else scopes,
      expected_revision=d['revision'] if revision is None else revision,
      expected_engineering_digest=engineering_digest(d) if digest is None else digest)
def edit(d, nid, field='name', value='changed'):
    next(n for n in d['nodes'] if n['id']==nid)[field]=value
    d['engineering_digest']=engineering_digest(d)

class TestI24Subsystem(unittest.TestCase):
    def test_01_two_eligible_specifications_but_never_dispatch(self):
        p=report(load())
        self.assertEqual(p['summary']['eligible_specification_scopes'],['A','B'])
        self.assertFalse(p['summary']['dispatch_authorized'])
        for x in p['scope_packages'].values():
            self.assertEqual(x['governance']['state'],'SPECIFICATION_ELIGIBLE')
            self.assertFalse(x['governance']['dispatch_authorized'])

    def test_02_dependency_direction_and_shared_clocks(self):
        c=report(load())['cross_scope_obligations']
        self.assertEqual(len(c),1)
        self.assertEqual(c[0]['b_requires_a_nodes'],['BLOCK:A'])
        self.assertEqual(c[0]['a_requires_b_nodes'],[])
        self.assertIn('CLK:0',c[0]['shared_upstream_node_ids'])
        self.assertIn('RST:0',c[0]['shared_upstream_node_ids'])
        self.assertIn('EB9',c[0]['direct_cross_scope_edge_ids'])

    def test_03_deterministic_and_nonmutating(self):
        d=load(); orig=copy.deepcopy(d)
        self.assertEqual(report(d),report(d))
        self.assertEqual(d,orig)

    def test_04_upstream_change_invalidates_dependent_scope(self):
        d=load(); edit(d,'BLOCK:A')
        p=report(d)
        self.assertEqual(p['summary']['blocked_specification_scopes'],['A','B'])
        self.assertFalse(is_scope_authorized(d,'IMPLEMENTATION',SCOPES['B'])[0])

    def test_05_downstream_change_does_not_invalidate_upstream_authorization(self):
        d=load(); edit(d,'BLOCK:B')
        self.assertTrue(is_scope_authorized(d,'IMPLEMENTATION',SCOPES['A'])[0])
        self.assertFalse(is_scope_authorized(d,'IMPLEMENTATION',SCOPES['B'])[0])
        p=report(d)
        self.assertEqual(p['summary']['blocked_specification_scopes'],['B'])

    def test_06_shared_clock_change_invalidates_both(self):
        d=load(); edit(d,'CLK:0')
        self.assertEqual(report(d)['summary']['blocked_specification_scopes'],['A','B'])

    def test_07_stale_revision_pin_blocks_all(self):
        d=load(); p=report(d,revision=d['revision']+1)
        self.assertEqual(p['summary']['blocked_specification_scopes'],['A','B'])
        for x in p['scope_packages'].values():
            self.assertIn('REVISION_PIN_MISMATCH',{b['code'] for b in x['governance']['blockers']})

    def test_08_missing_contract_block(self):
        d=load(); d['edges']=[e for e in d['edges'] if e['id']!='EB5']; d['engineering_digest']=engineering_digest(d)
        p=report(d)
        self.assertIn('B',p['summary']['blocked_specification_scopes'])
        self.assertIn('CONTRACT_RESET',{b['code'] for b in p['scope_packages']['B']['governance']['blockers']})

    def test_09_unapproved_proposal_not_promoted(self):
        p=report(load())
        self.assertIn('PORT:IP1',p['scope_packages']['A']['specification']['unapproved_proposals'])
        self.assertFalse(p['summary']['dispatch_authorized'])

    def test_10_duplicate_assignment_rejected(self):
        with self.assertRaises(SubsystemProofInputError):
            report(load(),{'A':['BLOCK:A'],'B':['BLOCK:A']})

    def test_11_requires_two_scopes(self):
        with self.assertRaises(SubsystemProofInputError):
            report(load(),{'A':['BLOCK:A']})

    def test_12_snapshot_diff_reports_authorization_loss(self):
        d=load(); d2=copy.deepcopy(d); edit(d2,'BLOCK:A')
        q=compare_subsystem_revisions(d,d2,scopes=SCOPES)
        self.assertEqual([v['scope'] for v in q['affected_scopes']],['A','B'])
        self.assertTrue(all(v['new_state']=='BLOCKED' for v in q['affected_scopes']))

    def test_13_no_false_hardware_success_or_dispatch(self):
        p=report(load())
        self.assertIn('Synthetic',p['limitations'])
        for name in SCOPES:
            self.assertFalse(p['scope_packages'][name]['governance']['dispatch_authorized'])

    def test_14_independent_copy_of_package_does_not_touch_sds(self):
        d=load(); p=report(d)
        p['scope_packages']['A']['specification']['related_nodes'][0]['name']='TAMPER'
        self.assertNotIn('TAMPER',[n['name'] for n in d['nodes']])

    def test_15_tampered_authority_blocks_only_affected_and_dependents(self):
        d=load()
        # Mutate B grant transaction, preserving A grant.
        last=next(t for t in reversed(d['authorization_log']) if t['gate']=='IMPLEMENTATION' and t['scope_node_ids']==SCOPES['B'])
        last['actor']='TAMPER'
        p=report(d)
        self.assertEqual(p['summary']['blocked_specification_scopes'],['B'])

if __name__=='__main__': unittest.main()

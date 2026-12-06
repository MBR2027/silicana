"""I2.3.1: canonical dependency integrity; scoped authorization and projection."""
import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from test_v05_i1_3_adversarial import _minimal, AUTH
from migrate import migrate_v04_to_v05
from engineering import scoped_dependency_fingerprint, DependencyClosureError, engineering_digest
from authority import attach_validated_evidence, grant_scope_authority, is_scope_authorized
from work_packages import project_work_package


def node(id):
    return {'id': id, 'kind': 'BLOCK', 'name': id, 'status': 'CANDIDATE',
            'origin': 'CUSTOMER_SOURCE', 'source_refs': [], 'source_line': None, 'data': {}}


def edge(id, kind, src, dst):
    return {'id': id, 'kind': kind, 'src': src, 'dst': dst,
            'source_refs': [], 'source_line': None, 'data': {}}


def basic():
    d = migrate_v04_to_v05(_minimal())
    d['edges'] = [edge('E1', 'CONTAINS', 'PRODUCT:ROOT', 'BLOCK:A')]
    d['nodes'].extend([node('BLOCK:B'), node('BLOCK:UNRELATED')])
    d['edges'].append(edge('E2', 'DEPENDS_ON', 'BLOCK:A', 'BLOCK:B'))
    d['scope_boundary'] = ['BLOCK:A']
    return d


def grant_intent(d, scope):
    d = attach_validated_evidence(d, evidence_id='EV:INTENT', kind='review',
                                  supports=scope, provenance='VALIDATED_REVIEW_RECORD')
    return grant_scope_authority(d, gate='PRODUCT_INTENT', scope_node_ids=scope, **AUTH)


class TestDependencyIntegrity(unittest.TestCase):
    def test_canonical_src_dst_upstream_change_invalidates(self):
        d = grant_intent(basic(), ['BLOCK:A'])
        self.assertTrue(is_scope_authorized(d, 'PRODUCT_INTENT', ['BLOCK:A'])[0])
        d['nodes'][next(i for i,n in enumerate(d['nodes']) if n['id']=='BLOCK:B')]['name'] = 'changed'
        self.assertFalse(is_scope_authorized(d, 'PRODUCT_INTENT', ['BLOCK:A'])[0])

    def test_unrelated_node_change_preserves_authorization(self):
        d = grant_intent(basic(), ['BLOCK:A'])
        d['nodes'][next(i for i,n in enumerate(d['nodes']) if n['id']=='BLOCK:UNRELATED')]['name']='changed'
        self.assertTrue(is_scope_authorized(d, 'PRODUCT_INTENT', ['BLOCK:A'])[0])

    def test_parent_hierarchy_change_invalidates(self):
        d = grant_intent(basic(), ['BLOCK:A'])
        d['nodes'][0]['name'] = 'New parent'
        self.assertFalse(is_scope_authorized(d, 'PRODUCT_INTENT', ['BLOCK:A'])[0])

    def test_reverse_dependent_change_does_not_invalidate(self):
        d = basic()
        d['nodes'].append(node('BLOCK:DEPENDENT'))
        d['edges'].append(edge('E-OTHER', 'DEPENDS_ON', 'BLOCK:DEPENDENT', 'BLOCK:B'))
        d = grant_intent(d, ['BLOCK:A'])
        # Existing incident edges do not change; B's downstream dependent is not A's input.
        d['nodes'][-1]['name'] = 'Changed dependent'
        self.assertTrue(is_scope_authorized(d, 'PRODUCT_INTENT', ['BLOCK:A'])[0])

    def test_unknown_edge_on_reachable_dependency_rejected(self):
        d = basic()
        d['edges'].append(edge('EX', 'UNRECOGNIZED', 'BLOCK:B', 'BLOCK:UNRELATED'))
        with self.assertRaises(DependencyClosureError):
            scoped_dependency_fingerprint(d, ['BLOCK:A'])

    def test_stale_authorization_blocks_projected_package(self):
        from test_v05_i2_3_work_packages import full, emit
        d=full()
        self.assertEqual(emit(d)['governance']['state'], 'SPECIFICATION_ELIGIBLE')
        d['nodes'][next(i for i,n in enumerate(d['nodes']) if n['id']=='CLK:0')]['name']='new upstream clock'
        p=emit(d)
        self.assertEqual(p['governance']['state'], 'BLOCKED')
        self.assertFalse(p['governance']['implementation_authorized'])
        self.assertFalse(p['governance']['dispatch_authorized'])
        self.assertIn('IMPLEMENTATION_AUTHORITY', {b['code'] for b in p['governance']['blockers']})

if __name__ == '__main__':
    unittest.main()

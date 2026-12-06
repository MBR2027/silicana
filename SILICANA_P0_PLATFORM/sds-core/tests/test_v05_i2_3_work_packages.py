"""I2.3 deterministic governor-facing, non-dispatch SDS slice contract tests."""
import copy
import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from test_v05_i2_2_contracts import _base, _add_full_contracts, _ready, AUTH
from migrate import migrate_v04_to_v05
from engineering import engineering_digest
from authority import grant_scope_authority
from work_packages import project_work_package, WorkPackageInputError

SCOPE = ['PRODUCT:ROOT', 'BLOCK:A', 'IP:1']


def full():
    d = _ready(_add_full_contracts(_base()), SCOPE)
    d = grant_scope_authority(d, gate='PRODUCT_INTENT', scope_node_ids=SCOPE, **AUTH)
    d = grant_scope_authority(d, gate='IMPLEMENTATION', scope_node_ids=SCOPE, **AUTH)
    return d


def emit(d, scope=SCOPE, digest=None, revision=None):
    return project_work_package(d, scope_node_ids=scope,
        expected_revision=d['revision'] if revision is None else revision,
        expected_engineering_digest=engineering_digest(d) if digest is None else digest)


class TestWorkPackageProjection(unittest.TestCase):
    def test_01_deterministic_and_non_mutating(self):
        d = full()
        original = copy.deepcopy(d)
        first, second = emit(d), emit(d)
        self.assertEqual(json.dumps(first, sort_keys=True), json.dumps(second, sort_keys=True))
        self.assertEqual(d, original)
        self.assertEqual(first['governance']['state'], 'SPECIFICATION_ELIGIBLE')
        self.assertFalse(first['governance']['dispatch_authorized'])
        self.assertEqual(first['source']['revision'], 0)
        self.assertTrue(first['source']['projection_fingerprint'])

    def test_02_unqualified_contract_blocks(self):
        d = migrate_v04_to_v05(_base())
        p = emit(d)
        self.assertEqual(p['governance']['state'], 'BLOCKED')
        codes = {b['code'] for b in p['governance']['blockers']}
        self.assertIn('CONTRACT_IP_BINDING', codes)
        self.assertIn('IMPLEMENTATION_AUTHORITY', codes)

    def test_03_stale_revision_and_digest_block(self):
        d = full()
        p = emit(d, digest='0' * 64, revision=d['revision'] + 1)
        codes = {b['code'] for b in p['governance']['blockers']}
        self.assertIn('REVISION_PIN_MISMATCH', codes)
        self.assertIn('ENGINEERING_DIGEST_MISMATCH', codes)

    def test_04_modified_content_invalidate_grant(self):
        d = full()
        prior_digest = engineering_digest(d)
        d['nodes'][1]['name'] = 'Changed block'
        p = emit(d, digest=prior_digest)
        self.assertEqual(p['governance']['state'], 'BLOCKED')
        self.assertIn('IMPLEMENTATION_AUTHORITY', {x['code'] for x in p['governance']['blockers']})

    def test_05_tampered_grant_blocked(self):
        d = full()
        d['authorization_log'][-1]['actor'] = 'tampered'
        p = emit(d)
        self.assertIn('IMPLEMENTATION_AUTHORITY', {x['code'] for x in p['governance']['blockers']})

    def test_06_unknown_edge_fails_closed(self):
        d = full()
        d['edges'].append({'id': 'E-UNKNOWN', 'kind': 'UNRECOGNIZED_LINK', 'src': 'IP:1',
                           'dst': 'BLOCK:A', 'data': {}, 'source_refs': [], 'source_line': None})
        p = emit(d)
        codes = {x['code'] for x in p['governance']['blockers']}
        self.assertIn('UNKNOWN_DEPENDENCY_KIND', codes)
        self.assertEqual(p['governance']['state'], 'BLOCKED')

    def test_07_proposal_not_promoted(self):
        d = full()
        p = emit(d)
        self.assertIn('PORT:IP1', p['specification']['unapproved_proposals'])
        self.assertEqual(p['specification']['related_nodes'][0]['status'], 'CANDIDATE')

    def test_08_cross_scope_shared_edge_is_exposed(self):
        d = full()
        d['nodes'].append({'id': 'BLOCK:OTHER', 'kind': 'BLOCK', 'name': 'other',
                           'status': 'CANDIDATE', 'origin': 'ENGINEERING_PROPOSAL',
                           'data': {}, 'source_refs': [], 'source_line': None})
        d['edges'].append({'id': 'E-SHARED', 'kind': 'INTENDED_FLOW', 'src': 'BLOCK:OTHER',
                           'dst': 'IP:1', 'data': {}, 'source_refs': [], 'source_line': None})
        p = emit(d)
        self.assertIn('E-SHARED', [x['id'] for x in p['specification']['cross_scope_edges']])
        self.assertEqual(p['governance']['state'], 'BLOCKED')  # stale grant

    def test_09_scope_identity_and_unknown_scope_fail(self):
        d = full()
        with self.assertRaises(WorkPackageInputError):
            emit(d, scope=['GHOST'])
        with self.assertRaises(WorkPackageInputError):
            emit(d, scope=['IP:1', 'IP:1'])

    def test_10_v04_never_implementation_ready(self):
        d = _add_full_contracts(_base())
        p = emit(d)
        self.assertEqual(p['governance']['state'], 'BLOCKED')
        self.assertIn('SCHEMA_VERSION', {x['code'] for x in p['governance']['blockers']})

    def test_11_detached_package_does_not_mutate_sds(self):
        d = full()
        p = emit(d)
        p['specification']['related_nodes'][0]['name'] = 'FORGED'
        self.assertNotEqual(d['nodes'][0]['name'], 'FORGED')

    def test_12_dependency_referenced_from_selected_node(self):
        d = full()
        d['nodes'].append({'id': 'CONSTRAINT:EXT', 'kind': 'CONSTRAINT', 'name': 'Ext',
                           'status': 'CANDIDATE', 'origin': 'CUSTOMER_SOURCE',
                           'data': {'units': 'ns'}, 'source_refs': [], 'source_line': None})
        d['edges'].append({'id': 'E-DEPEND', 'kind': 'DEPENDS_ON', 'src': 'IP:1',
                           'dst': 'CONSTRAINT:EXT', 'data': {}, 'source_refs': [], 'source_line': None})
        p = emit(d)
        self.assertIn('CONSTRAINT:EXT', p['specification']['engineering_node_ids'])
        self.assertIn('CONSTRAINT:EXT', p['specification']['constraints'])


if __name__ == '__main__':
    unittest.main()

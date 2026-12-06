"""SLC-003.2: adversarial in-memory EU tuple and lease behavior.

Synthetic runtime fixtures exercise the Governor but are NOT hardware evidence,
and mocked work-package eligibility does not prove SDS elaboration readiness.
"""
import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from governor_g1 import GovernorG1, GovernorError, ProvisionalLease, StagePolicy, UnitActivityKey


def fixture(*, cycle=False):
    names = ('EU:A', 'EU:B', 'EU:C', 'EU:D')
    links = [('EU:A', 'EU:B'), ('EU:B', 'EU:C')]
    if cycle:
        links = [('EU:A', 'EU:B'), ('EU:B', 'EU:A')]
    return {
        'schema_version': 'silicana-sds-v0.5-unified-candidate',
        'project_id': 'SLC0032_SYNTHETIC', 'revision': 1,
        'nodes': [{'id': n, 'kind': 'ENGINEERING_UNIT', 'name': n} for n in names],
        'edges': [{'id': f'DEP:{i}', 'kind': 'DEPENDS_ON', 'src': src, 'dst': dst}
                  for i, (src, dst) in enumerate(links)],
    }


def governor(*, cycle=False):
    g = GovernorG1(fixture(cycle=cycle))
    # Limit these tests to tuple/lease runtime semantics. Real work-package
    # and implementation-eligibility gates run separately in existing suites.
    g._package = lambda _: {
        'package_digest': 'SYNTHETIC_TEST_ONLY',
        'governance': {'blockers': [], 'state': 'SPECIFICATION_ELIGIBLE'}}
    return g


def register(g, unit='EU:A', activity='MICROARCHITECTURE', rev='r1', *,
             provisional=True, supersedes=None):
    return g.register_unit_activity(
        unit, activity, rev, scope_node_ids=[unit],
        simulation_policy=StagePolicy(activity, ('ENTRY',), ('EXIT',), provisional),
        simulation_only_ack=True, supersedes=supersedes)


def key(unit='EU:A', activity='MICROARCHITECTURE', rev='r1'):
    return UnitActivityKey(unit, activity, rev)


def start(g, k):
    ident = g.unit_activity_index[k]
    g.qualify_entry(ident, {'ENTRY': 'SYNTHETIC_ENTRY'}, simulation_policy_ack=True)
    g.start(ident)
    return ident


def publish(g, k, letter='a'):
    ident = g.unit_activity_index[k]
    g.provisional(ident)
    digest = 'sha256:' + letter * 64
    g.publish_unit_output(k, digest)
    return ident


class SLC0032Tests(unittest.TestCase):
    def test_tuple_identity_preserves_project_revision_and_non_dispatch(self):
        g = governor()
        s = register(g)
        self.assertEqual(s['unit_activity'], {'unit_id': 'EU:A', 'activity': 'MICROARCHITECTURE', 'revision': 'r1'})
        self.assertEqual(s['sds_revision'], 1)
        self.assertFalse(s['dispatch_authorized'])
        self.assertFalse(s['production_acceptance'])

    def test_overlapping_stages_are_independent(self):
        g = governor()
        a = register(g, 'EU:A', 'MICROARCHITECTURE')
        b = register(g, 'EU:A', 'RTL')
        c = register(g, 'EU:B', 'MICROARCHITECTURE')
        start(g, key('EU:A', 'RTL'))
        self.assertEqual(g.snapshot(b['activity_id'])['state'], 'IN_PROGRESS')
        self.assertEqual(g.snapshot(a['activity_id'])['state'], 'BLOCKED')
        self.assertEqual(g.snapshot(c['activity_id'])['state'], 'BLOCKED')

    def test_duplicate_tuple_fails(self):
        g = governor()
        register(g)
        with self.assertRaises(GovernorError):
            register(g)

    def test_non_eu_rejected(self):
        g = governor()
        with self.assertRaises(GovernorError):
            register(g, 'BAD')

    def test_explicit_non_dispatching_simulation_ack_required(self):
        g = governor()
        with self.assertRaises(GovernorError):
            g.register_unit_activity('EU:A', 'RTL', 'r1', scope_node_ids=['EU:A'],
                                     simulation_policy=StagePolicy('RTL', ('ENTRY',), ('EXIT',)))

    def test_tuple_scope_must_include_eu(self):
        g = governor()
        with self.assertRaises(GovernorError):
            g.register_unit_activity('EU:A', 'RTL', 'r1', scope_node_ids=['EU:B'],
                                     simulation_policy=StagePolicy('RTL', ('ENTRY',), ('EXIT',)),
                                     simulation_only_ack=True)

    def test_lease_requires_canonical_cross_eu_dependency(self):
        g = governor()
        register(g, 'EU:C'); register(g, 'EU:D')
        kc, kd = key('EU:C'), key('EU:D')
        start(g, kc); publish(g, kc)
        start(g, kd)
        with self.assertRaisesRegex(GovernorError, 'DEPENDS_ON'):
            g.declare_provisional_lease(kd, kc, 'ASM-1')

    def test_lease_records_exact_digest_and_assumption(self):
        g = governor()
        register(g, 'EU:B'); register(g, 'EU:C')
        kb, kc = key('EU:B'), key('EU:C')
        start(g, kc); publish(g, kc)
        start(g, kb)
        s = g.declare_provisional_lease(kb, kc, 'ASM-CLOCK')
        self.assertEqual(s['provisional_leases'][0]['artifact_digest'], 'sha256:' + 'a' * 64)
        self.assertEqual(s['provisional_leases'][0]['assumption_id'], 'ASM-CLOCK')

    def test_duplicate_assumption_rejected(self):
        g = governor()
        register(g, 'EU:B'); register(g, 'EU:C')
        kb, kc = key('EU:B'), key('EU:C')
        start(g, kc); publish(g, kc); start(g, kb)
        g.declare_provisional_lease(kb, kc, 'ASM-X')
        with self.assertRaises(GovernorError):
            g.declare_provisional_lease(kb, kc, 'ASM-X')

    def test_artifact_digest_is_write_once_and_full_length(self):
        g = governor()
        register(g, 'EU:C')
        k = key('EU:C')
        start(g, k); publish(g, k)
        with self.assertRaises(GovernorError):
            g.publish_unit_output(k, 'sha256:1234')
        with self.assertRaisesRegex(GovernorError, 'changed'):
            g.publish_unit_output(k, 'sha256:' + 'b' * 64)

    def test_revision_advance_invalidates_provisional_chain_only(self):
        g = governor()
        for n in ('EU:A', 'EU:B', 'EU:C', 'EU:D'):
            register(g, n)
        ka, kb, kc, kd = (key(n) for n in ('EU:A', 'EU:B', 'EU:C', 'EU:D'))
        start(g, kc); publish(g, kc)
        start(g, kb); g.declare_provisional_lease(kb, kc, 'ASM-BC'); publish(g, kb, 'b')
        start(g, ka); g.declare_provisional_lease(ka, kb, 'ASM-AB')
        start(g, kd)
        register(g, 'EU:C', rev='r2', supersedes=kc)
        for k in (ka, kb, kc):
            self.assertEqual(g.snapshot(g.unit_activity_index[k])['state'], 'STALE')
        self.assertEqual(g.snapshot(g.unit_activity_index[kd])['state'], 'IN_PROGRESS')

    def test_accepted_revision_remains_pinned_when_successor_starts(self):
        g = governor()
        register(g, 'EU:B'); register(g, 'EU:C')
        kb, kc = key('EU:B'), key('EU:C')
        start(g, kc); publish(g, kc)
        ic = g.unit_activity_index[kc]
        g.submit_review(ic, {'EXIT': 'SYNTHETIC_EXIT'})
        g.accept(ic, independent_review_confirmed=True)
        start(g, kb)
        g.declare_provisional_lease(kb, kc, 'ASM-BC')
        register(g, 'EU:C', rev='r2', supersedes=kc)
        self.assertEqual(g.snapshot(ic)['state'], 'ACCEPTED')
        self.assertEqual(g.snapshot(g.unit_activity_index[kb])['state'], 'IN_PROGRESS')

    def test_unknown_predecessor_rejected(self):
        g = governor()
        register(g)
        with self.assertRaises(GovernorError):
            register(g, rev='r2')

    def test_explicit_invalidation_selective_to_tuple_and_leases(self):
        g = governor()
        register(g, 'EU:B'); register(g, 'EU:C')
        register(g, 'EU:C', activity='RTL')
        kb, kc, kcr = key('EU:B'), key('EU:C'), key('EU:C', 'RTL')
        start(g, kc); publish(g, kc)
        start(g, kb); g.declare_provisional_lease(kb, kc, 'ASM-BC')
        start(g, kcr)
        result = g.invalidate_unit_activity(kc, reason='TEST_UPSTREAM_REWORK')
        self.assertEqual(set(result['stale_activity_ids']), {g.unit_activity_index[kb], g.unit_activity_index[kc]})
        self.assertEqual(g.snapshot(g.unit_activity_index[kcr])['state'], 'IN_PROGRESS')

    def test_downstream_acceptance_waits_for_upstream_acceptance(self):
        g = governor()
        register(g, 'EU:B'); register(g, 'EU:C')
        kb, kc = key('EU:B'), key('EU:C')
        start(g, kc); publish(g, kc)
        start(g, kb); g.declare_provisional_lease(kb, kc, 'ASM-BC')
        ib, ic = g.unit_activity_index[kb], g.unit_activity_index[kc]
        g.submit_review(ib, {'EXIT': 'SYNTHETIC_EXIT'})
        with self.assertRaisesRegex(GovernorError, 'remains provisional'):
            g.accept(ib, independent_review_confirmed=True)
        g.submit_review(ic, {'EXIT': 'SYNTHETIC_EXIT'})
        g.accept(ic, independent_review_confirmed=True)
        self.assertEqual(g.accept(ib, independent_review_confirmed=True)['state'], 'ACCEPTED')

    def test_lease_cycle_blocked(self):
        g = governor(cycle=True)
        register(g, 'EU:A'); register(g, 'EU:B')
        ka, kb = key('EU:A'), key('EU:B')
        # Deliberately seed a malformed pre-existing reverse edge to exercise
        # cycle detection; the public API already blocks this dependency loop.
        act_b = g.activities[g.unit_activity_index[kb]]
        act_b.state = 'PROVISIONAL'
        act_b.artifact_digest = 'sha256:' + 'b' * 64
        act_b.provisional_leases.append(ProvisionalLease(ka, 'sha256:' + 'a' * 64, 'ASM-BA'))
        start(g, ka)
        with self.assertRaisesRegex(GovernorError, 'cycle'):
            g.declare_provisional_lease(ka, kb, 'ASM-AB')

    def test_unleased_canonical_eu_dependency_blocks_provisional(self):
        g = governor()
        register(g, 'EU:B')
        kb = key('EU:B')
        start(g, kb)
        with self.assertRaisesRegex(GovernorError, 'upstream EU dependencies'):
            g.provisional(g.unit_activity_index[kb])

    def test_unleased_canonical_eu_dependency_blocks_acceptance(self):
        g = governor()
        register(g, 'EU:B')
        kb = key('EU:B')
        start(g, kb)
        with self.assertRaisesRegex(GovernorError, 'upstream EU dependencies'):
            g.submit_review(g.unit_activity_index[kb], {'EXIT': 'SYNTHETIC_EXIT'})

    def test_lease_cannot_be_added_after_consumer_output_pinned(self):
        g = governor()
        register(g, 'EU:B'); register(g, 'EU:C')
        kb, kc = key('EU:B'), key('EU:C')
        start(g, kc); publish(g, kc)
        start(g, kb); g.declare_provisional_lease(kb, kc, 'ASM-BC')
        publish(g, kb, 'b')
        with self.assertRaisesRegex(GovernorError, 'after consumer output'):
            g.declare_provisional_lease(kb, kc, 'ASM-NEW')

    def test_one_successor_per_revision_to_avoid_silent_branches(self):
        g = governor()
        register(g)
        ka = key()
        register(g, rev='r2', supersedes=ka)
        with self.assertRaisesRegex(GovernorError, 'already superseded'):
            register(g, rev='r3', supersedes=ka)

    def test_scope_change_propagates_to_leased_dependents(self):
        g = governor()
        register(g, 'EU:B'); register(g, 'EU:C'); register(g, 'EU:D')
        kb, kc, kd = key('EU:B'), key('EU:C'), key('EU:D')
        start(g, kc); publish(g, kc)
        start(g, kb); g.declare_provisional_lease(kb, kc, 'ASM-BC')
        start(g, kd)
        new_sds = copy.deepcopy(g._sds)
        new_sds['revision'] = 2
        report = {'affected_scope_names': [g.unit_activity_index[kc]], 'scope_results': []}
        with patch('governor_g1.evaluate_change_impact', return_value=report):
            result = g.propose_change(new_sds, dependency_mapping_complete=True)
        self.assertEqual(result['lease_propagated_activity_ids'], [g.unit_activity_index[kb]])
        self.assertEqual(g.snapshot(g.unit_activity_index[kd])['state'], 'IN_PROGRESS')
        self.assertFalse(result['sds_mutated'])

    def test_old_accepted_revision_must_be_explicitly_invalidated(self):
        g = governor()
        register(g, 'EU:C')
        kc = key('EU:C')
        start(g, kc); publish(g, kc)
        ic = g.unit_activity_index[kc]
        g.submit_review(ic, {'EXIT': 'SYNTHETIC_EXIT'})
        g.accept(ic, independent_review_confirmed=True)
        g.invalidate_unit_activity(kc, reason='SOURCE_REVOKED')
        self.assertEqual(g.snapshot(ic)['state'], 'STALE')
        self.assertIn('SOURCE_REVOKED', g.snapshot(ic)['stale_reasons'])

    def test_invalidation_is_idempotent(self):
        g = governor()
        register(g)
        k = key()
        before = g.invalidate_unit_activity(k, reason='FIRST')
        events = len(g.events)
        after = g.invalidate_unit_activity(k, reason='FIRST')
        self.assertEqual(before, after)
        self.assertEqual(events, len(g.events))


if __name__ == '__main__':
    unittest.main()

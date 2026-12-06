"""SLC-003.1 post-audit regressions: contract surface, exclusive ownership, authority.

Passing a contract-surface preflight is NOT proof of semantic sufficiency, an
accepted architecture, or permission to dispatch. Runtime governed entry still
requires independently bound evidence and review.
"""
from __future__ import annotations

import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

SRC = Path(__file__).resolve().parents[1] / 'src'
sys.path.insert(0, str(SRC))

from test_slc003_canonical_units import fixture, node
from engineering_units import check_eu_elaboration_surface
from contract_completeness import evaluate_implementation_completeness
import unified_sds as u


def unit(sds: dict, name: str) -> dict:
    return next(n for n in sds['nodes'] if n['id'] == name)


def contract_ready(sds: dict) -> dict:
    """Synthetic contract inputs only; no design verification is implied."""
    unit(sds, 'REQ-001')['data'] = {
        'statement': 'One accepted request must produce exactly one completed transaction',
        'acceptance_criteria': 'Check one-to-one completion across all supported stalls',
    }
    unit(sds, 'IF-001')['data'] = {
        'protocol': 'synthetic valid/ready', 'behavior': 'Stable payload under stall',
    }
    unit(sds, 'CON-001')['data'] = {'max_latency_cycles': 8}
    sds['nodes'].append(node('PORT-DP', 'PORT', {'protocol': 'synthetic stream'}))
    unit(sds, 'EU-CSR')['data']['scope']['owns_refs'] = ['IF-001']
    unit(sds, 'EU-DP')['data']['scope']['owns_refs'] = ['PORT-DP']
    return sds


class PostAuditHardening(unittest.TestCase):
    def setUp(self):
        self.sds = fixture()

    def issue_codes(self, scope):
        return [x['code'] for x in check_eu_elaboration_surface(self.sds, scope)]

    def validate_codes(self, severity):
        return [x['code'] for x in u.validate(self.sds) if x['severity'] == severity]

    def test_empty_eu_is_draft_valid_but_elaboration_blocked(self):
        d = unit(self.sds, 'EU-CSR')['data']
        d['requirement_refs'] = []
        d['interface_refs'] = []
        d['constraint_refs'] = []
        self.assertEqual(self.validate_codes('ERROR'), [])
        c = self.issue_codes(['EU-CSR'])
        self.assertIn('EU_REQUIREMENTS_MISSING', c)
        self.assertIn('EU_OWNERSHIP_UNTYPED', c)
        self.assertIn('EU_INTERFACES_MISSING', c)

    def test_nonempty_references_with_empty_facts_are_not_ready(self):
        self.sds = contract_ready(self.sds)
        unit(self.sds, 'REQ-001')['data'] = {}
        self.assertIn('EU_REQUIREMENT_UNVERIFIABLE', self.issue_codes(['EU-CSR']))

    def test_missing_verification_is_not_a_substantive_requirement(self):
        self.sds = contract_ready(self.sds)
        unit(self.sds, 'REQ-001')['data'] = {'statement': 'Transfers must complete'}
        self.assertIn('EU_REQUIREMENT_UNVERIFIABLE', self.issue_codes(['EU-CSR']))

    def test_unresolved_requirements_are_not_eligible(self):
        self.sds = contract_ready(self.sds)
        unit(self.sds, 'REQ-001')['status'] = 'UNRESOLVED'
        self.assertIn('EU_REQUIREMENT_UNRESOLVED', self.issue_codes(['EU-CSR']))

    def test_interface_contract_must_be_declared(self):
        self.sds = contract_ready(self.sds)
        unit(self.sds, 'IF-001')['data'] = {}
        self.assertIn('EU_INTERFACE_UNSPECIFIED', self.issue_codes(['EU-CSR']))

    def test_clock_concern_requires_applicable_constraint(self):
        self.sds = contract_ready(self.sds)
        unit(self.sds, 'EU-CSR')['data']['constraint_refs'] = []
        self.assertIn('EU_CONSTRAINTS_MISSING', self.issue_codes(['EU-CSR']))

    def test_non_clocked_constraint_only_eu_can_omit_interfaces(self):
        self.sds = contract_ready(self.sds)
        eu = unit(self.sds, 'EU-CSR')
        eu['data']['concerns'] = ['power']
        eu['data']['interface_refs'] = []
        self.assertEqual(self.issue_codes(['EU-CSR']), [])

    def test_well_defined_contract_surface_is_not_an_authority_grant(self):
        self.sds = contract_ready(self.sds)
        self.assertEqual(self.issue_codes(['EU-CSR']), [])
        self.assertFalse(any(self.sds['authorizations'].values()))

    def test_product_and_cu_scope_cannot_hide_empty_child_eus(self):
        for scope in (['PRODUCT-1'], ['CU-TOP'], ['CU-FAB']):
            with self.subTest(scope=scope):
                self.assertIn('EU_OWNERSHIP_UNTYPED', self.issue_codes(scope))

    def test_typed_ownership_overlap_is_not_a_valid_qualified_composition(self):
        self.sds = contract_ready(self.sds)
        unit(self.sds, 'EU-DP')['data']['scope']['owns_refs'] = ['IF-001']
        self.assertIn('EU_EXCLUSIVE_OWNERSHIP_CONFLICT', self.validate_codes('BLOCKER'))
        self.assertIn('EU_EXCLUSIVE_OWNERSHIP_CONFLICT', self.issue_codes(['EU-CSR']))
        self.assertIn('EU_EXCLUSIVE_OWNERSHIP_CONFLICT', self.issue_codes(['CU-TOP']))

    def test_disjoint_owned_objects_have_no_overlap(self):
        self.sds = contract_ready(self.sds)
        self.assertNotIn('EU_EXCLUSIVE_OWNERSHIP_CONFLICT', self.validate_codes('BLOCKER'))
        self.assertEqual(self.issue_codes(['CU-TOP']), [])

    def test_scope_owns_excludes_contradiction(self):
        self.sds = contract_ready(self.sds)
        unit(self.sds, 'EU-CSR')['data']['scope']['excludes_refs'] = ['IF-001']
        self.assertIn('EU_CU_SCOPE_CONTRADICTION', self.validate_codes('ERROR'))

    def test_dangling_typed_ownership_rejected(self):
        self.sds = contract_ready(self.sds)
        unit(self.sds, 'EU-CSR')['data']['scope']['owns_refs'] = ['NO-SUCH-OBJECT']
        self.assertIn('EU_CU_DANGLING_OWNERSHIP_REF', self.validate_codes('ERROR'))

    def test_nonownable_requirement_rejected(self):
        self.sds = contract_ready(self.sds)
        unit(self.sds, 'EU-CSR')['data']['scope']['owns_refs'] = ['REQ-001']
        self.assertIn('EU_CU_INVALID_OWNERSHIP_KIND', self.validate_codes('ERROR'))

    def test_legacy_decision_field_remains_schema_valid_but_not_approved(self):
        self.assertEqual(self.validate_codes('ERROR'), [])
        self.assertFalse(any(self.sds['authorizations'].values()))

    def test_modern_decision_refs_valid_and_non_authoritative(self):
        for eu_name in ('EU-CSR', 'EU-DP'):
            data = unit(self.sds, eu_name)['data']
            data['decision_refs'] = data.pop('approved_decision_refs')
        self.assertEqual(self.validate_codes('ERROR'), [])
        self.assertFalse(any(self.sds['authorizations'].values()))

    def test_both_decision_field_names_rejected_to_avoid_ambiguous_migration(self):
        unit(self.sds, 'EU-CSR')['data']['decision_refs'] = ['DEC-001']
        self.assertIn('SCHEMA', self.validate_codes('ERROR'))

    def test_existing_implementation_completeness_blocks_eu_scope(self):
        # Real contract profiles and exact-integration evaluators run in the
        # full SILICANA repository. This test does not stub them.
        report = evaluate_implementation_completeness(self.sds, ['EU-CSR'])
        self.assertFalse(report.ok_for_implementation())
        self.assertIn('eu_contract_surface', {f.area for f in report.blockers})

    def test_implementation_completeness_checks_nested_cu_and_product_scope(self):
        for scope in (['PRODUCT-1'], ['CU-TOP']):
            with self.subTest(scope=scope):
                report = evaluate_implementation_completeness(self.sds, scope)
                self.assertFalse(report.ok_for_implementation())
                self.assertIn('eu_contract_surface', {f.area for f in report.blockers})

    def test_minimal_contract_surface_is_not_semantic_qualification(self):
        self.sds = contract_ready(self.sds)
        report = evaluate_implementation_completeness(self.sds, ['EU-CSR'])
        self.assertFalse(any(self.sds['authorizations'].values()))
        self.assertNotIn('eu_contract_surface', {f.area for f in report.blockers})

    def test_microarchitecture_stage_projection_rejects_under_specified_eu(self):
        # The legitimate stage contract may be well-formed/pinned, but that
        # cannot bypass a missing canonical EU engineering contract.
        from stage_contracts import project_stage_contract, StageContractError
        from engineering import engineering_digest
        s = copy.deepcopy(self.sds)
        s['stage_contracts'] = [{
            'id': 'EU-MICROARCH', 'source_revision': s['revision'],
            'activity': 'MICROARCHITECTURE', 'scope_node_ids': ['EU-CSR'],
            'entry_obligations': [{'id': 'ENTRY-REQ', 'evidence_kind': 'contract_review', 'acceptance_rule': 'PASS'}],
            'exit_obligations': [{'id': 'EXIT-REQ', 'evidence_kind': 'microarch_review', 'acceptance_rule': 'PASS'}],
            'reviewer_role': 'ENGINEERING_REVIEWER', 'allow_provisional': False,
            'permitted_freedoms': [],
        }]
        digest = engineering_digest(s)
        s['engineering_digest'] = digest
        with self.assertRaisesRegex(StageContractError, 'EU microarchitecture contract surface blocked'):
            project_stage_contract(s, contract_id='EU-MICROARCH', scope_node_ids=['EU-CSR'],
                                   activity='MICROARCHITECTURE', expected_revision=s['revision'],
                                   expected_engineering_digest=digest)


if __name__ == '__main__':
    unittest.main()

"""SLC-003.1 adversarial tests: canonical EU/CU intent, not runtime proof."""
from __future__ import annotations

import copy
from pathlib import Path
import sys
import unittest


SRC = Path(__file__).resolve().parents[1] / 'src'
sys.path.insert(0, str(SRC))
import unified_sds as u


def node(ident: str, kind: str, data: dict | None = None) -> dict:
    return {
        'id': ident, 'kind': kind, 'name': ident, 'status': 'CANDIDATE',
        'origin': 'ENGINEERING_PROPOSAL', 'source_refs': [], 'source_line': None,
        'data': {} if data is None else copy.deepcopy(data),
    }


def unit_data(owns: str) -> dict:
    return {
        'scope': {'owns': [owns], 'excludes': ['Other units\' implementation details']},
        'concerns': ['control', 'data', 'clock_reset'],
        'requirement_refs': ['REQ-001'],
        'interface_refs': ['IF-001'],
        'constraint_refs': ['CON-001'],
        'approved_decision_refs': ['DEC-001'],
    }


def edge(ident: str, kind: str, src: str, dst: str) -> dict:
    return {
        'id': ident, 'kind': kind, 'src': src, 'dst': dst,
        'source_refs': [], 'source_line': None, 'data': {},
    }


def fixture() -> dict:
    legacy = {
        'project_id': 'slc003-research-test', 'schema_version': 'legacy-test',
        'record_set_revision': 0, 'records': [],
    }
    sds = u.make_intake_sds(legacy, '0' * 64)
    sds['schema_version'] = 'silicana-sds-v0.5'
    sds['nodes'] = [
        node('PRODUCT-1', 'PRODUCT'),
        node('REQ-001', 'REQUIREMENT'),
        node('IF-001', 'INTERFACE'),
        node('CON-001', 'CONSTRAINT'),
        node('DEC-001', 'DECISION'),
        node('CU-TOP', 'COMPOSITION_UNIT', unit_data('Top-level integration')),
        node('EU-CSR', 'ENGINEERING_UNIT', unit_data('CSR control design')),
        node('CU-FAB', 'COMPOSITION_UNIT', unit_data('Fabric composition')),
        node('EU-DP', 'ENGINEERING_UNIT', unit_data('Stream datapath design')),
    ]
    sds['edges'] = [
        edge('H-1', 'CONTAINS', 'PRODUCT-1', 'CU-TOP'),
        edge('H-2', 'CONTAINS', 'CU-TOP', 'EU-CSR'),
        edge('H-3', 'CONTAINS', 'CU-TOP', 'CU-FAB'),
        edge('H-4', 'CONTAINS', 'CU-FAB', 'EU-DP'),
        edge('D-1', 'DEPENDS_ON', 'EU-DP', 'EU-CSR'),
    ]
    return sds


def codes(sds: dict, severity: str = 'ERROR') -> list[str]:
    return [issue['code'] for issue in u.validate(sds) if issue['severity'] == severity]


class CanonicalUnitValidation(unittest.TestCase):
    def setUp(self) -> None:
        self.sds = fixture()

    def node(self, ident: str) -> dict:
        return next(n for n in self.sds['nodes'] if n['id'] == ident)

    def test_valid_nested_cu_with_two_separate_eus(self):
        self.assertEqual(codes(self.sds), [])

    def test_compatibility_no_eu_or_cu(self):
        self.sds['nodes'] = [n for n in self.sds['nodes'] if n['kind'] not in ('ENGINEERING_UNIT', 'COMPOSITION_UNIT')]
        self.sds['edges'] = []
        self.sds['schema_version'] = 'silicana-sds-v0.4-unified-candidate'
        self.assertEqual(codes(self.sds), [])

    def test_canonical_units_require_v05(self):
        self.sds['schema_version'] = 'silicana-sds-v0.4-unified-candidate'
        self.assertIn('EU_CU_REQUIRES_V05', codes(self.sds))

    def test_missing_requirement_reference_is_rejected(self):
        self.node('EU-CSR')['data']['requirement_refs'] = ['REQ-NOT-FOUND']
        self.assertIn('EU_CU_DANGLING_REFERENCE', codes(self.sds))

    def test_wrong_kind_reference_is_rejected(self):
        self.node('EU-CSR')['data']['interface_refs'] = ['CON-001']
        self.assertIn('EU_CU_REFERENCE_KIND', codes(self.sds))

    def test_duplicate_requirement_refs_rejected_by_schema(self):
        self.node('EU-CSR')['data']['requirement_refs'] = ['REQ-001', 'REQ-001']
        self.assertIn('SCHEMA', codes(self.sds))

    def test_missing_bounded_ownership_rejected_by_schema(self):
        self.node('EU-CSR')['data']['scope']['owns'] = []
        self.assertIn('SCHEMA', codes(self.sds))

    def test_missing_scope_exclusions_rejected_by_schema(self):
        del self.node('EU-CSR')['data']['scope']['excludes']
        self.assertIn('SCHEMA', codes(self.sds))

    def test_runtime_state_is_not_canonical(self):
        self.node('EU-CSR')['data']['execution_budget'] = {'iterations_used': 1}
        self.assertIn('SCHEMA', codes(self.sds))

    def test_mutable_activity_status_is_not_canonical(self):
        self.node('EU-CSR')['status'] = 'IN_PROGRESS'
        self.assertIn('SCHEMA', codes(self.sds))

    def test_no_parallel_membership_list(self):
        self.node('CU-TOP')['data']['member_eu_refs'] = ['EU-CSR']
        self.assertIn('SCHEMA', codes(self.sds))

    def test_eu_must_belong_to_one_cu(self):
        self.sds['edges'] = [e for e in self.sds['edges'] if e['id'] != 'H-2']
        self.assertIn('EU_PARENT_CU_REQUIRED', codes(self.sds))

    def test_product_cannot_directly_own_eu(self):
        next(e for e in self.sds['edges'] if e['id'] == 'H-2')['src'] = 'PRODUCT-1'
        cs = codes(self.sds)
        self.assertIn('EU_CU_CONTAINMENT_KIND', cs)
        self.assertIn('EU_PARENT_CU_REQUIRED', cs)

    def test_cu_cannot_contain_non_unit(self):
        self.sds['edges'].append(edge('H-BAD', 'CONTAINS', 'CU-TOP', 'REQ-001'))
        self.assertIn('EU_CU_CONTAINMENT_KIND', codes(self.sds))

    def test_duplicate_membership_rejected(self):
        self.sds['edges'].append(edge('H-DUP', 'CONTAINS', 'CU-TOP', 'EU-CSR'))
        self.assertIn('EU_CU_DUPLICATE_MEMBERSHIP', codes(self.sds))

    def test_multi_parent_cu_rejected(self):
        self.sds['edges'].append(edge('H-MULTI', 'CONTAINS', 'PRODUCT-1', 'CU-FAB'))
        self.assertIn('CU_MULTIPLE_PARENTS', codes(self.sds))

    def test_containment_cycle_reuses_existing_guard(self):
        self.sds['edges'].append(edge('H-CYCLE', 'CONTAINS', 'CU-FAB', 'CU-TOP'))
        self.assertIn('CONTAINMENT_CYCLE', codes(self.sds))

    def test_empty_cu_blocks_qualification_not_intent(self):
        self.sds['edges'] = [e for e in self.sds['edges'] if e['id'] != 'H-4']
        self.assertIn('CU_EMPTY', codes(self.sds, 'BLOCKER'))

    def test_self_dependency_rejected(self):
        self.sds['edges'].append(edge('D-SELF', 'DEPENDS_ON', 'EU-CSR', 'EU-CSR'))
        self.assertIn('EU_CU_SELF_DEPENDENCY', codes(self.sds))

    def test_unit_dependency_cycle_blocks_integration(self):
        self.sds['edges'].append(edge('D-CYCLE', 'DEPENDS_ON', 'EU-CSR', 'EU-DP'))
        self.assertIn('EU_CU_DEPENDENCY_CYCLE', codes(self.sds, 'BLOCKER'))

    def test_no_approval_or_dispatch_created(self):
        self.assertFalse(any(self.sds['authorizations'].values()))
        self.assertNotIn('architecture_baseline', self.sds)
        self.assertEqual(codes(self.sds), [])


if __name__ == '__main__':
    unittest.main()

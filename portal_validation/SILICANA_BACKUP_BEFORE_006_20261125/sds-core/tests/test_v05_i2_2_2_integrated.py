#!/usr/bin/env python3
"""Regression proofs for the two independent I2.2.1 residual defects.

No standalone validator: exercises the canonical contract_completeness module.
"""
import unittest
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'tests'))
from test_v05_i2_2_contracts import _base, _add_full_contracts, _ready, AUTH
from migrate import migrate_v04_to_v05
from authority import grant_scope_authority, attach_validated_evidence
from contract_completeness import evaluate_implementation_completeness

SCOPE = ['PRODUCT:ROOT', 'BLOCK:A', 'IP:1']


class TestIntegratedWaiverAndInterfaceGuards(unittest.TestCase):
    def test_fabricated_waived_status_does_not_qualify_ip(self):
        doc = migrate_v04_to_v05(_base())
        doc['nodes'][2]['data'].update(binding_status='WAIVED', vendor=None, version=None)
        report = evaluate_implementation_completeness(doc, SCOPE)
        self.assertIn('IP:1', next(f for f in report.blockers if f.area == 'ip_binding').node_ids)

    def test_fabricated_waiver_cannot_get_implementation_grant(self):
        from authority import AuthorityError
        doc = _base()
        doc['nodes'][2]['data'].update(binding_status='WAIVED', vendor=None, version=None)
        doc = _ready(doc, SCOPE)
        doc = grant_scope_authority(doc, gate='PRODUCT_INTENT', scope_node_ids=SCOPE, **AUTH)
        with self.assertRaises(AuthorityError) as caught:
            grant_scope_authority(doc, gate='IMPLEMENTATION', scope_node_ids=SCOPE, **AUTH)
        self.assertIn('ip_binding', str(caught.exception))

    def test_arbitrary_connects_to_root_does_not_qualify_block(self):
        doc = migrate_v04_to_v05(_base())
        doc['edges'].append({'id':'E:FORGED', 'kind':'CONNECTS_TO',
                             'src':'BLOCK:A', 'dst':'PRODUCT:ROOT',
                             'source_refs':[], 'source_line':None, 'data':{}})
        report = evaluate_implementation_completeness(doc, SCOPE)
        ports = next(f for f in report.blockers if f.area == 'ports_interfaces')
        self.assertIn('BLOCK:A', ports.node_ids)

    def test_unrelated_port_owned_by_other_object_does_not_qualify(self):
        doc = migrate_v04_to_v05(_base())
        doc['nodes'].append({'id':'PORT:FOREIGN','kind':'PORT','name':'foreign',
                             'status':'CANDIDATE','origin':'ENGINEERING_PROPOSAL',
                             'source_refs':[], 'source_line':None,
                             'data':{'parent':'IP:1'}})
        doc['edges'].append({'id':'E:FALSE', 'kind':'CONNECTS_TO',
                             'src':'BLOCK:A', 'dst':'PORT:FOREIGN',
                             'source_refs':[], 'source_line':None, 'data':{}})
        report = evaluate_implementation_completeness(doc, SCOPE)
        ports = next(f for f in report.blockers if f.area == 'ports_interfaces')
        self.assertIn('BLOCK:A', ports.node_ids)

    def test_valid_typed_ports_still_qualify(self):
        doc = migrate_v04_to_v05(_add_full_contracts(_base()))
        report = evaluate_implementation_completeness(doc, SCOPE)
        self.assertNotIn('ports_interfaces', [f.area for f in report.blockers])

    def test_authorized_ip_exclusion_does_not_require_magic_waived_string(self):
        doc = _base()
        doc = _ready(doc, SCOPE)
        doc = grant_scope_authority(doc, gate='PRODUCT_INTENT', scope_node_ids=SCOPE, **AUTH)
        doc['nodes'].append({
            'id':'EXCL:IP', 'kind':'CONTRACT_EXCLUSION', 'name':'IP unknown',
            'status':'CANDIDATE', 'origin':'ENGINEERING_PROPOSAL',
            'source_refs':[], 'source_line':None,
            'data':{'area':'ip_binding', 'scope_node_ids':SCOPE,
                    'justification':'Research-only implementation stage has an explicitly waived IP-binding requirement.'}
        })
        # The granted authorization is tied to its original engineering revision.
        # Re-grant after adding the new exclusion, to approve this changed scope.
        from engineering import engineering_digest
        doc['engineering_digest'] = engineering_digest(doc)
        doc = attach_validated_evidence(doc, evidence_id='EV:R', kind='review', supports=SCOPE,
                                        provenance='VALIDATED_REVIEW_RECORD')
        doc = grant_scope_authority(doc, gate='PRODUCT_INTENT', scope_node_ids=SCOPE, **AUTH)
        report = evaluate_implementation_completeness(doc, SCOPE)
        self.assertIn('ip_binding', [f.area for f in report.exclusions])


if __name__ == '__main__':
    unittest.main()

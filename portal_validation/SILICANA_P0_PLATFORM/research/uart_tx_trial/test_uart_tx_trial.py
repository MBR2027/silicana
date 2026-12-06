"""Offline adversarial checks; no NVIDIA token and no external calls required."""
import copy
import os
import unittest
from unittest.mock import patch

import run_uart_tx as trial


def candidate_proposal():
    blocks = [
        {'id': 'fifo', 'purpose': 'Buffer and preserve order of 32 bytes'},
        {'id': 'tx', 'purpose': 'Shift UART bits at baud ticks and generate completion'},
    ]
    return {
        'format': 'silicana-microarch-proposal-research-v0.1',
        'authority': 'PROPOSAL_ONLY',
        'scope_node_id': trial.SCOPE,
        'design_blocks': blocks,
        'fsm': {
            'states': [
                {'id': 'IDLE', 'description': 'Wait for enable and data'},
                {'id': 'DATA', 'description': 'Shift data LSB first'},
                {'id': 'STOP', 'description': 'Transmit stop and finish'},
            ],
            'transitions': [
                {'from': 'IDLE', 'to': 'DATA', 'guard': 'start accepted', 'action': 'load'},
                {'from': 'DATA', 'to': 'STOP', 'guard': 'done', 'action': 'finish data'},
                {'from': 'STOP', 'to': 'IDLE', 'guard': 'tick', 'action': 'complete'},
            ],
        },
        'requirement_trace': [
            {'requirement_id': rid, 'implementation_blocks': ['tx'],
             'verification_obligation': 'Directed test ' + rid}
            for rid in trial.REQUIREMENTS
        ],
        'frame_vectors': [{'byte': b, 'parity': mode,
                           'bits': trial.golden_frame(b, mode)}
                          for b, mode in trial.TEST_VECTORS],
        'assumptions': [],
        'open_questions': ['How should a full FIFO write be handled?'],
        'verification_plan': [{'requirement_id': rid, 'check': 'Review ' + rid}
                              for rid in trial.REQUIREMENTS],
    }


class UARTTxResearchTests(unittest.TestCase):
    def setUp(self):
        self.sds = trial.load_sds()

    def test_canonical_sds_research_surface_passes(self):
        check = trial.preflight(self.sds)
        self.assertFalse(check['schema_errors'])
        self.assertTrue(check['research_only_preflight_pass'])
        self.assertTrue(check['negative_control_incomplete_eu_rejected'])
        self.assertFalse(check['production_implementation_authorized'])
        self.assertGreater(len(check['global_sds_blockers']), 0)

    def test_empty_requirements_fails(self):
        broken = copy.deepcopy(self.sds)
        next(n for n in broken['nodes'] if n['id'] == trial.SCOPE)['data']['requirement_refs'] = []
        from engineering_units import check_eu_elaboration_surface
        codes = {x['code'] for x in check_eu_elaboration_surface(broken, [trial.SCOPE])}
        self.assertIn('EU_REQUIREMENTS_MISSING', codes)

    def test_missing_typed_ownership_fails(self):
        broken = copy.deepcopy(self.sds)
        next(n for n in broken['nodes'] if n['id'] == trial.SCOPE)['data']['scope']['owns_refs'] = []
        from engineering_units import check_eu_elaboration_surface
        codes = {x['code'] for x in check_eu_elaboration_surface(broken, [trial.SCOPE])}
        self.assertIn('EU_OWNERSHIP_UNTYPED', codes)

    def test_no_reference_rtl_or_web_urls_go_to_model(self):
        packet = trial.project_model_packet(self.sds)
        prompt = trial.model_prompt(packet)
        self.assertNotIn('https://', prompt)
        self.assertNotIn('uart_tx.sv', prompt)
        self.assertFalse(packet['reference_rtl_included'])
        self.assertNotIn('source_catalog', packet)

    def test_frame_oracle(self):
        self.assertEqual(trial.golden_frame(0xA5, 'none'), '0101001011')
        self.assertEqual(trial.golden_frame(0, 'odd'), '00000000011')
        self.assertEqual(trial.golden_frame(255, 'even'), '01111111101')

    def test_candidate_mechanical_pass_is_not_engineering_pass(self):
        check = trial.assess_proposal(candidate_proposal())
        self.assertTrue(check['mechanical_pass'])
        self.assertFalse(check['engineering_qualified'])
        self.assertFalse(check['reference_rtl_compared'])

    def test_wrong_serial_bit_order_fails(self):
        proposal = candidate_proposal()
        bits = ''.join(str((0x35 >> i) & 1) for i in range(8))
        proposal['frame_vectors'][3]['bits'] = '0' + bits[::-1] + '1' + '1'
        check = trial.assess_proposal(proposal)
        # 0x35 is not bit-palindromic; reversal must be detected.
        self.assertFalse(check['checks']['golden_frame_vectors_match'])
        self.assertFalse(check['mechanical_pass'])

    def test_missing_requirement_trace_fails(self):
        proposal = candidate_proposal()
        proposal['requirement_trace'].pop()
        self.assertFalse(trial.assess_proposal(proposal)['checks']['traceability_complete'])

    def test_nonexistent_block_reference_fails(self):
        proposal = candidate_proposal()
        proposal['requirement_trace'][0]['implementation_blocks'] = ['ghost']
        self.assertFalse(trial.assess_proposal(proposal)['checks']['traceability_complete'])

    def test_external_call_requires_explicit_opt_in(self):
        with patch.dict(os.environ, {'SILICANA_NVIDIA_RESEARCH_ENABLED': '0'}):
            with self.assertRaisesRegex(RuntimeError, 'RESEARCH_OPT_IN_REQUIRED'):
                trial.run_api('public test')


if __name__ == '__main__':
    unittest.main()

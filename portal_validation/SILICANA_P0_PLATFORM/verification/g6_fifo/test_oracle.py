"""Fixed externally expected behavior + randomized conservation tests."""
import random
import unittest
from fifo_oracle import FIFOOracle, DEPTH

class TestFIFOOracle(unittest.TestCase):
    def test_one_cycle_minimum_latency_and_no_bypass(self):
        f = FIFOOracle()
        x = f.step(s_valid=True, s_data=0x1234, s_last=True, m_ready=True)
        self.assertEqual((x['s_ready'], x['m_valid'], x['push'], x['pop'], x['occupancy_after']),
                         (True, False, True, False, 1))
        y = f.step(m_ready=True)
        self.assertEqual((y['m_valid'], y['m_data'], y['m_last'], y['pop']), (True, 0x1234, True, True))
        self.assertEqual(y['occupancy_after'], 0)

    def test_full_conservative_no_lookahead(self):
        f = FIFOOracle()
        for i in range(DEPTH):
            x = f.step(s_valid=True, s_data=i, s_last=True)
            self.assertTrue(x['push'])
        x = f.step(s_valid=True, s_data=999, s_last=True, m_ready=True)
        self.assertEqual((x['occupancy'], x['s_ready'], x['pop'], x['push'], x['occupancy_after']),
                         (32, False, True, False, 31))
        self.assertTrue(f.step(s_valid=True, s_data=1000, s_last=True)['push'])

    def test_simultaneous_preserves_order_and_count(self):
        f = FIFOOracle()
        f.step(s_valid=True, s_data=9, s_last=True)
        x = f.step(s_valid=True, s_data=10, s_last=True, m_ready=True)
        self.assertEqual((x['m_data'], x['push'], x['pop'], x['occupancy_after']),
                         (9, True, True, 1))
        self.assertEqual(f.step(m_ready=True)['m_data'], 10)

    def test_stall_and_disabled_ingress_drains(self):
        f = FIFOOracle()
        f.step(s_valid=True, s_data=20, s_last=True)
        for _ in range(6):
            x = f.step(enable=False, s_valid=True, s_data=21, s_last=True)
            self.assertFalse(x['s_ready'])
            self.assertEqual((x['m_valid'], x['m_data'], x['occupancy_after']), (True, 20, 1))
        y = f.step(enable=False, m_ready=True)
        self.assertEqual((y['pop'], y['occupancy_after']), (True, 0))

    def test_reset_flushes_mid_packet(self):
        f = FIFOOracle()
        f.step(s_valid=True, s_data=1, s_last=False)
        x = f.step(rst_n=False, s_valid=True, s_last=True, m_ready=True)
        self.assertEqual((x['s_ready'], x['m_valid'], x['occupancy_after']), (False, False, 0))
        self.assertFalse(f.step()['m_valid'])

    def test_invalid_keep_rejected_only_when_accepted(self):
        f = FIFOOracle()
        with self.assertRaises(ValueError):
            f.step(s_valid=True, s_data=1, s_keep=0, s_last=True)
        f = FIFOOracle()
        f.step(enable=False, s_valid=True, s_keep=0, s_last=True)
        self.assertEqual(len(f.queue), 0)

    def test_random_sequence_conservation_and_stability(self):
        rng = random.Random(6122026)
        f = FIFOOracle()
        accepted = []
        delivered = []
        stall_head = None
        for i in range(3000):
            reset = i % 401 != 400
            enable = rng.random() < 0.82
            ready = rng.random() < 0.63
            valid = rng.random() < 0.86
            data = i + 100
            before = list(f.queue)
            x = f.step(rst_n=reset, enable=enable, m_ready=ready,
                       s_valid=valid, s_data=data, s_keep=255, s_last=True)
            if not reset:
                accepted.clear(); delivered.clear(); stall_head = None
                self.assertEqual(x['occupancy_after'], 0)
                continue
            if before:
                self.assertEqual(x['m_data'], before[0].data)
            if stall_head is not None:
                self.assertEqual((x['m_valid'], x['m_data'], x['m_keep'], x['m_last']), stall_head)
            stall_head = ((x['m_valid'], x['m_data'], x['m_keep'], x['m_last'])
                          if x['m_valid'] and not ready else None)
            if x['push']:
                accepted.append(data)
            if x['pop']:
                delivered.append(x['m_data'])
            self.assertEqual(accepted[:len(delivered)], delivered)
            self.assertEqual(len(accepted) - len(delivered), len(f.queue))

if __name__ == '__main__':
    unittest.main()

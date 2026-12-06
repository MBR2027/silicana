"""G6.1 independent reference model for the *research* E1 FIFO slice.

A transaction describes inputs just before a rising edge. Outputs are derived
from the state before that edge. No combinational bypass is permitted.
This does not validate or approve the upstream product contract.
"""
from collections import deque
from dataclasses import dataclass
from typing import Optional

DEPTH = 32
LEGAL_LAST_KEEP = {1, 3, 7, 15, 31, 63, 127, 255}

@dataclass(frozen=True)
class Beat:
    data: int
    keep: int
    last: bool

    def validate(self):
        if not 0 <= self.data < (1 << 64):
            raise ValueError('data must be unsigned 64-bit')
        if self.last and self.keep not in LEGAL_LAST_KEEP:
            raise ValueError('last beat keep must be nonempty contiguous low-byte mask')
        if not self.last and self.keep != 255:
            raise ValueError('nonlast beat keep must equal FF')


class FIFOOracle:
    def __init__(self):
        self.queue = deque()
        self.cycle = 0

    def step(self, *, rst_n=True, enable=True, s_valid=False,
             s_data=0, s_keep=255, s_last=False, m_ready=False):
        """Observe pre-edge outputs; commit handshakes at this rising edge.

        Enable is current registered CONTROL state (CSR sequencing is out of
        scope for G6.1); reset asserted at the edge flushes stored beats.
        Returned outputs are comparable to a DUT's pre-rising-edge signals.
        """
        if not isinstance(rst_n, bool) or not isinstance(enable, bool):
            raise ValueError('rst_n and enable must be booleans')
        n = len(self.queue)
        if not 0 <= n <= DEPTH:
            raise AssertionError('internal capacity violation')
        # Reset outputs are forced inactive; state is synchronously cleared.
        s_ready = bool(rst_n and enable and n < DEPTH)
        m_valid = bool(rst_n and n > 0)
        head: Optional[Beat] = self.queue[0] if m_valid else None
        push = bool(s_valid and s_ready)
        pop = bool(m_valid and m_ready)
        result = {
            'cycle': self.cycle, 'occupancy': n,
            's_ready': s_ready, 'm_valid': m_valid,
            'm_data': head.data if head else None,
            'm_keep': head.keep if head else None,
            'm_last': head.last if head else None,
            'push': push, 'pop': pop,
        }
        incoming = Beat(s_data, s_keep, bool(s_last)) if push else None
        if incoming is not None:
            incoming.validate()  # Reject before any state mutation.
        if not rst_n:
            self.queue.clear()
        else:
            if pop:
                self.queue.popleft()
            if incoming is not None:
                self.queue.append(incoming)
        result['occupancy_after'] = len(self.queue)
        assert result['occupancy_after'] == (0 if not rst_n else n + int(push) - int(pop))
        assert 0 <= len(self.queue) <= DEPTH
        self.cycle += 1
        return result

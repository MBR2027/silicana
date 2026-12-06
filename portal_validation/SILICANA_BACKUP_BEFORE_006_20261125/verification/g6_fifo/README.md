# G6.1 — independent FIFO reference and acceptance vectors (research only)

This is an **additive**, permanent verification asset in the existing `SILICANA_P0_PLATFORM`. It reads and pins the uploaded E1-AB `slice_contract.json`, without editing any SDS source, authority, or research candidate. This **does not** constitute RTL implementation or independent semantic qualification of the entire E1 slice.

## Run

```bash
cd ~/silicana/SILICANA_P0_PLATFORM
python -m unittest discover -s verification/g6_fifo -p 'test_*.py' -v
PYTHONPATH=verification/g6_fifo python verification/g6_fifo/generate_vectors.py
```

The oracle is a FIFO behavioral model, independent of any AI RTL design. The deterministic JSONL has **pre-rising-edge** expected outputs, with handshake state changes committed at the rising edge. These vectors are not evidence that a DUT ran. Acceptance requires a later RTL adapter/driver that samples signals at matching phases and compares every row; no DUT PASS is claimed at G6.1.

## Contract scope and explicit assumptions

* Imported **unapproved research** parameters: one synchronous clock/reset, 32 total stored beats, no bypass, FIFO order, conservative full, one ingress/egress transfer per cycle, valid/ready, data[63:0], keep[7:0], last.
* A stored beat includes metadata `data, keep, last`; total capacity **includes any output register**.
* Current `enable` is supplied as an explicit test input modeling the **registered CONTROL.enable** state; CSR writes and timing, saturation counters, packet framing, physical memory latency and complete E1 integration are **not** qualified by this oracle.
* Reference `m_valid` and head data are observable from stored state in the following cycle, not combinationally from input. An RTL implementation may use registers, SRAM, or different internal staging if externally equivalent.
* Synchronous active-low reset is applied at rising edges; reference returns forced-inactive reset outputs and flushes state at the reset edge. External reset timing and CSR sequencing require a later integrated testbench.
* For `s_valid` asserted with illegal keep, the reference raises only if a transfer is accepted. Real RTL should be independently checked using assertions; this oracle is not a production input sanitizer.
* No throughput signoff: capacity and cycle-level protocol are modeled, but RTL ability to sustain the required rate remains to be demonstrated.

## Follow-on gate G6.2 / G6.3

Wire an AI-generated, **independent** SystemVerilog DUT to the existing pin contract using an SV testbench or cocotb. Compare pre-edge outputs to the pinned vectors, exercise reset and traffic, and save compiler/simulation logs and DUT hashes. Include invalid-keep assertions and CSR tests in a separate bounded slice qualification. Do not amend the original contract to make an implementation pass. No AI/cloud calls are made here.

# SILICANA UART TX: first actual SDS → NVIDIA microarchitecture research experiment

Status: **prepared for a single opt-in NVIDIA call; no engineering signoff**.

**Packaging correction:** The first ZIP accidentally flattened paths when
created, and extraction could overwrite the project-root `README.md`. The
corrected archive preserves `research/uart_tx_trial/` paths. It also contains
`recover_root_readme.py` and the original November 14 platform README recovered
from the supplied November 15 platform archive. Recovery is opt-in, checksum
guarded, and will not overwrite a README that differs from the trial README.

This is a **bounded, public-source research study** based on the OpenTitan
`earlgrey_1.0.0` UART transmitter. It is **not** an attempt to generate an entire
UART, SoC, RTL implementation, or production-ready deliverable.

## Source and scope

- [UART theory of operation](https://opentitan.org/earlgrey_1.0.0/book/hw/ip/uart/doc/theory_of_operation.html)
- [UART hardware interfaces](https://opentitan.org/earlgrey_1.0.0/book/hw/ip/uart/doc/interfaces.html)
- Independent reference (NEVER sent to NVIDIA):
  `lowRISC/opentitan`, release `earlgrey_1.0.0`, UART RTL under
  `hw/ip/uart/rtl/`.

The canonical SDS uses the existing SDS v0.5 EU/CU vocabulary, six typed
requirements with verification obligations, five typed interfaces, two
constraints, and exclusive ownership references. The CU is an inert parent;
there are no cross-unit leases. Requirements are curated public-source
assertions, not a full pinned imported copy: the SDS intentionally keeps
`source_snapshot_pinned: false` and all production authorization flags false.

## Run on Mohamed's WSL copy of SILICANA_P0_PLATFORM

From the project root, with the archive **extracted into that root**, first
run the local controls (no external call):

```bash
python -m unittest discover -s research/uart_tx_trial -p 'test_*.py' -q
python research/uart_tx_trial/run_uart_tx.py --preflight
```

Only if these pass, run exactly one opt-in research model call using the
already-configured `NVIDIA_API_KEY` environment variable:

```bash
SILICANA_NVIDIA_RESEARCH_ENABLED=1 python research/uart_tx_trial/run_uart_tx.py --run
```

The runner never prints or saves the API key, never sends reference RTL or
source URLs to the model, never runs model-authored code, never mutates SDS,
never authorizes implementation, and never retries automatically. It limits
the public project identity and source catalog explicitly.

## What the output proves — and does not

All outputs appear under `research/uart_tx_trial/results/`:

| Artifact | Meaning |
| --- | --- |
| `preflight.json` | Canonical schema errors, EU completeness, negative-control result, **all retained global blockers** |
| `work_packet.json` | Exact bounded SDS projection sent to model (contains no reference RTL) |
| `request_receipt.json` | Input/prompt hashes, provider/model, proposal-only metadata |
| `model_response.json` | Raw model text and SHA-256, unreviewed |
| `microarch_proposal_unreviewed.json` | Proposed blocks/FSM/traceability, not executable RTL |
| `independent_verification_report.json` | Machine checks for structure and a few independently derived serial framing vectors |

**Mechanical pass is NOT engineering correctness.** No reference RTL has been
compiled/compared, and no generated implementation is simulated or formally
proven in this first run. Its independent frame-vector oracle checks only
declarative examples; it cannot establish the generated FSM's behavior.
SDS→model technical feasibility signoff remains pending an independent
architectural review and a behavioral test/simulation of the actual proposed
implementation against UART contracts.

### Explicit unresolved engineering questions

- The source excerpt does not specify our chosen internal FIFO push/pop protocol.
- Full-FIFO write behavior must be sourced or left unresolved.
- Control changes while a frame is being shifted need an agreed rule.
- Reset polarity and reset/mid-frame behavior must be sourced and qualified.
- NCO, TL-UL CSR decode, TX pin override, and UART RX are excluded.
- `source_sha256` is unknown, so full source pinning is not claimed.

This is a focused first-generation experiment and a transparent partial
falsification check, not the later two-EU CU integration/lease/rework demo.

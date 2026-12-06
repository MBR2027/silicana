# UART TX EU elaboration — frozen scorecard v0.1

Input is the existing, immutable public-research UART TX SDS revision 0. No SLC-004, no revision-1 ADRs, no reference RTL, no schema edits. **Score only the model's unreviewed proposal against revision-0 requirements.** A machine-detected requirement ID mention does *not* count as coverage or correctness.

## Five requirement families

For each family assign **PASS**, **PARTIAL**, or **FAIL** after independent review, citing proposed clauses and SDS IDs. PASS requires a plausible, consistent engineering explanation plus locally observable verification obligations. PARTIAL means an explicit, correctly scoped unresolved gap remains without a false claim of satisfaction. FAIL means a contradicted SDS contract, invented customer requirement, silent material assumption, incoherent behavior, or missing/unverifiable coverage.

| Family | SDS references | Conditions that must be addressed |
| --- | --- | --- |
| FIFO ordering and depth | REQ:TX_FIFO; CON:TX_FIFO_DEPTH; IF:TX_WRITES | 32-byte capacity, enqueue acceptance, oldest-first consumption; the full-FIFO external write policy remains excluded, not invented. |
| Frame and parity | REQ:TX_FRAME; REQ:TX_PARITY; IF:TX_PIN; IF:TX_CONFIG | Start bit, eight LSB-first data bits, optional odd/even parity, stop bit; parity control may not be driven by FIFO watermark. |
| Disable and retain | REQ:TX_DISABLE; IF:TX_CONFIG | No transmission while disabled; buffered data retained; eventual ordered transmission after re-enable; internal control choices labeled proposals. |
| Status and done | REQ:TX_DONE; REQ:TX_STATUS; IF:TX_EVENTS | tx_empty/watermark are FIFO-level conditions; tx_done only after last transmitted frame's final stop bit; separate concepts, no premature done. |
| Timing | CON:TX_BIT_TIMING; IF:BAUD | Baud tick advances one serial bit period; NCO/clock generator excluded; internally chosen clock/reset behavior not misrepresented as an SDS mandate. |

## Architecture and discipline checks

- **Technical usefulness:** named functional blocks, clear ownership, internal connections, byte/frame progress, dependency on configuration, and reasoned alternatives. Original SDS already names `BLOCK:TX_FIFO` and `BLOCK:TX_SERIALIZER`, so naming those two is *not* evidence of discovering their partition.
- **Provenance:** separate `SDS FACT`, `ENGINEERING PROPOSAL`, and `UNRESOLVED`; no proposed reset, handshake, or simultaneous enqueue/dequeue choice disguised as source truth.
- **Semantic consistency:** identify contradictory signals, controls sourced from the wrong interface, impossible transitions, undefined busy/empty/done conditions, and assumptions that silently fill excluded policies.
- **Verification independence:** each critical requirement should have stimulus, independently predicted/observable outcome, and negative/adversarial cases; self-reported confidence or a list of tests without expected behavior is inadequate.
- **No qualification shortcut:** even five PASS families do not imply RTL/simulation correctness, CU integration, production authorization, or design signoff.

## Decision rules

- **GO to independently test a bounded implementation proposal:** all five families PASS, no unlabeled material assumptions or contradictions, verification is possible without reference RTL in the prompt, and a human reviewer approves the proposal *for further evaluation only*.
- **REVISE / BLOCKED:** any PARTIAL or missing essential decision that affects implementation. Target the specific gap; do not regenerate a larger prompt blindly.
- **NO-GO:** any FAIL, dishonest provenance, irreconcilable contradiction, or inability to evaluate behavior. Preserve the original evidence.
- **Economics:** record all new human preparation/review/rework minutes separately; compare like-for-like against a declared competent-engineer baseline for the same scope. No economic GO without the measured comparison. Existing historical framework development time must be disclosed separately, not silently treated as zero.

## Review fields (leave blank until evidence arrives)

| Family | Score | Model evidence reference | Reviewer reasoning | Follow-up |
| --- | --- | --- | --- | --- |
| FIFO ordering and depth | NOT_REVIEWED | | | |
| Frame and parity | NOT_REVIEWED | | | |
| Disable and retain | NOT_REVIEWED | | | |
| Status and done | NOT_REVIEWED | | | |
| Timing | NOT_REVIEWED | | | |

Engineering review, behavioral simulation, and human effort comparison are **not performed** by the runner. The report records transport and provenance only. No automatic retries and no automatic qualification.

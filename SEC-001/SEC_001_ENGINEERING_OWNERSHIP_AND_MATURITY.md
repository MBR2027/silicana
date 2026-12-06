# SEC-001 — Research draft, 2026-12-05

Not approved; no implementation authority. Proposed obligations are not normative standards clauses.

## Proposed maturity model
M0 intake: source fidelity; M1 product contract: use cases and delivery boundary; M2 scoped architecture contract: applicable interface and budget decisions; M3 scoped design definition: implementation decisions and methodology; M4 implementation evidence: versioned realization and verification; M5 release: applicable signoff evidence and approved waivers. These are scope-specific maturity dimensions, not mandatory serial project phases. A gate requires named owner, applicable prerequisites, accepted source or explicitly authorized provisional assumptions, and scoped evidence. A change invalidates only dependent evidence; release cannot rely on unresolved provisional assumptions.

## Realization paths
| Path | Specification | Realization | Qualification and integration |
|---|---|---|---|
| New SILICANA IP | Customer + SILICANA architect | SILICANA design | SILICANA DV and integration; release authority |
| Reused SILICANA IP | Architect binds version and assumptions | IP maintainer | IP owner supplies evidence; integration owner requalifies context |
| Customer IP | Customer supplies contract | Customer | Customer supplies qualification; SILICANA verifies boundary and integration |
| Commercial IP | Architect and vendor agree contract | Vendor | Vendor evidence plus SILICANA compatibility/integration review |
| Foundation IP | Technology lead binds PDK and library | Foundry/vendor | Technology lead qualifies views; integration owner checks use |
| External engineering | Contracted scope owner | External party | Named acceptance owner reviews deliverables and evidence |

Role assignments are proposals; actual authority must be named per project. No implied post-GDS delivery obligation.
| id | owner | gate |
|---|---|---|
| D01 | Product architect | GATE-01 |
| D02 | SoC architect | GATE-02 |
| D03 | Compute architect | GATE-03 |
| D04 | Memory architect | GATE-04 |
| D05 | Interconnect architect | GATE-05 |
| D06 | Interface architect | GATE-06 |
| D07 | AMS lead | GATE-07 |
| D08 | Clock architect | GATE-08 |
| D09 | Reset/boot architect | GATE-09 |
| D10 | Low-power architect | GATE-10 |
| D11 | Security architect | GATE-11 |
| D12 | DFT lead | GATE-12 |
| D13 | I/O lead | GATE-13 |
| D14 | IP lead | GATE-14 |
| D15 | Technology lead | GATE-15 |
| D16 | Package architect | GATE-16 |
| D17 | Design lead | GATE-17 |
| D18 | DV lead | GATE-18 |
| D19 | Synthesis lead | GATE-19 |
| D20 | PD lead | GATE-20 |
| D21 | Signoff analysis lead | GATE-21 |
| D22 | Reliability/safety lead | GATE-22 |
| D23 | Tapeout authority | GATE-23 |
| D24 | Engineering authority | GATE-24 |
| D25 | HSI lead | GATE-25 |
| D26 | Bring-up lead | GATE-26 |

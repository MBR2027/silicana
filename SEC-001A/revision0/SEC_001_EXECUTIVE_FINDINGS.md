# SEC-001 — Research draft, 2026-12-05

Not approved; no implementation authority. Proposed obligations are not normative standards clauses.

## Outcome
26 domains, 82 proposed obligations, 51 representative directed dependencies. This is an initial structured coverage inventory, not exhaustive industrial qualification.

## Findings
- Functional hierarchy alone cannot capture clock, power, security, DFT and physical constraints; preserve cross-cutting views and explicit ownership seams.
- Firmware/register contracts and pre-silicon bring-up needs are distinct interfaces to the customer and downstream teams.
- Technology-dependent rules must be bound by authorized sources, not invented.
- Distinguish specification maturity from verification and physical release evidence.
- Use conditional applicability, scoped gates and realization-specific responsibilities.
- Open seams: mixed-signal verification ownership, package/die release boundary, multi-die test and known-good-die responsibility, safety assessment independence, production test/yield responsibility, software validation boundary, board/system assumptions, PDK/tool certification, IP licensing/export constraints.

## Limitations and next gate
Many acceptance criteria remain review-level rather than quantified; dependency inventory is representative, not complete. Domain classification is primary only; secondary roles require refinement. Sources are public overview pages, not a clause-level standards assessment. Obtain specialist review and customer/foundry-specific criteria before declaring SEC-001 complete. No Core v1.0 gap analysis, implementation or A01 Stage 2 authorized. Stop for founder review.

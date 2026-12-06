# SEC-001A — Revision 1 research draft

2026-12-05. Research only; no implementation authority or engineering acceptance. All limits remain to be bound by authorized sources.

Each pilot is a bounded illustrative scenario, not a customer spec. The seven dimensions below are analytical categories, not a new contract schema.

## P01 — Coherent interconnect: protected shared cache-line access

Domains: D04, D05, D11, D25; source context: S03

**Requirement:** A permitted CPU requester must observe the specified shared-memory consistency model; denied requesters must not alter protected data.

**Contract:** One coherent request path from CPU/cache through address translation and access control to home/target and response; define observable ordering, permission, response and completion semantics.

**Constraint:** Bind address view, cache-line granularity, shareability, requester identity, outstanding capacity and selected protocol version; latency/load assumptions separately bound.

**Decision:** Choose coherence/home placement, translation position and denial response only after owners agree; no selection made.

**Methodology:** Review address/permission map; protocol assertions, litmus tests, concurrent snoop and denied-access tests; formal safety/progress with explicit fairness assumptions.

**Artifact:** Versioned map, agent capability matrix, coherence/permission contract, reference model and verification plan.

**Evidence Signoff:** All approved litmus outcomes allowed, forbidden outcomes absent in assessed scope, denied write cannot modify protected line, required ordering and completion checks pass; architecture and security accept spec separately from DV results.

**Gates:** Address/security views and protocol capabilities bound before detailed transaction contract; accepted contract and model before implementation verification; release requires version-matched DV evidence and security acceptance.

**Change Impact:** Change region shareability: reconsider translation attributes, cache behavior, protocol checks, firmware mapping and affected proofs; do not invalidate unrelated physical evidence without dependency.

**Open Questions:** Unknown protocol/profile, memory model, permission rules, line size, traffic and error policies. Specialist: coherence and security architects.

**Directed interface exchanges:**
- P01-DEP-01: CPU/cache owner provides request identity and attributes to translation owner
- P01-DEP-02: translation supplies resolved address/permissions to fabric
- P01-DEP-03: fabric supplies coherent transaction to home/cache owner
- P01-DEP-04: response and fault status returned to requester and HSI

**Acceptance authority:** Named discipline leads and independent designated release authority; no individual appointed or evidence accepted

## P02 — Multi-voltage PLL/DVFS: operating-point transition

Domains: D07, D08, D09, D10, D15, D21; source context: S02, S18

**Requirement:** A subsystem transitions between approved voltage/frequency points without violating electrical limits or corrupting architecturally retained state.

**Contract:** Trace one upward transition: power manager requests operating point, regulator/rail status confirms safe voltage, clock controller selects qualified PLL output, reset/isolation control releases only when prerequisites satisfied. Downward transition requires frequency reduction before voltage reduction where required by qualified envelope.

**Constraint:** Bind qualified V/f pairs, rail tolerance/ramp, PLL supply and reference limits, lock criterion, clock-switch pulse limits, reset release and level-shifter eligibility; no values assumed.

**Decision:** Select sequencing, clock source during PLL relock, retention/isolation behavior and timeout recovery; decisions pending. No assumption that reset or isolation is required in every DVFS transition.

**Methodology:** Power-aware simulation and assertions, PLL model/corner review, clock transition checks, MMMC STA and power integrity analysis for affected modes.

**Artifact:** Operating-point table, transition state diagram, rail-good/lock handshake, UPF intent, SDC mode constraints, corner/analysis matrix.

**Evidence Signoff:** No transition leaves authorized V/f envelope under specified conditions; clock output meets qualified switching limits; required state preserved; timeout reaches specified recovery; all required timing and rail checks meet bound limits. Separate power/clock review and analysis acceptance.

**Gates:** Operating points require PDK and regulator/PLL bounds before approval; sequencing contract requires explicit status meanings and failure behavior; implementation closure requires correlated UPF/SDC/model revisions and accepted analysis.

**Change Impact:** Change lower voltage: reopen library eligibility, PLL supply assumption if affected, level shifters, power-state/clock constraints and timing/IR checks; rerun transition verification where bounds changed.

**Open Questions:** Unknown PDK, regulator topology, PLL supply coupling, ramp/lock limits, state preservation requirements and recovery timeout. Specialists: AMS, low-power, STA and PI.

**Directed interface exchanges:**
- P02-DEP-01: D15 provides qualified library/model ranges to D10 and D07
- P02-DEP-02: D10 sends operating-point and rail status to D08
- P02-DEP-03: D07 provides qualified lock/output behavior to D08
- P02-DEP-04: D08 provides clock-valid to D09
- P02-DEP-05: D09 supplies release/hold state to D10
- P02-DEP-06: D10/D08 supply power/clock modes to D21
- P02-DEP-07: D21 returns timing/rail feasibility to D10

**Acceptance authority:** Named discipline leads and independent designated release authority; no individual appointed or evidence accepted

## P03 — SRAM repair: MBIST failure to persistent repair load

Domains: D04, D11, D12, D22; source context: S07, S19

**Requirement:** Repairable SRAM must meet approved test and repair objectives without programming unauthorized OTP regions.

**Contract:** Trace one detected repairable defect through MBIST diagnosis, redundancy allocation, authorized repair-data programming, readback and subsequent boot-time repair load; unrepairable case follows defined disposition.

**Constraint:** Bind macro fault model, spare rows/columns, repair encoding, fuse allocation, programming conditions, lifecycle access and tester limits; distinguish soft repair simulation from irreversible physical programming.

**Decision:** Select test algorithm, repair allocation policy, fuse ownership and irreversible programming authorization; no choices approved.

**Methodology:** Fault injection, repair allocation checks, fuse controller model tests, lifecycle denial cases, reset/boot repair load simulation and production test pattern review.

**Artifact:** Macro repair contract, test plan, repair map, OTP region/authorization contract, pattern and test evidence plan.

**Evidence Signoff:** Specified repairable cases remap correctly; unrepairable cases classified; no out-of-scope fuse access; readback and repair reload match allocated map; actual silicon programming/yield evidence remains downstream unless contracted.

**Gates:** Macro repair model and OTP rights required before pattern design; programming requires separate authorized manufacturing gate; pre-silicon closure requires model evidence, not actual fuse programming.

**Change Impact:** Change macro spare geometry: reopen allocation/encoding, OTP size/map, MBIST pattern and residual fault analysis; unchanged unrelated security functions retain evidence only after impact review.

**Open Questions:** Unknown memory vendor, spare capacity, fuse technology, programming limits, lifecycle and fault coverage targets. Specialists: DFT, SRAM and OTP owners.

**Directed interface exchanges:**
- P03-DEP-01: D04 supplies macro repair ports/geometry to D12
- P03-DEP-02: D12 sends validated repair map to D11 OTP owner
- P03-DEP-03: D11 supplies permitted region/lifecycle and programming status to D12
- P03-DEP-04: D12 supplies repair-load contract to D04
- P03-DEP-05: D22 consumes test/repair scope and residual fault evidence

**Acceptance authority:** Named discipline leads and independent designated release authority; no individual appointed or evidence accepted

## P04 — PCIe/SerDes hard-IP: lane channel and reference-clock integration

Domains: D06, D07, D13, D14, D15, D16, D21, D22; source context: S11, S15, S20

**Requirement:** A selected PCIe endpoint shall establish the contracted link profile and transfer traffic across a qualified electrical channel.

**Contract:** Trace one lane from controller/PHY boundary through hard SerDes TX/RX, die pad/bump, package and board reference channel to partner; trace reference clock and reset prerequisites only where they constrain this lane; no full PCIe subsystem spec.

**Constraint:** Bind selected protocol/profile, lane/rate, PHY version, PDK views, clock/jitter assumptions, package/channel model and electrical budgets; board boundary and ESD assumptions explicit.

**Decision:** Choose IP/version, lane mapping, clock architecture and channel allocation after vendor/foundry/customer review; no selected generation or numerical limits.

**Methodology:** Check controller/PHY boundary, IP model/view consistency, channel and jitter budget analysis, lane connectivity, link simulation and applicable compliance plan; licensed requirements only via authorized human/vendor inputs.

**Artifact:** IP qualification manifest, lane/bump map, clock/interface contract, channel model and budget, ESD/reliability assumptions, integration and compliance plan.

**Evidence Signoff:** Lane mapping matches physical/logical views; required channel metrics within authorized budget; selected link modes and failure/recovery tests pass; ESD and reliability evidence accepted for scoped release; laboratory compliance not asserted pre-silicon.

**Gates:** No IP qualification without version, permitted rights and matching views; no channel closure without reference plane and model revision; link and physical acceptance separate; compliance testing downstream if not contracted.

**Change Impact:** Change package lane routing: reopen connectivity, channel/jitter budget, affected PHY settings and ESD/reliability assumptions where relevant; retain unaffected transaction-level results only after documented assessment.

**Open Questions:** Unknown licensed profile, vendor integration manual, clock source, board model, package stack and qualification targets. Specialists: PHY, package/SI, IP licensing and reliability. PCI-SIG specification content not ingested.

**Directed interface exchanges:**
- P04-DEP-01: D15 supplies process/model eligibility to D14
- P04-DEP-02: D14 supplies qualified PHY views to D07 and controller contract to D06
- P04-DEP-03: D07 supplies lane/clock/electrical assumptions to D13
- P04-DEP-04: D13 supplies pad/bump mapping to D16
- P04-DEP-05: D16 supplies channel model to D21
- P04-DEP-06: D21 returns margin assessment to D07/D06
- P04-DEP-07: D22 reviews protection/stress evidence with D13/D16

**Acceptance authority:** Named discipline leads and independent designated release authority; no individual appointed or evidence accepted

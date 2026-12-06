# SILICANA SEC-002 — Revision 1

Founder decisions CA01–CA12 enacted; consolidated abstract architecture, not implementation authorization.

Pilot source: frozen SEC-001A/PILOTS.md and pilots.json. All interface fields below are proposed abstract types, not protocol pin definitions; quantities/limits remain UNBOUND. No engineering choices or evidence approved. Interface threads refine source exchanges (P01 splits permission query/result; no change to baseline).

## P01 — Coherent interconnect: protected shared cache-line access

**requirement:** A permitted CPU requester must observe the specified shared-memory consistency model; denied requesters must not alter protected data.

**contract:** One coherent request path from CPU/cache through address translation and access control to home/target and response; define observable ordering, permission, response and completion semantics.

**constraint:** Bind address view, cache-line granularity, shareability, requester identity, outstanding capacity and selected protocol version; latency/load assumptions separately bound.

**decision:** Choose coherence/home placement, translation position and denial response only after owners agree; no selection made.

**methodology:** Review address/permission map; protocol assertions, litmus tests, concurrent snoop and denied-access tests; formal safety/progress with explicit fairness assumptions.

**artifact:** Versioned map, agent capability matrix, coherence/permission contract, reference model and verification plan.

**evidence_signoff:** All approved litmus outcomes allowed, forbidden outcomes absent in assessed scope, denied write cannot modify protected line, required ordering and completion checks pass; architecture and security accept spec separately from DV results.

| Interface | Producer → consumer | Payload type / fields | Assumption | Guarantee |
|---|---|---|---|---|
| P01-IF-01 | D04 → D05 | RequestIdentity: requester:ID; address:Address; attributes:EnumSet | identity authenticated; address view bound | translation input interpretable |
| P01-IF-02 | D05 → D11 | PermissionQuery: resolved_address:Address; operation:Enum; identity:ID | translation valid | authorization result defined |
| P01-IF-03 | D11 → D05 | PermissionResult: allowed:Bool; fault:Enum|null | policy revision bound | denied write cannot modify protected data |
| P01-IF-04 | D05 → D04 | CoherentTransaction: line:Address; order_tag:ID; operation:Enum | permission true; coherence profile bound | response conforms to selected memory model |
| P01-IF-05 | D05 → D25 | Completion: status:Enum; ordering_class:Enum | response contract bound | HSI observes defined fault/completion |

**Activity gate and maturity:** Address view and security policy review may start independently; detailed coherent verification requires protocol and permission binding.

**Evidence/acceptance:** Method and criterion must be bound; evidence producer distinct from discipline acceptance authority. No actual artifact/evidence generated. Current outcome BLOCKED for implementation closure.

**Change impact:** Change shareability → translation attributes, cache behavior, ordering checks, firmware map.

**Counterexample:** Denied write acknowledged as successful or empty traffic proof: FAIL for contradiction; vacuous proof not acceptance.

**Open source inputs:** Unknown protocol/profile, memory model, permission rules, line size, traffic and error policies. Specialist: coherence and security architects.

## P02 — Multi-voltage PLL/DVFS: operating-point transition

**requirement:** A subsystem transitions between approved voltage/frequency points without violating electrical limits or corrupting architecturally retained state.

**contract:** Trace one upward transition: power manager requests operating point, regulator/rail status confirms safe voltage, clock controller selects qualified PLL output, reset/isolation control releases only when prerequisites satisfied. Downward transition requires frequency reduction before voltage reduction where required by qualified envelope.

**constraint:** Bind qualified V/f pairs, rail tolerance/ramp, PLL supply and reference limits, lock criterion, clock-switch pulse limits, reset release and level-shifter eligibility; no values assumed.

**decision:** Select sequencing, clock source during PLL relock, retention/isolation behavior and timeout recovery; decisions pending. No assumption that reset or isolation is required in every DVFS transition.

**methodology:** Power-aware simulation and assertions, PLL model/corner review, clock transition checks, MMMC STA and power integrity analysis for affected modes.

**artifact:** Operating-point table, transition state diagram, rail-good/lock handshake, UPF intent, SDC mode constraints, corner/analysis matrix.

**evidence_signoff:** No transition leaves authorized V/f envelope under specified conditions; clock output meets qualified switching limits; required state preserved; timeout reaches specified recovery; all required timing and rail checks meet bound limits. Separate power/clock review and analysis acceptance.

| Interface | Producer → consumer | Payload type / fields | Assumption | Guarantee |
|---|---|---|---|---|
| P02-IF-01 | D15 → D10 | OperatingEnvelope: voltage:Quantity<V>; frequency:Quantity<Hz>; corner:ID | qualified models available | approved V/f pairs only |
| P02-IF-02 | D10 → D08 | RailReady: point:ID; voltage_status:Enum; epoch:ID | rail qualified at requested point | clock switch only after current rail status |
| P02-IF-03 | D07 → D08 | PLLStatus: lock:Bool; output_frequency:Quantity<Hz>; mode:ID | reference/supply within vendor bounds | qualified lock semantics |
| P02-IF-04 | D08 → D09 | ClockValid: valid:Bool; point:ID; epoch:ID | clock output qualified | release only when mode prerequisites met |
| P02-IF-05 | D09 → D10 | ReleaseStatus: hold:Bool; isolation:Enum; epoch:ID | reset/isolation policy bound | state retained as required |
| P02-IF-06 | D10+D08 → D21 | ModeConstraint: point:ID; rail:Quantity<V>; clock:Quantity<Hz>; corner:ID | correlated mode and library views | timing/rail assessment scoped |
| P02-IF-07 | D21 → D10 | Feasibility: mode:ID; verdict:Enum; evidence:Ref | analysis inputs version matched | no operating point approval without accepted bounds |

**Activity gate and maturity:** Provisional sequencing model may use explicitly hypothetical operating points; no qualified UPF/STA or rail release until authorized envelope and PLL semantics bound.

**Evidence/acceptance:** Method and criterion must be bound; evidence producer distinct from discipline acceptance authority. No actual artifact/evidence generated. Current outcome BLOCKED for implementation closure.

**Change impact:** Lower voltage → library eligibility, PLL if supply coupled, level shifting, UPF/SDC, timing/IR.

**Counterexample:** Stale lock from previous operating point: epoch mismatch blocks release; frequency before safe voltage fails sequencing.

**Open source inputs:** Unknown PDK, regulator topology, PLL supply coupling, ramp/lock limits, state preservation requirements and recovery timeout. Specialists: AMS, low-power, STA and PI.

## P03 — SRAM repair: MBIST failure to persistent repair load

**requirement:** Repairable SRAM must meet approved test and repair objectives without programming unauthorized OTP regions.

**contract:** Trace one detected repairable defect through MBIST diagnosis, redundancy allocation, authorized repair-data programming, readback and subsequent boot-time repair load; unrepairable case follows defined disposition.

**constraint:** Bind macro fault model, spare rows/columns, repair encoding, fuse allocation, programming conditions, lifecycle access and tester limits; distinguish soft repair simulation from irreversible physical programming.

**decision:** Select test algorithm, repair allocation policy, fuse ownership and irreversible programming authorization; no choices approved.

**methodology:** Fault injection, repair allocation checks, fuse controller model tests, lifecycle denial cases, reset/boot repair load simulation and production test pattern review.

**artifact:** Macro repair contract, test plan, repair map, OTP region/authorization contract, pattern and test evidence plan.

**evidence_signoff:** Specified repairable cases remap correctly; unrepairable cases classified; no out-of-scope fuse access; readback and repair reload match allocated map; actual silicon programming/yield evidence remains downstream unless contracted.

| Interface | Producer → consumer | Payload type / fields | Assumption | Guarantee |
|---|---|---|---|---|
| P03-IF-01 | D04 → D12 | RepairGeometry: macro_revision:ID; spare_geometry:TypeRef; encoding:TypeRef | vendor repair model qualified | allocation respects geometry |
| P03-IF-02 | D12 → D11 | RepairMap: macro:ID; repair_bits:BitVector; region:ID | allocation valid and region bound | no out-of-scope programming |
| P03-IF-03 | D11 → D12 | ProgrammingStatus: region:ID; authorization:Ref; readback:BitVector | manufacturing authority; lifecycle policy | readback matches authorized data |
| P03-IF-04 | D12 → D04 | RepairLoad: macro:ID; encoding:TypeRef; repair_bits:BitVector | boot/load protocol bound | remap matches accepted allocation |
| P03-IF-05 | D12 → D22 | ResidualFaultEvidence: fault_model:ID; coverage:Quantity<ratio>; residual:TypeRef | fault scope and method bound | residual risk independently assessed |

**Activity gate and maturity:** Fault-model exploration may be provisional; pattern release needs qualified macro geometry and OTP rights; actual programming prohibited in research.

**Evidence/acceptance:** Method and criterion must be bound; evidence producer distinct from discipline acceptance authority. No actual artifact/evidence generated. Current outcome BLOCKED for implementation closure.

**Change impact:** Spare geometry → allocation, encoding, fuse map, test patterns, residual faults.

**Counterexample:** Simulation PASS cannot authorize OTP programming; missing lifecycle permission blocks irreversible action.

**Open source inputs:** Unknown memory vendor, spare capacity, fuse technology, programming limits, lifecycle and fault coverage targets. Specialists: DFT, SRAM and OTP owners.

## P04 — PCIe/SerDes hard-IP: lane channel and reference-clock integration

**requirement:** A selected PCIe endpoint shall establish the contracted link profile and transfer traffic across a qualified electrical channel.

**contract:** Trace one lane from controller/PHY boundary through hard SerDes TX/RX, die pad/bump, package and board reference channel to partner; trace reference clock and reset prerequisites only where they constrain this lane; no full PCIe subsystem spec.

**constraint:** Bind selected protocol/profile, lane/rate, PHY version, PDK views, clock/jitter assumptions, package/channel model and electrical budgets; board boundary and ESD assumptions explicit.

**decision:** Choose IP/version, lane mapping, clock architecture and channel allocation after vendor/foundry/customer review; no selected generation or numerical limits.

**methodology:** Check controller/PHY boundary, IP model/view consistency, channel and jitter budget analysis, lane connectivity, link simulation and applicable compliance plan; licensed requirements only via authorized human/vendor inputs.

**artifact:** IP qualification manifest, lane/bump map, clock/interface contract, channel model and budget, ESD/reliability assumptions, integration and compliance plan.

**evidence_signoff:** Lane mapping matches physical/logical views; required channel metrics within authorized budget; selected link modes and failure/recovery tests pass; ESD and reliability evidence accepted for scoped release; laboratory compliance not asserted pre-silicon.

| Interface | Producer → consumer | Payload type / fields | Assumption | Guarantee |
|---|---|---|---|---|
| P04-IF-01 | D15 → D14 | ProcessEligibility: process:ID; view_manifest:Digest; corners:IDSet | authorized PDK and license | matching eligible views |
| P04-IF-02 | D14 → D07+D06 | IPViews: ip_revision:ID; model_manifest:Digest; boundary_type:TypeRef | rights and vendor integration requirements bound | qualified PHY/controller contract |
| P04-IF-03 | D07 → D13 | LaneBoundary: lane:ID; electrical_plane:ID; clock_profile:ID | PHY model and limits bound | pad compatibility |
| P04-IF-04 | D13 → D16 | BumpMapping: lane:ID; bump:ID; polarity:Enum; plane:ID | pad/bump view consistency | logical/physical mapping preserved |
| P04-IF-05 | D16 → D21 | ChannelModel: model_digest:Digest; planes:IDPair; mode:ID | package/board boundary bound | channel analysis uses correct planes |
| P04-IF-06 | D21 → D07+D06 | MarginAssessment: mode:ID; metric:Quantity; limit_ref:Ref; verdict:Enum | authorized budget and model | margin within bound criterion |
| P04-IF-07 | D13+D16 → D22 | ProtectionEvidence: scope:ID; stress_model:Digest; evidence:Ref | protection assumptions bound | independent reliability disposition |

**Activity gate and maturity:** Lane-map proposal may proceed provisionally; qualification needs licensed views; channel closure needs model and reference planes; lab compliance separate.

**Evidence/acceptance:** Method and criterion must be bound; evidence producer distinct from discipline acceptance authority. No actual artifact/evidence generated. Current outcome BLOCKED for implementation closure.

**Change impact:** Package routing → channel model, jitter/margin, PHY settings and protection assumptions; transaction evidence retained only after review.

**Counterexample:** Same PHY name with changed model digest or different reference planes: affected evidence stale or incompatible, not PASS.

**Open source inputs:** Unknown licensed profile, vendor integration manual, clock source, board model, package stack and qualification targets. Specialists: PHY, package/SI, IP licensing and reliability. PCI-SIG specification content not ingested.


## Revision 1 consistency walkthroughs (conceptual only)
| Pilot | Normative input | Lease/commit guard | Evidence and acceptance | Change / counterexample disposition |
|---|---|---|---|---|
| P01 | typed identity, permission and memory-model constraints | unbound mandatory policy blocks authoritative execution | independent security/DV and residual coherence acceptance | denied write reported successful: FAIL only if qualified witness and applicable semantics; otherwise BLOCKED |
| P02 | qualified V/f envelope and transition context | hypothetical sequencing lease tags all assumptions; stale rail/PLL epoch blocks release | current correlated mode evidence, independent power/clock acceptance | voltage or library change fences affected work; prior lock status cannot authorize new transition |
| P03 | approved repair map, rights and realization profile | no provisional or simulation lease can program physical fuses | independent test/security acceptance plus separate physical programming authority | altered fuse encoding invalidates repair/reload evidence; no irreversible action |
| P04 | versioned vendor views, license, package channel and reference planes | qualification and integration scopes separate; missing mandatory view blocks dependent work | independent electrical and integration acceptance; vendor evidence insufficient alone | changed model digest triggers requalification absent scoped certified equivalence |

All 24 interface predicates remain UNBOUND; no hardware result or executable semantic validation claimed.

# SEC-001A — Revision 1 research draft

2026-12-05. Research only; no implementation authority or engineering acceptance. All limits remain to be bound by authorized sources.

## Parent taxonomy

- **D01 — Product definition and system requirements** (Governance/enabling; Product architect)
- **D02 — System architecture and partitioning** (Horizontal; SoC architect)
- **D03 — Compute and processing** (Vertical; Compute architect)
- **D04 — Memory architecture and hierarchy** (Vertical; Memory architect)
- **D05 — Interconnect, coherency and address management** (Vertical; Interconnect architect)
- **D06 — Interfaces and communication protocols** (Vertical; Interface architect)
- **D07 — Analog, mixed-signal and RF** (Vertical; AMS lead)
- **D08 — Clock generation and distribution** (Horizontal; Clock architect)
- **D09 — Reset, boot and initialization** (Horizontal; Reset/boot architect)
- **D10 — Power architecture and management** (Horizontal; Low-power architect)
- **D11 — Security and hardware trust** (Horizontal; Security architect)
- **D12 — DFT and production test** (Horizontal; DFT lead)
- **D13 — I/O, pads, pins and ESD** (Horizontal; I/O lead)
- **D14 — IP selection, procurement and qualification** (Governance/enabling; IP lead)
- **D15 — Technology, foundry and PDK** (Governance/enabling; Technology lead)
- **D16 — Die, chiplet and package architecture** (Horizontal; Package architect)
- **D17 — Microarchitecture and RTL** (Lifecycle; Design lead)
- **D18 — Design verification and emulation** (Lifecycle; DV lead)
- **D19 — Synthesis and implementation constraints** (Lifecycle; Synthesis lead)
- **D20 — Physical design and integration** (Lifecycle; PD lead)
- **D21 — Timing, power and signal integrity** (Horizontal; Signoff analysis lead)
- **D22 — Reliability, safety and manufacturability** (Horizontal; Reliability/safety lead)
- **D23 — Signoff and tapeout** (Lifecycle; Tapeout authority)
- **D24 — Engineering governance and change management** (Governance/enabling; Engineering authority)
- **D25 — Firmware and hardware-software interface contracts** (Horizontal; HSI lead)
- **D26 — Silicon bring-up, characterization and post-silicon observability** (Lifecycle; Bring-up lead)

## Refined coverage

### D01.01 — Use cases and workload
- Applicability: Any product
- Owners: Product architect; shared: Customer, system architect
- Inputs: Customer workloads and mission
- Outputs: Workload suite and performance envelope
- Acceptance: All contracted workload cases have measurable throughput, latency and operating conditions
- Evidence: Workload acceptance matrix
- Major dependencies: D03, D04, D06
- Review: Product architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D01.02 — Commercial scope and responsibility
- Applicability: Any engagement
- Owners: Product architect; shared: Customer, program lead
- Inputs: Delivery boundary, budget, schedule
- Outputs: Scope and exclusions
- Acceptance: Each deliverable has one accountable owner and explicit acceptance boundary
- Evidence: Signed scope matrix
- Major dependencies: D14, D23, D24
- Review: Product architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D01.03 — Product targets and tradeoffs
- Applicability: Any product
- Owners: Product architect; shared: System, technology leads
- Inputs: Workload, market, cost constraints
- Outputs: PPA and cost budgets
- Acceptance: Budget allocations reconcile with approved product targets
- Evidence: Budget reconciliation report
- Major dependencies: D02, D15, D21
- Review: Product architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D01.04 — Mission and operating envelope
- Applicability: Any product
- Owners: Product architect; shared: Reliability, customer
- Inputs: Environment, lifetime, usage
- Outputs: Operating and mission profile
- Acceptance: Each required mode has bounded environment and duty cycle or explicit open decision
- Evidence: Mission profile review
- Major dependencies: D10, D22
- Review: Product architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D02.01 — Functional partition
- Applicability: Multiple functional blocks
- Owners: SoC architect; shared: Subsystem architects
- Inputs: Use cases and responsibility
- Outputs: Block boundary and ownership map
- Acceptance: Each required function assigned exactly one accountable partition
- Evidence: Allocation trace matrix
- Major dependencies: D03, D04, D05
- Review: SoC architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D02.02 — Interface and integration architecture
- Applicability: Multiple interacting components
- Owners: SoC architect; shared: Interface, IP leads
- Inputs: Partition and traffic
- Outputs: Interface and integration map
- Acceptance: Every required connection has compatible producer and consumer contracts
- Evidence: Interface audit
- Major dependencies: D05, D06, D14
- Review: SoC architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D02.03 — Resource and budget allocation
- Applicability: Shared resources or performance targets
- Owners: SoC architect; shared: System analysis leads
- Inputs: Product budgets and demand
- Outputs: Allocated latency, bandwidth, power, area
- Acceptance: Allocated budgets plus reserves fit approved system limits
- Evidence: Budget model
- Major dependencies: D01, D21
- Review: SoC architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D02.04 — Mode and configuration composition
- Applicability: Multiple operating configurations
- Owners: SoC architect; shared: Power, boot, security leads
- Inputs: Product modes and dependencies
- Outputs: Mode compatibility matrix
- Acceptance: All supported mode combinations evaluated; illegal combinations identified
- Evidence: Mode reachability review
- Major dependencies: D09, D10, D11
- Review: SoC architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D03.01 — CPU and instruction execution
- Applicability: Programmable CPU present
- Owners: Compute architect; shared: Firmware, security
- Inputs: ISA, privilege, workload
- Outputs: Core and architectural feature contract
- Acceptance: Selected ISA and feature tests meet contracted conformance scope
- Evidence: Architecture test results
- Major dependencies: D04, D11, D25
- Review: Compute architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D03.02 — Accelerator and DSP datapath
- Applicability: Accelerator present
- Owners: Compute architect; shared: DV, software
- Inputs: Algorithms, numeric accuracy, throughput
- Outputs: Datapath and numerical contract
- Acceptance: Error and throughput measured against approved reference model
- Evidence: Numerical comparison
- Major dependencies: D04, D18
- Review: Compute architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D03.03 — Scheduling and concurrency
- Applicability: Multiple execution contexts
- Owners: Compute architect; shared: Interconnect, firmware
- Inputs: Workload, dependencies, priorities
- Outputs: Scheduling and synchronization contract
- Acceptance: Stress workloads meet specified progress and ordering rules
- Evidence: Concurrency test report
- Major dependencies: D05, D25
- Review: Compute architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D03.04 — Compute exceptions and recovery
- Applicability: Compute faults or interrupts exposed
- Owners: Compute architect; shared: Security, firmware
- Inputs: Fault model and recovery needs
- Outputs: Exception and recovery contract
- Acceptance: All specified exception classes produce expected state and recovery
- Evidence: Exception coverage matrix
- Major dependencies: D11, D22, D25
- Review: Compute architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D04.01 — On-chip memory macros
- Applicability: SRAM or ROM instantiated
- Owners: Memory architect; shared: IP, DFT
- Inputs: Capacity, ports, PVT, ECC
- Outputs: Macro and access contract
- Acceptance: Access timing and capacity match selected macro and required modes
- Evidence: Macro qualification and tests
- Major dependencies: D12, D14, D15
- Review: Memory architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D04.02 — Cache hierarchy
- Applicability: Caching present
- Owners: Memory architect; shared: Compute, interconnect
- Inputs: Workload, sharing, consistency
- Outputs: Capacity, line, associativity and policy contract
- Acceptance: Hit/miss, eviction and coherence scenarios match approved policy
- Evidence: Cache model comparison
- Major dependencies: D03, D05
- Review: Memory architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D04.03 — External DRAM and HBM
- Applicability: External DRAM or stacked memory present
- Owners: Memory architect; shared: Interface, package
- Inputs: Capacity, bandwidth, memory type
- Outputs: Controller, PHY and memory organization contract
- Acceptance: Training, refresh and sustained bandwidth meet bound configuration
- Evidence: Controller/PHY qualification report
- Major dependencies: D06, D07, D16
- Review: Memory architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D04.04 — Memory integrity and repair boundary
- Applicability: ECC, parity or redundancy required
- Owners: Memory architect; shared: DFT, reliability
- Inputs: Fault model, macro repair capability
- Outputs: Integrity and repair interface
- Acceptance: Specified correctable and detectable fault classes exercised
- Evidence: Fault injection and repair results
- Major dependencies: D12, D22
- Review: Memory architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D05.01 — Address spaces and translation
- Applicability: Addressed transactions present
- Owners: Interconnect architect; shared: HSI, security
- Inputs: Initiator views, regions, translation policy
- Outputs: Map and translation contract
- Acceptance: No unapproved overlaps; translations and permissions match defined views
- Evidence: Map audit and access tests
- Major dependencies: D11, D25
- Review: Interconnect architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D05.02 — Routing and flow control
- Applicability: Shared transaction transport
- Owners: Interconnect architect; shared: Compute, memory
- Inputs: Traffic, endpoints, capacity
- Outputs: Routing, arbitration and credit contract
- Acceptance: No prohibited loss or deadlock under stated assumptions; service bounds met
- Evidence: Formal and stress results
- Major dependencies: D03, D04
- Review: Interconnect architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D05.03 — Coherence and ordering
- Applicability: Shared coherent resources or ordering constraints
- Owners: Interconnect architect; shared: Compute, memory
- Inputs: Consistency model and agents
- Outputs: Coherence and ordering contract
- Acceptance: Required litmus tests and coherence invariants pass
- Evidence: Protocol verification results
- Major dependencies: D03, D04, D18
- Review: Interconnect architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D05.04 — QoS and performance
- Applicability: Shared bandwidth or latency targets
- Owners: Interconnect architect; shared: System, DV
- Inputs: Traffic envelopes, budgets
- Outputs: Service classes and performance contract
- Acceptance: Per-class latency and throughput meet defined load conditions
- Evidence: Performance workload report
- Major dependencies: D01, D21
- Review: Interconnect architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D06.01 — PCIe and CXL
- Applicability: Selected external protocol
- Owners: Interface architect; shared: HSI, IP, PHY
- Inputs: Role, version, lanes, traffic
- Outputs: Protocol and configuration contract
- Acceptance: Applicable protocol and interoperability tests pass for chosen profile
- Evidence: Protocol compliance evidence
- Major dependencies: D07, D14, D25
- Review: Interface architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D06.02 — UCIe and die-to-die links
- Applicability: Die-to-die link used
- Owners: Interface architect; shared: Package, IP
- Inputs: Die roles, package, protocol mapping
- Outputs: Link and adaptation contract
- Acceptance: Selected link modes, initialization and error handling meet agreed profile
- Evidence: Link integration tests
- Major dependencies: D14, D16
- Review: Interface architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D06.03 — Ethernet and other serial protocols
- Applicability: Network or serial link selected
- Owners: Interface architect; shared: AMS, DV
- Inputs: Rates, framing, roles
- Outputs: Protocol stack boundary
- Acceptance: Frame handling and error cases meet selected protocol profile
- Evidence: Protocol verification report
- Major dependencies: D07, D18
- Review: Interface architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D06.04 — PHY integration boundary
- Applicability: Separate PHY or hard transceiver
- Owners: Interface architect; shared: AMS, clock, package
- Inputs: Lane map, reference clocks, electrical profile
- Outputs: Controller/PHY interface contract
- Acceptance: Lane, polarity and clock/reset interface mappings reconcile
- Evidence: Interface conformance matrix
- Major dependencies: D07, D08, D16
- Review: Interface architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D07.01 — Data converters and analog signal path
- Applicability: Analog conversion present
- Owners: AMS lead; shared: System, DV
- Inputs: Signal range, resolution, bandwidth
- Outputs: Transfer, noise and linearity contract
- Acceptance: INL/DNL, noise or conversion accuracy meet applicable bound targets
- Evidence: Corner simulation report
- Major dependencies: D01, D18
- Review: AMS lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D07.02 — PLL and clock analog IP
- Applicability: PLL or analog clock generation used
- Owners: AMS lead; shared: Clock, technology
- Inputs: Reference, output modes, supply
- Outputs: PLL lock, jitter and operating contract
- Acceptance: Lock, jitter and frequency measured within vendor-qualified envelope
- Evidence: PLL characterization and model report
- Major dependencies: D08, D15
- Review: AMS lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D07.03 — SerDes analog front end
- Applicability: High-speed analog lanes present
- Owners: AMS lead; shared: Interface, SI
- Inputs: Channel, baud, modulation, supply
- Outputs: TX/RX equalization and electrical contract
- Acceptance: Eye/BER and electrical budgets satisfy selected profile
- Evidence: Channel simulation and qualification
- Major dependencies: D06, D21
- Review: AMS lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D07.04 — Analog references and regulators
- Applicability: Analog bias or on-chip regulator present
- Owners: AMS lead; shared: Power, technology
- Inputs: Load, noise, voltage, startup
- Outputs: Reference/regulator contract
- Acceptance: Load regulation, stability and startup meet bound conditions
- Evidence: SPICE corner results
- Major dependencies: D10, D15
- Review: AMS lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D08.01 — Clock sources and generated clocks
- Applicability: Clocked design
- Owners: Clock architect; shared: AMS, timing
- Inputs: Reference and operating modes
- Outputs: Clock tree logical definitions
- Acceptance: Each functional/test clock has defined source, frequency and relationship
- Evidence: Clock inventory and constraint check
- Major dependencies: D07, D21
- Review: Clock architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D08.02 — Clock control and switching
- Applicability: Gating, muxing or dynamic clocks used
- Owners: Clock architect; shared: Power, DV
- Inputs: Mode transitions, enables
- Outputs: Clock control protocol
- Acceptance: No forbidden pulse or clock transition in approved switch conditions
- Evidence: Clock assertions and timing checks
- Major dependencies: D10, D18
- Review: Clock architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D08.03 — CDC architecture
- Applicability: Asynchronous or unrelated clock domains
- Owners: Clock architect; shared: DV, implementation
- Inputs: Domain relationships and interfaces
- Outputs: Crossing and synchronization plan
- Acceptance: All crossings classified; no unapproved CDC violations
- Evidence: CDC analysis and waivers
- Major dependencies: D18, D19
- Review: Clock architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D08.04 — Clock distribution and test clocks
- Applicability: Physical clock implementation or scan
- Owners: Clock architect; shared: DFT, PD
- Inputs: Skew, insertion, test requirements
- Outputs: Clock distribution and test clock constraints
- Acceptance: Skew, pulse width and test clock checks satisfy mode budgets
- Evidence: CTS/STA reports
- Major dependencies: D12, D20
- Review: Clock architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D09.01 — Reset domains and release
- Applicability: Resettable state exists
- Owners: Reset/boot architect; shared: Clock, DV
- Inputs: Power states, clocks, reset causes
- Outputs: Reset assertion/release contract
- Acceptance: Reset sequence and RDC analysis have no unresolved unsafe crossings
- Evidence: RDC and reset tests
- Major dependencies: D08, D18
- Review: Reset/boot architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D09.02 — Boot and initialization
- Applicability: Boot or initialization sequence exists
- Owners: Reset/boot architect; shared: Security, firmware
- Inputs: ROM, configuration, power readiness
- Outputs: Boot state and handoff contract
- Acceptance: All approved boot paths reach correct state or defined recovery
- Evidence: Boot scenario results
- Major dependencies: D11, D25
- Review: Reset/boot architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D09.03 — Fault recovery and watchdog
- Applicability: Recovery required
- Owners: Reset/boot architect; shared: Safety, firmware
- Inputs: Fault sources, timeout and state policy
- Outputs: Recovery and reset scope
- Acceptance: Fault triggers recover within bound or reach safe state
- Evidence: Fault recovery tests
- Major dependencies: D22, D25
- Review: Reset/boot architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D09.04 — Power-on and test reset coordination
- Applicability: Power switching or test reset modes
- Owners: Reset/boot architect; shared: Power, DFT
- Inputs: Rail good, clock lock, test modes
- Outputs: Reset sequencing matrix
- Acceptance: Release occurs only under specified prerequisites in each mode
- Evidence: Sequence verification
- Major dependencies: D10, D12
- Review: Reset/boot architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D10.01 — Rails, voltage domains and states
- Applicability: Powered silicon
- Owners: Low-power architect; shared: Technology, clock
- Inputs: Supply limits, domain membership
- Outputs: Rail and power-state contract
- Acceptance: All legal states map to qualified rails and domain memberships
- Evidence: Power state audit
- Major dependencies: D08, D15
- Review: Low-power architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D10.02 — Isolation and level shifting
- Applicability: Crossings between switchable or unequal supplies
- Owners: Low-power architect; shared: PD, DV
- Inputs: Source/destination states, cell limits
- Outputs: Crossing protection contract
- Acceptance: Every applicable crossing has correct protection or justified exclusion
- Evidence: Static low-power checks
- Major dependencies: D18, D20
- Review: Low-power architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D10.03 — Retention and sequencing
- Applicability: State loss or power switching present
- Owners: Low-power architect; shared: Reset, firmware
- Inputs: State preservation and reset policy
- Outputs: Save/restore and sequence contract
- Acceptance: All legal transitions preserve required state and prevent unsafe access
- Evidence: Power-aware simulation
- Major dependencies: D09, D25
- Review: Low-power architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D10.04 — DVFS and power control
- Applicability: Dynamic voltage/frequency modes
- Owners: Low-power architect; shared: Clock, timing
- Inputs: Operating points, regulator and PLL limits
- Outputs: Transition and operating-point contract
- Acceptance: Transitions stay within qualified V/f envelope; deadlines met
- Evidence: Transition assertions and corner analysis
- Major dependencies: D08, D21
- Review: Low-power architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D11.01 — Root of trust and boot integrity
- Applicability: Security claims or authenticated boot
- Owners: Security architect; shared: Boot, firmware
- Inputs: Assets, threats, lifecycle
- Outputs: Trust and boot authentication contract
- Acceptance: Authorized images accepted and specified invalid cases rejected
- Evidence: Security test and threat trace
- Major dependencies: D09, D25
- Review: Security architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D11.02 — Access isolation and privilege
- Applicability: Protected resources or multiple trust levels
- Owners: Security architect; shared: Interconnect, HSI
- Inputs: Initiator identities, policy
- Outputs: Access control contract
- Acceptance: Every tested unauthorized access is blocked per policy
- Evidence: Permission matrix and negative tests
- Major dependencies: D05, D25
- Review: Security architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D11.03 — Keys, OTP and fuse lifecycle
- Applicability: Secrets or programmable fuses present
- Owners: Security architect; shared: DFT, technology
- Inputs: Lifecycle, map, programming permissions
- Outputs: OTP/key access and lock contract
- Acceptance: Programming and access limited to authorized state and regions
- Evidence: Lifecycle and lock tests
- Major dependencies: D12, D15
- Review: Security architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D11.04 — Crypto, entropy and debug security
- Applicability: Crypto, entropy or privileged debug required
- Owners: Security architect; shared: AMS, bring-up
- Inputs: Algorithm/profile, threat model
- Outputs: Crypto/entropy/debug controls
- Acceptance: Selected algorithm tests and applicable entropy/debug criteria pass
- Evidence: Known-answer and security qualification
- Major dependencies: D07, D26
- Review: Security architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D12.01 — Scan and compression
- Applicability: Scan test selected
- Owners: DFT lead; shared: Clock, PD
- Inputs: Fault targets, clocks, partitions
- Outputs: Scan and compression architecture
- Acceptance: Chain integrity and applicable coverage/test time meet targets
- Evidence: Scan DRC and ATPG reports
- Major dependencies: D08, D20
- Review: DFT lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D12.02 — Memory BIST and repair
- Applicability: Memory test or redundancy required
- Owners: DFT lead; shared: Memory, security
- Inputs: Macro test/repair ports and fault models
- Outputs: MBIST/BIRA/BISR contract
- Acceptance: Required memory fault and repair cases pass within configured resources
- Evidence: MBIST fault-injection results
- Major dependencies: D04, D11
- Review: DFT lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D12.03 — Test access and at-speed clocks
- Applicability: Embedded instruments or at-speed tests
- Owners: DFT lead; shared: Clock, I/O
- Inputs: Access modes, clock plan
- Outputs: TAP/IJTAG and OCC contract
- Acceptance: Instrument reachability and capture timing meet selected modes
- Evidence: Access tests and test STA
- Major dependencies: D08, D13
- Review: DFT lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D12.04 — Production test handoff
- Applicability: Manufacturing test deliverables in scope
- Owners: DFT lead; shared: Reliability, tapeout
- Inputs: ATE, coverage, test power limits
- Outputs: Pattern, binning and test interface contract
- Acceptance: Patterns and test time/power evaluated against agreed tester limits
- Evidence: Pattern validation and handoff review
- Major dependencies: D22, D23
- Review: DFT lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D13.01 — Pad cells and electrical I/O
- Applicability: External electrical pads present
- Owners: I/O lead; shared: Technology, package
- Inputs: Voltage, load, interface roles
- Outputs: Pad selection and electrical contract
- Acceptance: Pad operating range and drive satisfy interface requirements
- Evidence: Pad library qualification
- Major dependencies: D15, D16
- Review: I/O lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D13.02 — Pin and bump mapping
- Applicability: External terminals or die bumps
- Owners: I/O lead; shared: Package, HSI
- Inputs: Interface and package allocation
- Outputs: Pin/bump assignment and mux map
- Acceptance: Each signal and supply maps consistently without unapproved conflicts
- Evidence: Pin connectivity audit
- Major dependencies: D16, D25
- Review: I/O lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D13.03 — ESD and latch-up integration
- Applicability: External exposed terminals or qualified protection required
- Owners: I/O lead; shared: Reliability, PD
- Inputs: Stress targets, PDK pad rules
- Outputs: Protection path and pad-ring contract
- Acceptance: Required protection paths verified and qualification evidence bound
- Evidence: ESD/ERC reports and qualification plan
- Major dependencies: D20, D22
- Review: I/O lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D13.04 — I/O modes and isolation
- Applicability: Muxed, bidirectional or power-dependent I/O
- Owners: I/O lead; shared: Power, security
- Inputs: Mode, reset, voltage policies
- Outputs: I/O control and safe-state contract
- Acceptance: All legal transitions meet drive and safe-state requirements
- Evidence: I/O mode tests
- Major dependencies: D10, D11
- Review: I/O lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D14.01 — IP sourcing and licensing
- Applicability: Any reused or external IP
- Owners: IP lead; shared: Program, technology
- Inputs: Feature requirements, rights
- Outputs: Make/buy/reuse decision and license scope
- Acceptance: Every selected IP has approved version and permitted use
- Evidence: IP selection and rights register
- Major dependencies: D01, D15
- Review: IP lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D14.02 — Functional and interface qualification
- Applicability: IP integrated
- Owners: IP lead; shared: Subsystem, DV
- Inputs: Vendor spec, models and interfaces
- Outputs: IP integration contract
- Acceptance: Required features and interface assumptions mapped to evidence
- Evidence: IP qualification matrix
- Major dependencies: D02, D18
- Review: IP lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D14.03 — Physical and technology views
- Applicability: Hard IP or technology-bound soft IP
- Owners: IP lead; shared: Technology, PD
- Inputs: PDK, macro views, corners
- Outputs: Qualified view manifest
- Acceptance: Logical, timing and physical views match version and target process
- Evidence: View consistency audit
- Major dependencies: D15, D20
- Review: IP lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D14.04 — IP release and change control
- Applicability: Versioned IP used
- Owners: IP lead; shared: Governance, signoff
- Inputs: Errata, changes, support
- Outputs: Version/errata acceptance record
- Acceptance: All relevant errata dispositioned and revision dependencies tracked
- Evidence: Release and impact record
- Major dependencies: D23, D24
- Review: IP lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D15.01 — Process and PDK selection
- Applicability: Physical silicon target
- Owners: Technology lead; shared: Product, IP
- Inputs: Cost, PPA, foundry access
- Outputs: Process and PDK baseline
- Acceptance: Target process and permitted PDK revision explicitly bound
- Evidence: Authorized PDK manifest
- Major dependencies: D01, D14
- Review: Technology lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D15.02 — Libraries and operating corners
- Applicability: Technology-dependent implementation
- Owners: Technology lead; shared: Power, timing
- Inputs: Voltage, temperature, process options
- Outputs: Library and corner eligibility
- Acceptance: Each required mode has compatible qualified libraries/models
- Evidence: Corner coverage matrix
- Major dependencies: D10, D21
- Review: Technology lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D15.03 — Rules, decks and tool qualification
- Applicability: Physical signoff required
- Owners: Technology lead; shared: PD, signoff
- Inputs: Foundry rules and approved tools
- Outputs: Qualified rule/deck/tool matrix
- Acceptance: All required decks and versions available and authorized
- Evidence: Foundry/tool release manifest
- Major dependencies: D20, D23
- Review: Technology lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D15.04 — Device and macro constraints
- Applicability: Custom analog or foundation macros
- Owners: Technology lead; shared: AMS, memory
- Inputs: Device limits, macro offerings
- Outputs: Device/macro operating contract
- Acceptance: Selected devices/macros used within qualified operating envelope
- Evidence: Device/model qualification
- Major dependencies: D04, D07
- Review: Technology lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D16.01 — Die and chiplet partition
- Applicability: Multiple dies or partition tradeoffs
- Owners: Package architect; shared: System, IP
- Inputs: System partition and technology
- Outputs: Die allocation and boundary contract
- Acceptance: All cross-die functions and connections allocated
- Evidence: Die connectivity review
- Major dependencies: D02, D14
- Review: Package architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D16.02 — Package and interconnect geometry
- Applicability: Packaged product
- Owners: Package architect; shared: I/O, PD
- Inputs: Die dimensions, interfaces, assembly
- Outputs: Package stack and bump map
- Acceptance: Bump connectivity and physical clearances meet approved assembly rules
- Evidence: Package DRC and net reconciliation
- Major dependencies: D13, D20
- Review: Package architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D16.03 — Package electrical and thermal budgets
- Applicability: Package affects signal/power/thermal
- Owners: Package architect; shared: SI, reliability
- Inputs: Channel, current, heat loads
- Outputs: Electrical and thermal models
- Acceptance: Required channel, rail and junction metrics fit bound limits
- Evidence: Package co-analysis results
- Major dependencies: D21, D22
- Review: Package architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D16.04 — Multi-die test and delivery seam
- Applicability: Multiple dies or outsourced package
- Owners: Package architect; shared: DFT, signoff
- Inputs: Known-good-die and assembly flow
- Outputs: Test and handoff ownership
- Acceptance: Each assembly/test stage has defined evidence and responsible party
- Evidence: KGD and assembly handoff plan
- Major dependencies: D12, D23
- Review: Package architect and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D17.01 — Microarchitecture and state
- Applicability: New digital logic
- Owners: Design lead; shared: Architecture, DV
- Inputs: Scoped functional contracts
- Outputs: State, pipelines, queues and invariants
- Acceptance: All contract functions and corner cases allocated to design behaviors
- Evidence: Microarchitecture trace review
- Major dependencies: D02, D18
- Review: Design lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D17.02 — RTL implementation
- Applicability: Synthesizable new logic
- Owners: Design lead; shared: Synthesis, DV
- Inputs: Microarchitecture, coding rules
- Outputs: Versioned RTL and configuration
- Acceptance: Lint and elaboration meet agreed rules; required behavior verified
- Evidence: RTL checks and test results
- Major dependencies: D18, D19
- Review: Design lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D17.03 — Integration and configurable IP
- Applicability: Multiple RTL/IP units
- Owners: Design lead; shared: IP, PD
- Inputs: Interface/version contracts
- Outputs: Integrated hierarchy and configurations
- Acceptance: All declared configurations elaborate with compatible ports and parameters
- Evidence: Integration build matrix
- Major dependencies: D14, D20
- Review: Design lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D17.04 — Resource and error handling
- Applicability: Finite resources or defined faults
- Owners: Design lead; shared: DV, safety
- Inputs: Capacity, recovery contract
- Outputs: Resource bounds and error logic
- Acceptance: Bound and recovery invariants hold under defined stress
- Evidence: Assertions and formal results
- Major dependencies: D18, D22
- Review: Design lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D18.01 — Verification planning and traceability
- Applicability: Any design verification scope
- Owners: DV lead; shared: Architecture, signoff
- Inputs: Requirements, risks, configuration
- Outputs: Test/coverage plan
- Acceptance: Every applicable requirement mapped to a verification method or justified exclusion
- Evidence: Traceability audit
- Major dependencies: D02, D23
- Review: DV lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D18.02 — Simulation and formal
- Applicability: Behavioral properties in scope
- Owners: DV lead; shared: Design, AMS
- Inputs: RTL/models and acceptance criteria
- Outputs: Testbench, properties, results
- Acceptance: Specified tests and properties pass under recorded assumptions
- Evidence: Regression and formal reports
- Major dependencies: D07, D17
- Review: DV lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D18.03 — Coverage and closure
- Applicability: Coverage targets defined
- Owners: DV lead; shared: Design, signoff
- Inputs: Coverage model, tests, waivers
- Outputs: Coverage closure record
- Acceptance: Targets met per metric and exclusions accepted by authority
- Evidence: Coverage database and waiver review
- Major dependencies: D17, D23
- Review: DV lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D18.04 — Emulation and system validation
- Applicability: Emulation or HW/SW validation selected
- Owners: DV lead; shared: Firmware, bring-up
- Inputs: Workload, transactors, models
- Outputs: Emulation configurations and results
- Acceptance: Selected workloads and observable behaviors match acceptance contract
- Evidence: Emulation run evidence
- Major dependencies: D25, D26
- Review: DV lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D19.01 — Synthesis constraints
- Applicability: Digital synthesis in scope
- Owners: Synthesis lead; shared: Clock, power
- Inputs: RTL, clocks, power intent, libraries
- Outputs: SDC and synthesis setup
- Acceptance: All clocks and intended timing exceptions resolved; no unexplained unconstrained paths
- Evidence: Constraint audit
- Major dependencies: D08, D10
- Review: Synthesis lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D19.02 — Netlist generation and optimization
- Applicability: Synthesized logic required
- Owners: Synthesis lead; shared: Design, PD
- Inputs: Approved RTL and technology views
- Outputs: Mapped netlist and QoR
- Acceptance: Netlist meets scoped area/timing objectives or approved exceptions
- Evidence: Synthesis reports
- Major dependencies: D17, D20
- Review: Synthesis lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D19.03 — Equivalence and transformation checks
- Applicability: Logic transformations applied
- Owners: Synthesis lead; shared: DV, signoff
- Inputs: Source and transformed design
- Outputs: Equivalence proof scope
- Acceptance: All required equivalence partitions proven or formally dispositioned
- Evidence: LEC report
- Major dependencies: D18, D23
- Review: Synthesis lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D19.04 — Test and low-power synthesis integration
- Applicability: Scan or UPF transformations used
- Owners: Synthesis lead; shared: DFT, power
- Inputs: DFT and power contracts
- Outputs: Insertion-compatible constraints/netlist
- Acceptance: Inserted structures and mode constraints match intended contract
- Evidence: Insertion and equivalence checks
- Major dependencies: D10, D12
- Review: Synthesis lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D20.01 — Floorplan and power grid
- Applicability: Physical design in scope
- Owners: PD lead; shared: Package, power
- Inputs: Macros, die, rails, budgets
- Outputs: Floorplan and PDN
- Acceptance: Placement regions, utilization and grid feasibility meet bound constraints
- Evidence: Floorplan/PDN analysis
- Major dependencies: D10, D16
- Review: PD lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D20.02 — Placement and clock tree
- Applicability: Standard-cell physical implementation
- Owners: PD lead; shared: Clock, timing
- Inputs: Netlist, clock requirements
- Outputs: Placed and clocked database
- Acceptance: Congestion, skew and placement checks meet agreed limits
- Evidence: Placement and CTS reports
- Major dependencies: D08, D21
- Review: PD lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D20.03 — Routing and extraction
- Applicability: Physical routing required
- Owners: PD lead; shared: Technology, timing
- Inputs: Placed design and routing rules
- Outputs: Routed database and parasitics
- Acceptance: Routing connectivity and extraction completeness verified
- Evidence: Route and extraction reports
- Major dependencies: D15, D21
- Review: PD lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D20.04 — Physical verification and ECO
- Applicability: Physical release or ECO required
- Owners: PD lead; shared: Technology, signoff
- Inputs: Layout, decks, change list
- Outputs: DRC/LVS/ERC and ECO record
- Acceptance: Required checks clean or authorized waivers; ECO equivalence assessed
- Evidence: Physical verification reports
- Major dependencies: D15, D23
- Review: PD lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D21.01 — Timing and MMMC
- Applicability: Timed digital/AMS interfaces
- Owners: Signoff analysis lead; shared: Clock, synthesis
- Inputs: Modes, corners, SDC, parasitics
- Outputs: STA scenario and closure report
- Acceptance: All required setup/hold and other timing checks meet scenario limits
- Evidence: STA and exception review
- Major dependencies: D08, D19
- Review: Signoff analysis lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D21.02 — Power estimation and integrity
- Applicability: Power or current limits apply
- Owners: Signoff analysis lead; shared: Power, PD
- Inputs: Activity, rails, grid, models
- Outputs: Power/IR/EM analysis
- Acceptance: Power, droop and current density within qualified mode limits
- Evidence: Power and integrity reports
- Major dependencies: D10, D20
- Review: Signoff analysis lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D21.03 — Signal integrity and channel analysis
- Applicability: Sensitive/high-speed nets present
- Owners: Signoff analysis lead; shared: AMS, package
- Inputs: Channel models, aggressors, electrical budgets
- Outputs: SI and channel assessment
- Acceptance: Eye, jitter, noise or crosstalk metrics within allocated limits
- Evidence: SI simulation and extraction
- Major dependencies: D07, D16
- Review: Signoff analysis lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D21.04 — Thermal and coupled analysis
- Applicability: Thermal limits or coupling material
- Owners: Signoff analysis lead; shared: Package, reliability
- Inputs: Power maps, cooling, package
- Outputs: Thermal and derating model
- Acceptance: Junction temperatures and derated operating points meet mission limits
- Evidence: Thermal report
- Major dependencies: D16, D22
- Review: Signoff analysis lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D22.01 — Device aging and robustness
- Applicability: Lifetime or device stress requirements
- Owners: Reliability/safety lead; shared: Technology, timing
- Inputs: Mission, foundry models
- Outputs: Aging/EM/TDDB and robustness plan
- Acceptance: Applicable lifetime and stress limits met using qualified models
- Evidence: Reliability analysis
- Major dependencies: D15, D21
- Review: Reliability/safety lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D22.02 — Functional safety and fault tolerance
- Applicability: Safety claim or fault tolerance required
- Owners: Reliability/safety lead; shared: System, DV
- Inputs: Hazards, fault model, applicable standards
- Outputs: Safety mechanisms and assurance plan
- Acceptance: Safety metrics and fault response meet allocated safety requirements
- Evidence: Fault analysis and independent assessment
- Major dependencies: D01, D18
- Review: Reliability/safety lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D22.03 — Manufacturability and yield
- Applicability: Manufacturing target or yield constraints
- Owners: Reliability/safety lead; shared: DFT, PD
- Inputs: Foundry DFM rules, redundancy
- Outputs: DFM and yield improvement plan
- Acceptance: Required DFM checks and yield-related deliverables meet agreed scope
- Evidence: DFM reports and test strategy
- Major dependencies: D12, D20
- Review: Reliability/safety lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D22.04 — Environmental and package reliability
- Applicability: Package/environment qualification required
- Owners: Reliability/safety lead; shared: Package, I/O
- Inputs: Mission, package and exposure
- Outputs: Qualification and stress plan
- Acceptance: Required pre-silicon assessments complete; post-silicon tests explicitly pending
- Evidence: Stress analysis and qualification plan
- Major dependencies: D13, D16
- Review: Reliability/safety lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D23.01 — Signoff aggregation and waivers
- Applicability: Tapeout delivery in scope
- Owners: Tapeout authority; shared: All signoff owners, governance
- Inputs: Required checks and results
- Outputs: Signoff matrix and waiver register
- Acceptance: Every applicable release check accepted or authorized exception
- Evidence: Signed release checklist
- Major dependencies: D21, D22, D24
- Review: Tapeout authority and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D23.02 — Layout release and data integrity
- Applicability: GDS/OASIS deliverable
- Owners: Tapeout authority; shared: PD, technology
- Inputs: Final layout and foundry rules
- Outputs: Release archive and manifest
- Acceptance: Released layout version/hash matches accepted checks and required format
- Evidence: Release manifest and validation
- Major dependencies: D15, D20
- Review: Tapeout authority and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D23.03 — Manufacturing handoff
- Applicability: Foundry submission in scope
- Owners: Tapeout authority; shared: Program, technology
- Inputs: Release data and handoff terms
- Outputs: Foundry/customer handoff package
- Acceptance: Required handoff files present and recipient acceptance recorded
- Evidence: Submission receipt or handoff record
- Major dependencies: D01, D15
- Review: Tapeout authority and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D23.04 — Post-release change control
- Applicability: Release changes proposed
- Owners: Tapeout authority; shared: Governance, PD
- Inputs: Change request and prior release
- Outputs: Re-release and impact plan
- Acceptance: Affected signoff evidence rerun or justified; version trace retained
- Evidence: ECO and re-release approval
- Major dependencies: D20, D24
- Review: Tapeout authority and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D24.01 — Authority and scope governance
- Applicability: Any engagement
- Owners: Engineering authority; shared: Customer, discipline leads
- Inputs: Roles, scope, decision policy
- Outputs: Responsibility and authority matrix
- Acceptance: Every approval has identified authorized role and scope
- Evidence: Authority register
- Major dependencies: D01, D23
- Review: Engineering authority and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D24.02 — Version and provenance management
- Applicability: Versioned artifacts
- Owners: Engineering authority; shared: IP, all owners
- Inputs: Source versions and artifact identities
- Outputs: Traceable baseline and change record
- Acceptance: All accepted artifacts trace to immutable source/version
- Evidence: Manifest and provenance audit
- Major dependencies: D14, D23
- Review: Engineering authority and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D24.03 — Change impact and requalification
- Applicability: Change to accepted inputs
- Owners: Engineering authority; shared: Affected owners
- Inputs: Dependency graph, changed facts
- Outputs: Impact and requalification plan
- Acceptance: All known affected evidence invalidated or justified unchanged
- Evidence: Impact and closure records
- Major dependencies: D02, D23
- Review: Engineering authority and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D24.04 — Activity authorization and escalation
- Applicability: Engineering activity requested
- Owners: Engineering authority; shared: Activity and acceptance owners
- Inputs: Scope, prerequisites, exceptions
- Outputs: Authorization and issue register
- Acceptance: No activity promoted without scoped prerequisites and authorized decision
- Evidence: Governor decision history
- Major dependencies: D17, D18, D20
- Review: Engineering authority and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D25.01 — Registers and address-map handoff
- Applicability: Software-visible resources
- Owners: HSI lead; shared: Interconnect, DV
- Inputs: Map, CSR behavior, ownership
- Outputs: Register spec and generated views
- Acceptance: Addresses, access effects and reset values match RTL/software views
- Evidence: CSR consistency and tests
- Major dependencies: D05, D18
- Review: HSI lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D25.02 — Interrupts and firmware ABI
- Applicability: Software interacts with hardware events
- Owners: HSI lead; shared: Compute, security
- Inputs: Event IDs, privilege, calling contract
- Outputs: Interrupt and ABI specification
- Acceptance: All specified events and API behaviors observed with correct privilege
- Evidence: HW/SW integration tests
- Major dependencies: D03, D11
- Review: HSI lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D25.03 — Boot ROM and firmware handoff
- Applicability: Boot firmware present
- Owners: HSI lead; shared: Boot, security
- Inputs: Boot sequence, memory, security
- Outputs: ROM and handoff contract
- Acceptance: Required boot handoff and failure paths verified against approved ABI
- Evidence: Boot integration evidence
- Major dependencies: D09, D11
- Review: HSI lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D25.04 — Software-visible power and debug
- Applicability: Software controls modes or debug
- Owners: HSI lead; shared: Power, bring-up
- Inputs: Power states, access policies
- Outputs: Control/status interface
- Acceptance: Legal requests complete or fail as specified; unauthorized operations blocked
- Evidence: Firmware-mode tests
- Major dependencies: D10, D26
- Review: HSI lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D26.01 — Pre-silicon observability architecture
- Applicability: Bring-up/debug needs influence design
- Owners: Bring-up lead; shared: Security, I/O
- Inputs: Observability goals and security
- Outputs: Trace, monitor and debug hook plan
- Acceptance: Required signals/events observable in approved lifecycle modes
- Evidence: Pre-silicon debug tests
- Major dependencies: D11, D13
- Review: Bring-up lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D26.02 — Bring-up and characterization planning
- Applicability: Silicon validation planned by any party
- Owners: Bring-up lead; shared: DFT, reliability
- Inputs: Mission, package, test access
- Outputs: Bring-up plan and instrument needs
- Acceptance: Planned measurements map to accessible hooks and named downstream owner
- Evidence: Readiness review
- Major dependencies: D12, D22
- Review: Bring-up lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D26.03 — Lab and board interface assumptions
- Applicability: External lab/board interfaces affect design
- Owners: Bring-up lead; shared: Package, I/O
- Inputs: Board power, clocks, connectors
- Outputs: Board/lab boundary contract
- Acceptance: Required external assumptions and pin access documented and reconciled
- Evidence: Interface readiness matrix
- Major dependencies: D13, D16
- Review: Bring-up lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

### D26.04 — Post-silicon evidence boundary
- Applicability: Post-silicon work contracted or downstream
- Owners: Bring-up lead; shared: Customer, governance
- Inputs: Release design and validation plan
- Outputs: Evidence handoff and issue loop
- Acceptance: Pre-silicon release does not imply actual lab results; downstream ownership explicit
- Evidence: Handoff and pending-evidence register
- Major dependencies: D23, D24
- Review: Bring-up lead and listed shared owners: confirm applicability, numerical limits, authorized sources and evidence scope; no acceptance granted

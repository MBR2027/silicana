# SEC-001 — Research draft, 2026-12-05

Not approved; no implementation authority. Proposed obligations are not normative standards clauses.

| id | name | classification | owner | inputs | entities |
|---|---|---|---|---|---|
| D01 | Product definition and system requirements | Governance/enabling | Product architect | Use cases, customer scope, PPA/cost targets | Product, workload, operating envelope |
| D02 | System architecture and partitioning | Horizontal | SoC architect | Product targets, IP options | Subsystems, interfaces, budgets |
| D03 | Compute and processing | Vertical | Compute architect | Workloads, ISA, performance | CPU, GPU, NPU, DSP, accelerators |
| D04 | Memory architecture and hierarchy | Vertical | Memory architect | Capacity, workload, reliability | SRAM, ROM, cache, DDR, HBM, controllers, PHY |
| D05 | Interconnect, coherency and address management | Vertical | Interconnect architect | Traffic, memory views, security | NoC, AXI/CHI, address spaces, MMU/IOMMU |
| D06 | Interfaces and communication protocols | Vertical | Interface architect | External connectivity, protocol choices | PCIe, UCIe, CXL, Ethernet, SerDes, PHY |
| D07 | Analog, mixed-signal and RF | Vertical | AMS lead | Signal ranges, noise, process models | ADC, DAC, PLL, LDO, RF, references |
| D08 | Clock generation and distribution | Horizontal | Clock architect | Frequency targets, references, modes | PLL, DLL, mux, divider, gate, clock domain |
| D09 | Reset, boot and initialization | Horizontal | Reset/boot architect | Power states, firmware, clocks | Reset domains, POR, watchdog, sequencer |
| D10 | Power architecture and management | Horizontal | Low-power architect | Voltage libraries, modes, power targets | Rails, voltage domains, power islands, switches, isolation, retention |
| D11 | Security and hardware trust | Horizontal | Security architect | Threat model, lifecycle, assets | Root of trust, eFuse, OTP, crypto, firewall, TRNG |
| D12 | DFT and production test | Horizontal | DFT lead | Yield/test goals, memory inventory, clocks | Scan, compression, ATPG, MBIST, BISR, TAP, IJTAG, OCC |
| D13 | I/O, pads, pins and ESD | Horizontal | I/O lead | Board interface, voltage, package | Pads, pins, bump, ESD clamps, mux |
| D14 | IP selection, procurement and qualification | Governance/enabling | IP lead | Architecture, PDK, sourcing options | IP instance, version, license, models |
| D15 | Technology, foundry and PDK | Governance/enabling | Technology lead | Cost, performance, foundry options | PDK, libraries, corners, decks, devices |
| D16 | Die, chiplet and package architecture | Horizontal | Package architect | Die partition, thermal, bandwidth | Die, chiplet, interposer, substrate, bumps |
| D17 | Microarchitecture and RTL | Lifecycle | Design lead | Accepted scoped contracts, IP interfaces | State machines, pipelines, RTL modules |
| D18 | Design verification and emulation | Lifecycle | DV lead | Requirements, models, risk | Testbench, assertions, coverage, emulator |
| D19 | Synthesis and implementation constraints | Lifecycle | Synthesis lead | RTL, clocks, libraries, UPF | Netlist, SDC, exceptions |
| D20 | Physical design and integration | Lifecycle | PD lead | Netlist, macros, package, constraints | Floorplan, PDN, placement, CTS, routing |
| D21 | Timing, power and signal integrity | Horizontal | Signoff analysis lead | PVT, activity, extraction, channel models | Timing paths, power budgets, parasitics |
| D22 | Reliability, safety and manufacturability | Horizontal | Reliability/safety lead | Mission profile, application, foundry limits | Failure modes, safety mechanisms, aging |
| D23 | Signoff and tapeout | Lifecycle | Tapeout authority | Approved design, foundry release rules | GDS/OASIS, reports, waivers, manifest |
| D24 | Engineering governance and change management | Governance/enabling | Engineering authority | Scope, owners, versions | Decisions, evidence, dependencies, gates |
| D25 | Firmware and hardware-software interface contracts | Horizontal | HSI lead | Boot requirements, register ownership | CSR, interrupts, memory map, ROM, firmware ABI |
| D26 | Silicon bring-up, characterization and post-silicon observability | Lifecycle | Bring-up lead | Debug, package, security, test | Trace, monitors, debug ports, characterization hooks |

## Domain contract index
### D01 Product definition and system requirements
1. Inputs: Use cases, customer scope, PPA/cost targets
2. Entities: Product, workload, operating envelope
3. Obligations: OBL-01-01, OBL-01-02, OBL-01-03
4. Dependencies: DEP-001, DEP-002
5. Owner: Product architect
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-01; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.

### D02 System architecture and partitioning
1. Inputs: Product targets, IP options
2. Entities: Subsystems, interfaces, budgets
3. Obligations: OBL-02-01, OBL-02-02, OBL-02-03
4. Dependencies: DEP-001, DEP-003, DEP-004
5. Owner: SoC architect
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-02; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.

### D03 Compute and processing
1. Inputs: Workloads, ISA, performance
2. Entities: CPU, GPU, NPU, DSP, accelerators
3. Obligations: OBL-03-01, OBL-03-02, OBL-03-03
4. Dependencies: DEP-003, DEP-005
5. Owner: Compute architect
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-03; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.

### D04 Memory architecture and hierarchy
1. Inputs: Capacity, workload, reliability
2. Entities: SRAM, ROM, cache, DDR, HBM, controllers, PHY
3. Obligations: OBL-04-01, OBL-04-02, OBL-04-03, OBL-04-04
4. Dependencies: DEP-004, DEP-006, DEP-013
5. Owner: Memory architect
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-04; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.

### D05 Interconnect, coherency and address management
1. Inputs: Traffic, memory views, security
2. Entities: NoC, AXI/CHI, address spaces, MMU/IOMMU
3. Obligations: OBL-05-01, OBL-05-02, OBL-05-03
4. Dependencies: DEP-005, DEP-006, DEP-007
5. Owner: Interconnect architect
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-05; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.

### D06 Interfaces and communication protocols
1. Inputs: External connectivity, protocol choices
2. Entities: PCIe, UCIe, CXL, Ethernet, SerDes, PHY
3. Obligations: OBL-06-01, OBL-06-02, OBL-06-03
4. Dependencies: DEP-024, DEP-025
5. Owner: Interface architect
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-06; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.

### D07 Analog, mixed-signal and RF
1. Inputs: Signal ranges, noise, process models
2. Entities: ADC, DAC, PLL, LDO, RF, references
3. Obligations: OBL-07-01, OBL-07-02, OBL-07-03
4. Dependencies: DEP-048, DEP-049
5. Owner: AMS lead
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-07; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.

### D08 Clock generation and distribution
1. Inputs: Frequency targets, references, modes
2. Entities: PLL, DLL, mux, divider, gate, clock domain
3. Obligations: OBL-08-01, OBL-08-02, OBL-08-03
4. Dependencies: DEP-014, DEP-015, DEP-016, DEP-023, DEP-024
5. Owner: Clock architect
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-08; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.

### D09 Reset, boot and initialization
1. Inputs: Power states, firmware, clocks
2. Entities: Reset domains, POR, watchdog, sequencer
3. Obligations: OBL-09-01, OBL-09-02, OBL-09-03
4. Dependencies: DEP-009, DEP-010, DEP-017
5. Owner: Reset/boot architect
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-09; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.

### D10 Power architecture and management
1. Inputs: Voltage libraries, modes, power targets
2. Entities: Rails, voltage domains, power islands, switches, isolation, retention
3. Obligations: OBL-10-01, OBL-10-02, OBL-10-03, OBL-10-04
4. Dependencies: DEP-018, DEP-020, DEP-021, DEP-022, DEP-023
5. Owner: Low-power architect
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-10; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.

### D11 Security and hardware trust
1. Inputs: Threat model, lifecycle, assets
2. Entities: Root of trust, eFuse, OTP, crypto, firewall, TRNG
3. Obligations: OBL-11-01, OBL-11-02, OBL-11-03, OBL-11-04
4. Dependencies: DEP-010, DEP-011, DEP-012, DEP-046
5. Owner: Security architect
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-11; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.

### D12 DFT and production test
1. Inputs: Yield/test goals, memory inventory, clocks
2. Entities: Scan, compression, ATPG, MBIST, BISR, TAP, IJTAG, OCC
3. Obligations: OBL-12-01, OBL-12-02, OBL-12-03, OBL-12-04
4. Dependencies: DEP-011, DEP-012, DEP-013, DEP-014, DEP-041
5. Owner: DFT lead
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-12; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.

### D13 I/O, pads, pins and ESD
1. Inputs: Board interface, voltage, package
2. Entities: Pads, pins, bump, ESD clamps, mux
3. Obligations: OBL-13-01, OBL-13-02, OBL-13-03
4. Dependencies: DEP-020, DEP-027, DEP-028, DEP-029, DEP-045
5. Owner: I/O lead
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-13; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.

### D14 IP selection, procurement and qualification
1. Inputs: Architecture, PDK, sourcing options
2. Entities: IP instance, version, license, models
3. Obligations: OBL-14-01, OBL-14-02, OBL-14-03
4. Dependencies: DEP-002, DEP-031, DEP-032
5. Owner: IP lead
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-14; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.

### D15 Technology, foundry and PDK
1. Inputs: Cost, performance, foundry options
2. Entities: PDK, libraries, corners, decks, devices
3. Obligations: OBL-15-01, OBL-15-02, OBL-15-03
4. Dependencies: DEP-018, DEP-019, DEP-028, DEP-033
5. Owner: Technology lead
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-15; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.

### D16 Die, chiplet and package architecture
1. Inputs: Die partition, thermal, bandwidth
2. Entities: Die, chiplet, interposer, substrate, bumps
3. Obligations: OBL-16-01, OBL-16-02, OBL-16-03
4. Dependencies: DEP-025, DEP-026, DEP-027, DEP-030
5. Owner: Package architect
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-16; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.

### D17 Microarchitecture and RTL
1. Inputs: Accepted scoped contracts, IP interfaces
2. Entities: State machines, pipelines, RTL modules
3. Obligations: OBL-17-01, OBL-17-02, OBL-17-03
4. Dependencies: DEP-008, DEP-031, DEP-034, DEP-035, DEP-048
5. Owner: Design lead
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-17; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.

### D18 Design verification and emulation
1. Inputs: Requirements, models, risk
2. Entities: Testbench, assertions, coverage, emulator
3. Obligations: OBL-18-01, OBL-18-02, OBL-18-03
4. Dependencies: DEP-016, DEP-017, DEP-035, DEP-040, DEP-047, DEP-049
5. Owner: DV lead
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-18; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.

### D19 Synthesis and implementation constraints
1. Inputs: RTL, clocks, libraries, UPF
2. Entities: Netlist, SDC, exceptions
3. Obligations: OBL-19-01, OBL-19-02, OBL-19-03
4. Dependencies: DEP-015, DEP-021, DEP-033, DEP-034, DEP-036
5. Owner: Synthesis lead
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-19; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.

### D20 Physical design and integration
1. Inputs: Netlist, macros, package, constraints
2. Entities: Floorplan, PDN, placement, CTS, routing
3. Obligations: OBL-20-01, OBL-20-02, OBL-20-03
4. Dependencies: DEP-022, DEP-032, DEP-036, DEP-037, DEP-038, DEP-039, DEP-042
5. Owner: PD lead
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-20; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.

### D21 Timing, power and signal integrity
1. Inputs: PVT, activity, extraction, channel models
2. Entities: Timing paths, power budgets, parasitics
3. Obligations: OBL-21-01, OBL-21-02, OBL-21-03
4. Dependencies: DEP-019, DEP-026, DEP-037, DEP-038, DEP-039, DEP-043
5. Owner: Signoff analysis lead
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-21; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.

### D22 Reliability, safety and manufacturability
1. Inputs: Mission profile, application, foundry limits
2. Entities: Failure modes, safety mechanisms, aging
3. Obligations: OBL-22-01, OBL-22-02, OBL-22-03
4. Dependencies: DEP-029, DEP-030, DEP-044
5. Owner: Reliability/safety lead
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-22; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.

### D23 Signoff and tapeout
1. Inputs: Approved design, foundry release rules
2. Entities: GDS/OASIS, reports, waivers, manifest
3. Obligations: OBL-23-01, OBL-23-02, OBL-23-03
4. Dependencies: DEP-040, DEP-041, DEP-042, DEP-043, DEP-044, DEP-050, DEP-051
5. Owner: Tapeout authority
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-23; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.

### D24 Engineering governance and change management
1. Inputs: Scope, owners, versions
2. Entities: Decisions, evidence, dependencies, gates
3. Obligations: OBL-24-01, OBL-24-02, OBL-24-03
4. Dependencies: DEP-050
5. Owner: Engineering authority
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-24; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.

### D25 Firmware and hardware-software interface contracts
1. Inputs: Boot requirements, register ownership
2. Entities: CSR, interrupts, memory map, ROM, firmware ABI
3. Obligations: OBL-25-01, OBL-25-02, OBL-25-03
4. Dependencies: DEP-007, DEP-008, DEP-009
5. Owner: HSI lead
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-25; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.

### D26 Silicon bring-up, characterization and post-silicon observability
1. Inputs: Debug, package, security, test
2. Entities: Trace, monitors, debug ports, characterization hooks
3. Obligations: OBL-26-01, OBL-26-02, OBL-26-03
4. Dependencies: DEP-045, DEP-046, DEP-047, DEP-051
5. Owner: Bring-up lead
6. Deliverables: see obligation inventory.
7. Evidence: see obligation inventory.
8. Gate: GATE-26; scoped input maturity and approved authority for entry, applicable accepted obligations and evidence for exit.


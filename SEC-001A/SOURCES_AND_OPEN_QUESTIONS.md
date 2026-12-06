# SEC-001A — Revision 1 research draft

2026-12-05. Research only; no implementation authority or engineering acceptance. All limits remain to be bound by authorized sources.

## Source handling
Revision 0 source catalogue is preserved in revision0/SEC_001_RESEARCH_SOURCES.md. The following public pages were checked during revision 1; they are contextual support, not clause-level compliance evidence. Other inherited references were not independently reverified.

- S03 Arm AMBA overview: https://www.arm.com/architecture/system-architectures/amba — coherent interconnect scope (P01).
- S02 IEEE 1801-2024 overview: https://standards.ieee.org/ieee/1801/7466/ — power intent, isolation, level shifting and retention (P02).
- S07 Siemens MemoryBIST: https://www.siemens.com/en-us/products/ic/tessent/test/memorybist/ — memory test and repair (P03).
- S18 OpenROAD IR analysis: https://openroad.readthedocs.io/en/latest/main/openroad/psm/README.html — example static rail analysis, not foundry certification (P02).
- S19 Siemens fusebox interface overview: https://blogs.sw.siemens.com/eda-support/2024/05/14/the-roles-of-fusebox-and-its-interface-as-part-of-tessent-memory-bist-repair-solution/ — repair/fusebox seam (P03).
- S15 PCI-SIG public catalogue: https://pcisig.com/specifications — identifies separate PHY and protocol testing; explicit commercial AI usage restrictions require prior written consent for specification content. No licensed specification content ingested or modeled here (P04).
- S11 IBIS catalogue (inherited): https://www.ibis.org/specs/ — channel modeling context, not reverified.
- S20 PCI-SIG public compliance overview: https://pcisig.com/taxonomy/term/302 — compliance test categories only (P04).

## Open questions for specialist review
- AMS/RF: modeling fidelity, noise/linearity budgets, analog signoff and ownership.
- Memory: exact DDR/HBM standards, licensed controller/PHY specs, training/refresh and packaging constraints.
- Safety/reliability: application-specific standards, independence, mission profiles, actual qualification boundaries.
- Foundry: confidential PDK and tool/deck eligibility, device limits, ESD, DFM and release requirements.
- Package/board: model exchange, reference planes, ownership, known-good-die and assembly tests.
- IP: rights, export controls, qualified views and vendor acceptance; no commercial use of restricted material without permission.
- Firmware and post-silicon: explicit contracted vs downstream responsibilities.
- SEC-002 questions (not resolved): composition of shared obligations, authority vs evidence, scope-specific gates, provenance and dependency changes.

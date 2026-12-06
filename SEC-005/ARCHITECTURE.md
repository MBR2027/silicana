# REF-SOC-01 — single synthetic candidate

Purpose: W01/CP01 fixture only. Two coherent compute agents with private caches access shared SRAM and one HBM stack via a coherent fabric. PCIe host transactions enter through a controlled noncoherent port. Root of trust receives eFuse boot configuration; SRAM repair consumes fuse repair data. PLL and power controller coordinate reset and DVFS. Core, always-on and IO domains are distinct logical regions; their actual voltages, crossing requirements and physical mapping remain unqualified. Foundation cells serve crossings; logic die and one HBM stack share an externally designed advanced package/interposer. Interface entries are logical producer/consumer relationships (request/response labels include return traffic), not wiring or signoff contracts.

| Scope | Realization | Owner role |
|---|---|---|
| CPU | REUSE | owner-compute |
| FAB | NEW | owner-interconnect |
| SRAM | REUSE | owner-memory |
| EFUSE | NEW | owner-security |
| SEC | NEW | owner-security |
| PLL | VENDOR | owner-clock |
| PWR | NEW | owner-power |
| CELLS | FOUNDRY | owner-technology |
| PCIE | VENDOR | owner-io |
| HBM | VENDOR | owner-memory |
| STACK | VENDOR | owner-memory |
| PKG | EXTERNAL | owner-package |

The topology and counts are synthetic fixture choices, not customer-approved performance or supplier commitments. All 25 technology parameters are unbound (see JSON for exact inventory); no qualified PDK, IP, package or tool sources supplied. Product-level residual OB-SOC requires independent composition; no allocation is evidence.

The JSON is a fixture interchange subset aligned to SEC-002 record names, with local draft annotations and explicit unresolved rule, profile, field and context placeholders. It is not a complete instance of the abstract field grammar or a Core v1.0 SDS document. No executable schema exists for this target grammar. W01 may test structural maturity transitions only via synthetic test authority; it must not infer functional qualification or review of unresolved hardware requirements. Waivability UNKNOWN blocks waiver; no waiver is authorized. Mode-specific applicability, registered rule evaluation, qualification, production leases, requalification and release remain blocked until subsequent workstreams. No new metamodel types or taxonomy changes.

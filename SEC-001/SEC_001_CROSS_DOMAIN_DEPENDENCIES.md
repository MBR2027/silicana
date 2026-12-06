# SEC-001 — Research draft, 2026-12-05

Not approved; no implementation authority. Proposed obligations are not normative standards clauses.

| id | producer_obligation | consumer_obligation | exchange | artifact | required_maturity |
|---|---|---|---|---|---|
| DEP-001 | OBL-01-01 | OBL-02-01 | workload and product budgets | ART-01-01 | Architecture contract |
| DEP-002 | OBL-01-02 | OBL-14-01 | commercial scope and sourcing authority | ART-01-02 | Architecture contract |
| DEP-003 | OBL-02-01 | OBL-03-01 | compute allocation | ART-02-01 | Architecture contract |
| DEP-004 | OBL-02-01 | OBL-04-01 | memory capacity allocation | ART-02-01 | Architecture contract |
| DEP-005 | OBL-03-01 | OBL-05-02 | transaction and progress semantics | ART-03-01 | Architecture contract |
| DEP-006 | OBL-04-02 | OBL-05-02 | cache coherence and ordering policy | ART-04-02 | Architecture contract |
| DEP-007 | OBL-05-01 | OBL-25-02 | initiator address views and ownership | ART-05-01 | Architecture contract |
| DEP-008 | OBL-25-01 | OBL-17-02 | register semantics and side effects | ART-25-01 | Scoped design entry/review |
| DEP-009 | OBL-25-03 | OBL-09-02 | firmware handoff and boot error behavior | ART-25-03 | Architecture contract |
| DEP-010 | OBL-09-02 | OBL-11-02 | boot trust and recovery requirements | ART-09-02 | Architecture contract |
| DEP-011 | OBL-11-03 | OBL-12-01 | test/debug lifecycle permissions | ART-11-03 | Architecture contract |
| DEP-012 | OBL-12-03 | OBL-11-03 | repair fuse programming and locking needs | ART-12-03 | Architecture contract |
| DEP-013 | OBL-04-04 | OBL-12-03 | memory test and repair interfaces | ART-04-04 | Architecture contract |
| DEP-014 | OBL-12-04 | OBL-08-02 | test clock and operating modes | ART-12-04 | Architecture contract |
| DEP-015 | OBL-08-01 | OBL-19-01 | clock definitions and relationships | ART-08-01 | Synthesis entry / closure |
| DEP-016 | OBL-08-03 | OBL-18-02 | CDC and clock exception intent | ART-08-03 | Verification planning / scoped closure |
| DEP-017 | OBL-09-01 | OBL-18-02 | reset and RDC scenarios | ART-09-01 | Verification planning / scoped closure |
| DEP-018 | OBL-10-01 | OBL-15-02 | voltage modes requiring qualified corners | ART-10-01 | Architecture contract |
| DEP-019 | OBL-15-02 | OBL-21-01 | qualified timing and variation models | ART-15-02 | Analysis planning / signoff |
| DEP-020 | OBL-10-01 | OBL-13-01 | I/O supply compatibility | ART-10-01 | Architecture contract |
| DEP-021 | OBL-10-02 | OBL-19-03 | isolation retention level-shift intent | ART-10-02 | Synthesis entry / closure |
| DEP-022 | OBL-10-04 | OBL-20-02 | power intent and supply network requirements | ART-10-04 | Physical implementation entry / closure |
| DEP-023 | OBL-10-03 | OBL-08-02 | DVFS clock transition envelope | ART-10-03 | Architecture contract |
| DEP-024 | OBL-06-03 | OBL-08-02 | PHY reference clock and jitter requirements | ART-06-03 | Architecture contract |
| DEP-025 | OBL-06-03 | OBL-16-02 | lane connectivity and package constraints | ART-06-03 | Architecture contract |
| DEP-026 | OBL-16-02 | OBL-21-03 | package channel topology | ART-16-02 | Analysis planning / signoff |
| DEP-027 | OBL-13-03 | OBL-16-02 | pad and bump assignment | ART-13-03 | Architecture contract |
| DEP-028 | OBL-15-03 | OBL-13-02 | foundry pad and ESD constraints | ART-15-03 | Architecture contract |
| DEP-029 | OBL-13-02 | OBL-22-02 | ESD qualification basis | ART-13-02 | Architecture contract |
| DEP-030 | OBL-16-03 | OBL-22-01 | thermal and mechanical mission assumptions | ART-16-03 | Architecture contract |
| DEP-031 | OBL-14-02 | OBL-17-01 | qualified IP models and assumptions | ART-14-02 | Scoped design entry/review |
| DEP-032 | OBL-14-02 | OBL-20-01 | macro abstracts and physical restrictions | ART-14-02 | Physical implementation entry / closure |
| DEP-033 | OBL-15-01 | OBL-19-02 | qualified libraries and synthesis environment | ART-15-01 | Synthesis entry / closure |
| DEP-034 | OBL-17-03 | OBL-19-02 | RTL revision and implementation intent | ART-17-03 | Synthesis entry / closure |
| DEP-035 | OBL-17-02 | OBL-18-01 | microarchitecture requirements and corner cases | ART-17-02 | Verification planning / scoped closure |
| DEP-036 | OBL-19-02 | OBL-20-01 | netlist and equivalence evidence | ART-19-02 | Physical implementation entry / closure |
| DEP-037 | OBL-20-03 | OBL-21-01 | routed parasitics and timing database | ART-20-03 | Analysis planning / signoff |
| DEP-038 | OBL-21-01 | OBL-20-03 | timing violations and ECO requests | ART-21-01 | Physical implementation entry / closure |
| DEP-039 | OBL-21-02 | OBL-20-02 | IR/EM findings and PDN changes | ART-21-02 | Physical implementation entry / closure |
| DEP-040 | OBL-18-03 | OBL-23-02 | functional acceptance evidence | ART-18-03 | Release review |
| DEP-041 | OBL-12-02 | OBL-23-02 | test coverage and exclusions | ART-12-02 | Release review |
| DEP-042 | OBL-20-03 | OBL-23-01 | physical database and verification inputs | ART-20-03 | Release review |
| DEP-043 | OBL-21-01 | OBL-23-02 | timing closure evidence | ART-21-01 | Release review |
| DEP-044 | OBL-22-03 | OBL-23-02 | reliability risk disposition | ART-22-03 | Release review |
| DEP-045 | OBL-26-01 | OBL-13-01 | debug pin and observability needs | ART-26-01 | Architecture contract |
| DEP-046 | OBL-11-03 | OBL-26-01 | debug access policy | ART-11-03 | Architecture contract |
| DEP-047 | OBL-26-02 | OBL-18-02 | bring-up rehearsal scenarios | ART-26-02 | Verification planning / scoped closure |
| DEP-048 | OBL-07-02 | OBL-17-02 | AMS calibration and control interface | ART-07-02 | Scoped design entry/review |
| DEP-049 | OBL-07-03 | OBL-18-02 | analog corner and mixed-signal scenarios | ART-07-03 | Verification planning / scoped closure |
| DEP-050 | OBL-24-02 | OBL-23-03 | change impact and evidence validity | ART-24-02 | Release review |
| DEP-051 | OBL-23-03 | OBL-26-03 | release identity and handoff manifest | ART-23-03 | Architecture contract |

All rows are proposed conditional relationships; feedback cycles require iteration, not a forced global ordering. See JSON for gate impact.

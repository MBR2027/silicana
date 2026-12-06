# Historical compatibility and module disposition

MP01–MP08 enacted as guardrails. Original archive remains immutable; historical replay uses original code, not target policy. Import is deterministic and idempotent keyed by source digest + record identity; unknown/unmappable records quarantine with reason. Preserve source bytes, revision, all old flags, evidence and grant records without reinterpreting as authoritative. New A draft records may reference imported material; source verification and authorized review required before effective publication. C historical records explicitly non-authoritative until assessed by new qualified authority; do not turn flags into acceptance. B leases never imported as live; start blocked. No write-back to historical SDS. Rollback freezes new writes and retains all ledger history; no legacy bypass.

| Existing modules (src/) | Disposition | Target boundary / workstream |
|---|---|---|
| unified_sds.py, unified_sds.schema.json, build_schema.py, migrate.py | REFACTOR + retain old reader | A typed records, historical import; W01/W02; abstract intent distinct from implementation |
| maturity.py | REPLACE authoritative use; retain historical projection | A scoped maturity W01 |
| authority.py | REFACTOR | A publication/C decisions/B delegation boundaries W01/W04/W06 |
| engineering_units.py | RETAIN/EXTEND | A EU/CU containment and scope, W02/W05/W06; no engineering cycle blanket structural rejection |
| contract_completeness.py, golden_readiness.py | REFACTOR | scoped predicates and projections, W02/W03/W06; no binding shortcut or broad exclusions |
| canonical_semantics.py, semantic_adapter_dispatch.py, obligation_completeness.py, obligation_profile.schema.json, contract_profiles.py | EXTEND | typed registry and coverage W02/W03; retain pure checkers |
| exact_integration.py | EXTEND_AND_GATE | qualification and integration W03/W06 |
| governor_g1.py | RETAIN simulation / REPLACE production use | B runtime W04, preserve non-dispatching simulator |
| engineering.py, integration_closure.py | EXTEND/REFACTOR | reviewed reads, atomic impact, current dispositions W05 |
| evidence_attestation.py, evidence_metrics.py | RETAIN as bounded checks | C identity and metric assessment, not acceptance W01/W06 |
| stage_contracts.py, work_packages.py, factory_readiness.py | EXTEND_AND_GATE | B activity definitions and eligibility W04; release W06 |
| customer_transactions.py, make_review.py, source_conformance.py | EXTEND/REFACTOR | A proposals and authorized publication, C reviews W01/W02 |
| subsystem_proof.py | EXTEND | C composition assessment W06 |
| domain_adapters/, slc00*_contract.py, slc00*_microarch.py | RETAIN historical, qualify future adapters | typed extension boundary W02; no domain-specific core policy |

All 12 risk mappings are preserved in RISK_MATRIX.json with target acceptance references. The 27-row requirement matrix carries original exact source/test citations. Actual module API changes, physical storage, migration data schema and deployment are deferred to approved implementation planning. External platform repos are not in audited scope. Do not preserve unsafe behavior through compatibility flags in target execution. Unknown mandatory semantics must block affected scope.


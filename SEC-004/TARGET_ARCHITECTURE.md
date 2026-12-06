# Logical target architecture — proposed migration design

Controlling authority: SEC-002 Rev1 and enacted CA01–CA12; this document proposes realization boundaries only. Physical database/service choice deferred. No additional domain taxonomy.

| Logical component | Authority / state | Input → output | Forbidden behavior |
|---|---|---|---|
| A: specification repository | immutable versioned normative records; authorized effective pointer | ChangeProposal + independent spec decision → exact SpecSnapshot | direct agent edits or maturity advancement by B/C tool success |
| B: Governor | lease and event store | pinned snapshot + valid delegation + qualified prerequisites → scoped lease / output-registration event | self-grant, accepting evidence, writing A, unfenced commit |
| C: assurance ledger | immutable artifact, evidence, assessment, disposition, acceptance and release | content + provenance + criterion + independent principal → append record | overwriting history, treating hash or tool PASS as acceptance |
| Shared read-only projections | derived from A/B/C, revision/context keyed | immutable references → maturity, qualification, activity and release views | writable flags or promotion of historical authority |
| Typed rule and binding registry | A versioned qualified definitions; C qualification | exact type/rule version + input → result/witness | unsupported mandatory rule silently skipped |
| Impact coordinator | B operational coordination; C immutable impact/disposition | approved change + reviewed read sets → affected scopes, fence changes | absence of dependency treated as independence |

Interfaces: `publish(expected_parent, proposal_ref, spec_decision_ref)` atomically verifies authority, advances effective snapshot and fences affected/uncertain leases; `grant(snapshot_ref, activity_ref, scope_ref, read_set_ref, delegation_ref, assumptions, effects, ttl)` returns scoped lease with epoch only on eligibility; `register(lease_ref, epoch, digest, read_fingerprints, origins)` rechecks authority and effects atomically, appends artifact/provenance or quarantine disposition; `assess(evidence_ref, criterion_ref, context)` creates immutable assessment; `accept(assessment_refs, delegation_ref, snapshot_ref, dimension)` checks independence and origins; `release(snapshot_ref, exact_manifest, acceptance_refs, delegation_ref)` checks CA12 predicate. These are logical signatures, not executable APIs. Identity, transaction mechanism, persistence and deployment remain design decisions. Never permit distributed publication/commit race through a check-then-write sequence; one logical serialization boundary required regardless of physical implementation.

Read paths may cross planes by immutable reference. Writes must use respective authority. A publication may consult C approval, not infer it; B acceptance projection derives from C decisions; C evidence records B provenance but cannot grant B execution. Historical view segregated by namespace and explicit non-authoritative origin. Product studio uses proposals and projections only.


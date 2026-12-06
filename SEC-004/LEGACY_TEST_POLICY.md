# MP04 — Historical and target test lanes

477 statically discovered test methods; no test run. Preserve original archive and every original expected outcome in the historical lane. New target APIs are tested separately; no blanket expectation rewrite. These 13 directly identified target behavior differences are not claims that the old tests should be edited. Existing simulator tests remain explicitly simulation-only. All other tests carry a screening disposition, not proof of equivalence. Before each implementation checkpoint, enumerate actual changed expectations (including indirect fixture effects), record exact old/new assertion, CA decision and rationale, and obtain founder approval before altering any target-port expectation. Unexpected regression blocks checkpoint.

## tests/test_v05_i1_3_adversarial.py::TestEvidenceRegistry::test_registered_evidence_accepted (lines 67–76)
Mandate: CA05, CA08; workstreams W01.

Old behavior: Registered review evidence + legacy grant produces true scope authorization.

Original assertions:
```python
self.assertTrue(ok, reason)
```
Target behavior: Imported evidence/grant alone yields no current normative or execution authority; new independent review and delegated decision required.

## tests/test_v05_i1.py::TestAuthorityGrants::test_grant_product_intent_with_review_evidence (lines 195–208)
Mandate: CA05, CA06, CA08; workstreams W01.

Old behavior: Scope authorization true and customer_approved flag true.

Original assertions:
```python
self.assertTrue(ok, reason)
self.assertTrue(out["authorizations"]["customer_approved"])
```
Target behavior: Legacy flag retained as historical projection only; no effective approval from caller claims or evidence registration; authorized independent spec review/publication required.

## tests/test_v05_i2_1_schema.py::TestMaturityGating::test_advance_with_valid_authority (lines 83–96)
Mandate: CA06, CA08; workstreams W01.

Old behavior: Legacy grant and attached review permit PRODUCT_INTENT_BASELINE global maturity.

Original assertions:
```python
self.assertEqual(out["maturity"], "PRODUCT_INTENT_BASELINE")
self.assertEqual(issues, [])
```
Target behavior: Legacy label remains readable but cannot advance scoped maturity; separate valid review and publication decision required.

## tests/test_v05_i2_1_schema.py::TestMaturityGating::test_advance_maturity_requires_gate (lines 74–81)
Mandate: CA06; workstreams W01.

Old behavior: EXPLORATION advances to INTEGRATION_CANDIDATE without gate; PRODUCT_INTENT_BASELINE raises.

Original assertions:
```python
self.assertEqual(out["maturity"], "INTEGRATION_CANDIDATE")
self.assertRaises(AuthorityError)
```
Target behavior: Legacy transition retained only in historical view; target scoped maturity transitions require defined scope and appropriate independent review/publication, not global labels.

## tests/test_v05_i2_2_contracts.py::TestPositivePath::test_complete_scope_allows_implementation_grant (lines 193–222)
Mandate: CA03, CA04, CA05, CA07, CA08; workstreams W02, W03, W04.

Old behavior: Legacy complete scope, evidence and CSR exclusion permit implementation grant (true).

Original assertions:
```python
self.assertTrue(ok, reason)
```
Target behavior: Same imported inputs insufficient for production grant: typed applicability, qualified IP, delegated authority and lease prerequisites required.

## tests/test_v05_i2_2_2_integrated.py::TestIntegratedWaiverAndInterfaceGuards::test_authorized_ip_exclusion_does_not_require_magic_waived_string (lines 64–83)
Mandate: CA03, CA04, CA08; workstreams W02, W03.

Old behavior: IP binding area appears in exclusions after intent grant and narrative justification.

Original assertions:
```python
self.assertIn('ip_binding', [f.area for f in report.exclusions])
```
Target behavior: Narrative research waiver cannot exclude applicable IP qualification; exact FALSE applicability or separately valid waiver required; hard non-waivable requirements block.

## tests/test_slc003_canonical_units.py::CanonicalUnitValidation::test_unit_dependency_cycle_blocks_integration (lines 159–161)
Mandate: CA02, CA09, CA11; workstreams W05, W06.

Old behavior: EU_CU_DEPENDENCY_CYCLE blocker on engineering dependency cycle.

Original assertions:
```python
self.assertIn('EU_CU_DEPENDENCY_CYCLE', codes(self.sds, 'BLOCKER'))
```
Target behavior: Allow typed iterative engineering cycle structurally; unresolved convergence or assumption discharge blocks closure; containment and causal lease cycles remain forbidden.

## tests/test_v05_i2_3_1_dependency_integrity.py::TestDependencyIntegrity::test_unrelated_node_change_preserves_authorization (lines 46–49)
Mandate: CA07, CA09; workstreams W05.

Old behavior: Unrelated node change retains legacy PRODUCT_INTENT authorization true.

Original assertions:
```python
self.assertTrue(is_scope_authorized(d, 'PRODUCT_INTENT', ['BLOCK:A'])[0])
```
Target behavior: Old pinned work may finish only on demonstrated independence and valid lease; no automatic acceptance for new effective revision.

## tests/test_v05_i2_3_1_dependency_integrity.py::TestDependencyIntegrity::test_reverse_dependent_change_does_not_invalidate (lines 56–63)
Mandate: CA07, CA09; workstreams W05.

Old behavior: Reverse dependent change retains original scope authorization true.

Original assertions:
```python
self.assertTrue(is_scope_authorized(d, 'PRODUCT_INTENT', ['BLOCK:A'])[0])
```
Target behavior: Retain historical grant; reviewed read sets must prove independence; new-revision acceptance requires explicit assessment.

## tests/test_v05_i2_4_subsystem_proof.py::TestI24Subsystem::test_05_downstream_change_does_not_invalidate_upstream_authorization (lines 55–60)
Mandate: CA07, CA09; workstreams W05.

Old behavior: A retains implementation authorization, B loses it, B is blocked.

Original assertions:
```python
self.assertTrue(is_scope_authorized(d,'IMPLEMENTATION',SCOPES['A'])[0])
self.assertFalse(is_scope_authorized(d,'IMPLEMENTATION',SCOPES['B'])[0])
self.assertEqual(p['summary']['blocked_specification_scopes'],['B'])
```
Target behavior: Preserve selective behavior for valid pinned leases, not historical grants as production authority; explicit current revision acceptance required.

## tests/test_slc0032_unit_activity_leases.py::SLC0032Tests::test_downstream_acceptance_waits_for_upstream_acceptance (lines 195–207)
Mandate: CA07, CA08; workstreams W04, W05.

Old behavior: After upstream simulated acceptance downstream accept with independent_review_confirmed=True gives ACCEPTED.

Original assertions:
```python
self.assertEqual(g.accept(ib, independent_review_confirmed=True)['state'], 'ACCEPTED')
self.assertRaisesRegex(GovernorError, 'remains provisional')
```
Target behavior: Simulation unchanged; authoritative downstream acceptance requires independent principal, current dimension criteria and evidence-backed discharge of all provisional origins; boolean alone denied.

## tests/test_g1_governor_kernel.py::TestG1::test_provisional_then_review_then_simulated_acceptance (lines 37–40)
Mandate: CA05, CA08; workstreams W04.

Old behavior: Simulator boolean independent_review_confirmed gives ACCEPTED; production_acceptance false.

Original assertions:
```python
self.assertEqual(g.accept('A',independent_review_confirmed=True)['state'],'ACCEPTED')
self.assertFalse(g.snapshot('A')['production_acceptance'])
```
Target behavior: Simulator unchanged; production equivalent denies boolean-only acceptance; requires independent immutable decision.

## tests/test_g11_sds_stage_contracts.py::G11Tests::test_governed_valid_lifecycle_simulation_only (lines 68–79)
Mandate: CA05, CA07, CA08; workstreams W04.

Old behavior: Governed simulator accepts review; production_acceptance remains false.

Original assertions:
```python
self.assertEqual(s['state'],'AUTHORIZED')
self.assertFalse(s['dispatch_authorized'])
self.assertEqual(g.accept_governed('A',review)['state'],'ACCEPTED')
self.assertFalse(g.snapshot('A')['production_acceptance'])
self.assertRaises(GovernorError)
self.assertRaises(GovernorError)
```
Target behavior: Preserve simulation; production port requires transactional lease and independent actual authority, no implicit promotion.

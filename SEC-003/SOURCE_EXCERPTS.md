# Source and regression excerpts (verbatim)

## src/authority.py:169-227

```text
169: def grant_scope_authority(
170:     sds: Dict[str, Any],
171:     *,
172:     gate: str,
173:     scope_node_ids: List[str],
174:     actor: str,
175:     actor_class: str,
176:     auth_context: Optional[str] = None,
177:     evidence_tx_refs: Optional[List[str]] = None,
178:     notes: str = "",
179:     independently_authorized_engineering_scope: bool = False,
180:     independent_scope_justification: Optional[str] = None,
181: ) -> Dict[str, Any]:
182:     if gate not in GATE_EVIDENCE_REQUIREMENTS:
183:         raise AuthorityError(f"Unknown gate: {gate}")
184: 
185:     validate_actor_for_gate(actor_class, gate, auth_context=auth_context, sds=sds)
186:     _validate_scope(sds, scope_node_ids)
187: 
188:     eng_digest = engineering_digest(sds)
189:     if "engineering_digest" in sds and sds["engineering_digest"] != eng_digest:
190:         raise AuthorityError("Stale engineering_digest on document; recompute before grant")
191: 
192:     required = GATE_EVIDENCE_REQUIREMENTS[gate]
193:     present = _evidence_kinds_for_scope(sds, scope_node_ids)
194:     missing = required - present
195:     if missing:
196:         raise AuthorityError(f"Missing required bound evidence kinds for gate {gate}: {sorted(missing)}")
197: 
198:     # Defect 1: independent scope requires validated justification
199:     if independently_authorized_engineering_scope:
200:         if not independent_scope_justification or not str(independent_scope_justification).strip():
201:             raise AuthorityError(
202:                 "independently_authorized_engineering_scope=True requires a nonempty "
203:                 "independent_scope_justification record"
204:             )
205:         if len(str(independent_scope_justification).strip()) < 20:
206:             raise AuthorityError(
207:                 "independent_scope_justification must be a substantive recorded justification "
208:                 "(minimum 20 characters)"
209:             )
210:     else:
211:         needed = GATE_PREREQUISITES.get(gate, set())
212:         held = _gates_held_for_scope(sds, scope_node_ids)
213:         missing_prereq = needed - held
214:         if missing_prereq:
215:             raise AuthorityError(
216:                 f"Gate {gate} requires prior authorization(s) on the same scope: "
217:                 f"{sorted(missing_prereq)}. "
218:                 f"Pass independently_authorized_engineering_scope=True only with a "
219:                 f"validated independent_scope_justification."
220:             )
221: 
222:     # I2.2: IMPLEMENTATION gate requires contract completeness (or justified exclusions)
223:     if gate == "IMPLEMENTATION":
224:         try:
225:             require_implementation_completeness(sds, scope_node_ids)
226:         except ContractCompletenessError as ex:
227:             raise AuthorityError(str(ex)) from ex
```

## src/authority.py:169-250

```text
169: def grant_scope_authority(
170:     sds: Dict[str, Any],
171:     *,
172:     gate: str,
173:     scope_node_ids: List[str],
174:     actor: str,
175:     actor_class: str,
176:     auth_context: Optional[str] = None,
177:     evidence_tx_refs: Optional[List[str]] = None,
178:     notes: str = "",
179:     independently_authorized_engineering_scope: bool = False,
180:     independent_scope_justification: Optional[str] = None,
181: ) -> Dict[str, Any]:
182:     if gate not in GATE_EVIDENCE_REQUIREMENTS:
183:         raise AuthorityError(f"Unknown gate: {gate}")
184: 
185:     validate_actor_for_gate(actor_class, gate, auth_context=auth_context, sds=sds)
186:     _validate_scope(sds, scope_node_ids)
187: 
188:     eng_digest = engineering_digest(sds)
189:     if "engineering_digest" in sds and sds["engineering_digest"] != eng_digest:
190:         raise AuthorityError("Stale engineering_digest on document; recompute before grant")
191: 
192:     required = GATE_EVIDENCE_REQUIREMENTS[gate]
193:     present = _evidence_kinds_for_scope(sds, scope_node_ids)
194:     missing = required - present
195:     if missing:
196:         raise AuthorityError(f"Missing required bound evidence kinds for gate {gate}: {sorted(missing)}")
197: 
198:     # Defect 1: independent scope requires validated justification
199:     if independently_authorized_engineering_scope:
200:         if not independent_scope_justification or not str(independent_scope_justification).strip():
201:             raise AuthorityError(
202:                 "independently_authorized_engineering_scope=True requires a nonempty "
203:                 "independent_scope_justification record"
204:             )
205:         if len(str(independent_scope_justification).strip()) < 20:
206:             raise AuthorityError(
207:                 "independent_scope_justification must be a substantive recorded justification "
208:                 "(minimum 20 characters)"
209:             )
210:     else:
211:         needed = GATE_PREREQUISITES.get(gate, set())
212:         held = _gates_held_for_scope(sds, scope_node_ids)
213:         missing_prereq = needed - held
214:         if missing_prereq:
215:             raise AuthorityError(
216:                 f"Gate {gate} requires prior authorization(s) on the same scope: "
217:                 f"{sorted(missing_prereq)}. "
218:                 f"Pass independently_authorized_engineering_scope=True only with a "
219:                 f"validated independent_scope_justification."
220:             )
221: 
222:     # I2.2: IMPLEMENTATION gate requires contract completeness (or justified exclusions)
223:     if gate == "IMPLEMENTATION":
224:         try:
225:             require_implementation_completeness(sds, scope_node_ids)
226:         except ContractCompletenessError as ex:
227:             raise AuthorityError(str(ex)) from ex
228: 
229:     fp = scoped_dependency_fingerprint(sds, scope_node_ids)
230:     sk = scope_key(scope_node_ids)
231: 
232:     tx_id = f"TX-AUTH-{len(_get_auth_log(sds)) + 1:05d}"
233:     tx = {
234:         "tx_id": tx_id,
235:         "kind": f"GRANT_{gate}",
236:         "gate": gate,
237:         "actor": actor,
238:         "actor_class": actor_class,
239:         "auth_context": auth_context,
240:         "timestamp": _now(),
241:         "target_engineering_revision": sds.get("revision", 0),
242:         "target_engineering_digest": eng_digest,
243:         "scope_node_ids": sorted(scope_node_ids),
244:         "scope_fingerprint": fp,
245:         "evidence_tx_refs": list(evidence_tx_refs or []),
246:         "independently_authorized_engineering_scope": independently_authorized_engineering_scope,
247:         "independent_scope_justification": independent_scope_justification if independently_authorized_engineering_scope else None,
248:         "notes": notes,
249:     }
250:     tx["tx_digest"] = sha256_hex(tx)
```

## src/authority.py:198-227

```text
198:     # Defect 1: independent scope requires validated justification
199:     if independently_authorized_engineering_scope:
200:         if not independent_scope_justification or not str(independent_scope_justification).strip():
201:             raise AuthorityError(
202:                 "independently_authorized_engineering_scope=True requires a nonempty "
203:                 "independent_scope_justification record"
204:             )
205:         if len(str(independent_scope_justification).strip()) < 20:
206:             raise AuthorityError(
207:                 "independent_scope_justification must be a substantive recorded justification "
208:                 "(minimum 20 characters)"
209:             )
210:     else:
211:         needed = GATE_PREREQUISITES.get(gate, set())
212:         held = _gates_held_for_scope(sds, scope_node_ids)
213:         missing_prereq = needed - held
214:         if missing_prereq:
215:             raise AuthorityError(
216:                 f"Gate {gate} requires prior authorization(s) on the same scope: "
217:                 f"{sorted(missing_prereq)}. "
218:                 f"Pass independently_authorized_engineering_scope=True only with a "
219:                 f"validated independent_scope_justification."
220:             )
221: 
222:     # I2.2: IMPLEMENTATION gate requires contract completeness (or justified exclusions)
223:     if gate == "IMPLEMENTATION":
224:         try:
225:             require_implementation_completeness(sds, scope_node_ids)
226:         except ContractCompletenessError as ex:
227:             raise AuthorityError(str(ex)) from ex
```

## src/authority.py:278-297

```text
278:     all_eng = [n["id"] for n in out.get("nodes", []) if n.get("kind") != "EVIDENCE"]
279:     boundary = set(out.get("scope_boundary") or all_eng)
280:     boundary_eng = boundary - {n["id"] for n in out.get("nodes", []) if n.get("kind") == "EVIDENCE"}
281:     if not boundary_eng:
282:         boundary_eng = set(all_eng)
283:     derived = dict(out.get("authorizations") or {
284:         "customer_approved": False, "engineering_implementation": False,
285:         "dmc_dispatch": False, "release_approved": False,
286:     })
287:     if set(scope_node_ids) >= boundary_eng or set(scope_node_ids) >= set(all_eng):
288:         if gate == "PRODUCT_INTENT":
289:             derived["customer_approved"] = True
290:         elif gate == "IMPLEMENTATION":
291:             derived["engineering_implementation"] = True
292:         elif gate == "INTEGRATION":
293:             derived["dmc_dispatch"] = True
294:         elif gate == "PHYSICAL_RELEASE":
295:             derived["release_approved"] = True
296:     out["authorizations"] = derived
297:     return out
```

## src/authority.py:300-345

```text
300: def is_scope_authorized(sds, gate, scope_node_ids) -> Tuple[bool, str]:
301:     """
302:     I1.3: verify grant originates from a valid recorded authority transaction
303:     and that the transaction record has not been modified (tx_digest check).
304: 
305:     This detects certain forms of record corruption (altered fields / digest).
306:     It does not protect against wholesale rewriting of an unprotected store.
307:     """
308:     sk = scope_key(scope_node_ids)
309:     auths = _get_scope_auths(sds)
310:     if sk not in auths:
311:         return False, "no authorization record for scope"
312:     rec = auths[sk]
313:     gates = rec.get("gates") or {}
314:     if gate not in gates:
315:         return False, f"scope has no authorization for gate {gate}"
316:     info = gates[gate]
317: 
318:     current_fp = scoped_dependency_fingerprint(sds, scope_node_ids)
319:     if current_fp != info.get("scope_fingerprint"):
320:         return False, "scope dependency fingerprint changed; authorization no longer valid"
321: 
322:     tx_id = info.get("tx_id")
323:     log = _get_auth_log(sds)
324:     tx = next((t for t in log if t.get("tx_id") == tx_id), None)
325:     if not tx:
326:         return False, "authorization projection has no matching authority transaction"
327:     if tx.get("gate") != gate:
328:         return False, "transaction gate mismatch"
329:     if tx.get("target_engineering_digest") != info.get("engineering_digest"):
330:         return False, "transaction engineering digest mismatch"
331:     if sorted(tx.get("scope_node_ids") or []) != sorted(scope_node_ids):
332:         return False, "transaction scope mismatch"
333:     if tx.get("scope_fingerprint") != info.get("scope_fingerprint"):
334:         return False, "transaction scope fingerprint mismatch"
335: 
336:     # I1.3: recompute and verify tx_digest
337:     stored_digest = tx.get("tx_digest")
338:     if not stored_digest:
339:         return False, "transaction missing tx_digest"
340:     tx_body = {k: v for k, v in tx.items() if k != "tx_digest"}
341:     recomputed = sha256_hex(tx_body)
342:     if recomputed != stored_digest:
343:         return False, "transaction digest mismatch; record appears modified"
344: 
345:     return True, "valid"
```

## src/authority.py:348-383

```text
348: def invalidate_affected_scopes(sds, changed_node_ids):
349:     out = copy.deepcopy(sds)
350:     changed = set(changed_node_ids)
351:     auths = _get_scope_auths(out)
352:     kept = {}
353:     for sk, rec in auths.items():
354:         scope_nodes = set(rec.get("scope_node_ids") or [])
355:         if scope_nodes & changed:
356:             continue
357:         new_gates = {}
358:         for g, info in (rec.get("gates") or {}).items():
359:             ok, _ = is_scope_authorized(out, g, list(scope_nodes))
360:             if ok:
361:                 new_gates[g] = info
362:         if new_gates:
363:             kept[sk] = {"scope_node_ids": rec["scope_node_ids"], "gates": new_gates}
364:     out["scope_authorizations"] = kept
365:     derived = {
366:         "customer_approved": False, "engineering_implementation": False,
367:         "dmc_dispatch": False, "release_approved": False,
368:     }
369:     all_eng = [n["id"] for n in out.get("nodes", []) if n.get("kind") != "EVIDENCE"]
370:     boundary = set(out.get("scope_boundary") or all_eng)
371:     for rec in kept.values():
372:         if set(rec.get("scope_node_ids") or []) >= boundary or not boundary:
373:             for g in rec.get("gates") or {}:
374:                 if g == "PRODUCT_INTENT":
375:                     derived["customer_approved"] = True
376:                 elif g == "IMPLEMENTATION":
377:                     derived["engineering_implementation"] = True
378:                 elif g == "INTEGRATION":
379:                     derived["dmc_dispatch"] = True
380:                 elif g == "PHYSICAL_RELEASE":
381:                     derived["release_approved"] = True
382:     out["authorizations"] = derived
383:     return out
```

## src/authority.py:386-450

```text
386: def attach_validated_evidence(
387:     sds: Dict[str, Any],
388:     *,
389:     evidence_id: str,
390:     kind: str,
391:     supports: List[str],
392:     provenance: str,
393:     tool: str = "test",
394: ) -> Dict[str, Any]:
395:     """
396:     Controlled evidence-registration mechanism for the bounded prototype (I1.3).
397: 
398:     Only evidence registered through this function (or an equivalent trusted path)
399:     receives an evidence_registry entry. Caller-inserted EVIDENCE nodes without
400:     a matching registry entry cannot satisfy authorization gates — even if they
401:     carry a recognized provenance string and a correct fingerprint.
402: 
403:     Trust boundary: this is a prototype fixture/registration path, not a
404:     production evidence custody or cryptographic attestation system.
405:     """
406:     if provenance not in VALIDATED_EVIDENCE_PROVENANCE:
407:         raise AuthorityError(f"Invalid evidence provenance: {provenance}")
408:     if not supports:
409:         raise AuthorityError("Evidence supports must be nonempty")
410:     out = copy.deepcopy(sds)
411:     fp = scoped_dependency_fingerprint(out, supports)
412:     data = {
413:         "kind": kind,
414:         "supports": list(supports),
415:         "provenance": provenance,
416:         "tool": tool,
417:         "applicable_scope_fingerprint": fp,
418:     }
419:     content = {
420:         "id": evidence_id,
421:         "kind": kind,
422:         "supports": list(supports),
423:         "provenance": provenance,
424:         "tool": tool,
425:         "applicable_scope_fingerprint": fp,
426:     }
427:     content_digest = sha256_hex(content)
428:     node = {
429:         "id": evidence_id,
430:         "kind": "EVIDENCE",
431:         "name": evidence_id,
432:         "status": "CANDIDATE",
433:         "origin": "ENGINEERING_PROPOSAL",  # prototype evidence registration, not customer authority
434:         "source_refs": [],
435:         "source_line": None,
436:         "data": data,
437:     }
438:     out["nodes"] = [n for n in out["nodes"] if n["id"] != evidence_id] + [node]
439:     registry = dict(out.get("evidence_registry") or {})
440:     registry[evidence_id] = {
441:         "kind": kind,
442:         "provenance": provenance,
443:         "content_digest": content_digest,
444:         "scope_fingerprint": fp,
445:         "supports": list(supports),
446:         "registered_via": "attach_validated_evidence",
447:     }
448:     out["evidence_registry"] = registry
449:     out["engineering_digest"] = engineering_digest(out)
450:     return out
```

## src/authority.py:438-450

```text
438:     out["nodes"] = [n for n in out["nodes"] if n["id"] != evidence_id] + [node]
439:     registry = dict(out.get("evidence_registry") or {})
440:     registry[evidence_id] = {
441:         "kind": kind,
442:         "provenance": provenance,
443:         "content_digest": content_digest,
444:         "scope_fingerprint": fp,
445:         "supports": list(supports),
446:         "registered_via": "attach_validated_evidence",
447:     }
448:     out["evidence_registry"] = registry
449:     out["engineering_digest"] = engineering_digest(out)
450:     return out
```

## src/authority.py:71-90

```text
71: def validate_actor_for_gate(actor_class, gate, *, auth_context, sds):
72:     if actor_class not in ACTOR_CLASSES:
73:         raise AuthorityError(f"Unknown actor_class: {actor_class}")
74:     if gate in PRODUCTION_GATES:
75:         if actor_class == "LOCAL_UNAUTHENTICATED":
76:             raise AuthorityError(
77:                 f"Gate {gate} requires AUTHENTICATED_REVIEWER or CUSTOMER_AUTHORIZED; "
78:                 f"LOCAL_UNAUTHENTICATED is not permitted for production grants"
79:             )
80:         if not auth_context or auth_context not in TRUSTED_AUTH_CONTEXTS:
81:             raise AuthorityError(
82:                 "Production-class grant rejected: no trusted authentication context. "
83:                 "Self-asserted AUTHENTICATED_REVIEWER / CUSTOMER_AUTHORIZED is not accepted. "
84:                 "Production authorization is restricted until identity infrastructure is qualified."
85:             )
86:         mode = (sds.get("fixture_identity") or {}).get("provenance", "")
87:         if "PRODUCTION" in str(mode).upper() and auth_context == "SILICANA_TEST_AUTH_CONTEXT_V1":
88:             raise AuthorityError("Test authentication context cannot authorize a document marked PRODUCTION")
89: 
90: 
```

## src/canonical_semantics.py:268-332

```text
268:     'address_decode': _Check.address_decode,
269:     'credit_pool': _Check.credit_pool,
270:     'response_order': _Check.response_order,
271:     'domain_alignment': _Check.domain_alignment,
272:     'arbitration': _Check.arbitration,
273:     'latency_budget': _Check.latency_budget,
274:     'bandwidth_budget': _Check.bandwidth_budget,
275: }
276: 
277: 
278: def evaluate(sds: dict[str, Any], scope_node_ids: list[str]) -> SemanticGate:
279:     """Evaluate all opted-in requirements reachable in the selected EU/CU scope.
280: 
281:     Required opt-in is REQUIREMENT.data.semantic_obligation=True.  The rule
282:     dictionary is an existing REQUIREMENT.data payload, not a parallel spec.
283:     """
284:     nodes = {n['id']: n for n in sds.get('nodes', [])}
285:     children: dict[str, set[str]] = {}
286:     for e in sds.get('edges', []):
287:         if e.get('kind') == 'CONTAINS' and e.get('src') and e.get('dst'):
288:             children.setdefault(e['src'], set()).add(e['dst'])
289:     visited: set[str] = set()
290:     pending = list(scope_node_ids)
291:     requirements: set[str] = set()
292:     while pending:
293:         ref = pending.pop()
294:         if ref in visited:
295:             continue
296:         visited.add(ref)
297:         node = nodes.get(ref)
298:         if node is None:
299:             continue
300:         if node.get('kind') == 'REQUIREMENT':
301:             requirements.add(ref)
302:         if node.get('kind') in ('COMPOSITION_UNIT', 'ENGINEERING_UNIT'):
303:             requirements.update((node.get('data') or {}).get('requirement_refs') or [])
304:         pending.extend(children.get(ref, []))
305:     gate = SemanticGate(status='PASS')
306:     for ref in sorted(requirements):
307:         n = nodes.get(ref)
308:         if n is None or n.get('kind') != 'REQUIREMENT':
309:             continue  # canonical unit reference integrity is checked separately
310:         data = n.get('data') or {}
311:         if not data.get('semantic_obligation') and 'semantic_contract' not in data:
312:             continue
313:         gate.checked.append(ref)
314:         check = _Check(sds, n)
315:         rule = check.rule
316:         if not isinstance(rule, dict):
317:             check.flag('BLOCKED', 'SEMANTIC_CONTRACT_MISSING',
318:                        'Required semantic contract not declared')
319:         else:
320:             kind = rule.get('type')
321:             implementation = _RULES.get(kind)
322:             if implementation is None:
323:                 check.flag('BLOCKED', 'UNSUPPORTED_SEMANTIC_RULE',
324:                            f'Rule type {kind!r} cannot be checked by this gate')
325:             else:
326:                 implementation(check)
327:         gate.findings.extend(check.findings)
328:     if any(f.status == 'FAIL' for f in gate.findings):
329:         gate.status = 'FAIL'
330:     elif gate.findings:
331:         gate.status = 'BLOCKED'
332:     return gate
```

## src/canonical_semantics.py:278-332

```text
278: def evaluate(sds: dict[str, Any], scope_node_ids: list[str]) -> SemanticGate:
279:     """Evaluate all opted-in requirements reachable in the selected EU/CU scope.
280: 
281:     Required opt-in is REQUIREMENT.data.semantic_obligation=True.  The rule
282:     dictionary is an existing REQUIREMENT.data payload, not a parallel spec.
283:     """
284:     nodes = {n['id']: n for n in sds.get('nodes', [])}
285:     children: dict[str, set[str]] = {}
286:     for e in sds.get('edges', []):
287:         if e.get('kind') == 'CONTAINS' and e.get('src') and e.get('dst'):
288:             children.setdefault(e['src'], set()).add(e['dst'])
289:     visited: set[str] = set()
290:     pending = list(scope_node_ids)
291:     requirements: set[str] = set()
292:     while pending:
293:         ref = pending.pop()
294:         if ref in visited:
295:             continue
296:         visited.add(ref)
297:         node = nodes.get(ref)
298:         if node is None:
299:             continue
300:         if node.get('kind') == 'REQUIREMENT':
301:             requirements.add(ref)
302:         if node.get('kind') in ('COMPOSITION_UNIT', 'ENGINEERING_UNIT'):
303:             requirements.update((node.get('data') or {}).get('requirement_refs') or [])
304:         pending.extend(children.get(ref, []))
305:     gate = SemanticGate(status='PASS')
306:     for ref in sorted(requirements):
307:         n = nodes.get(ref)
308:         if n is None or n.get('kind') != 'REQUIREMENT':
309:             continue  # canonical unit reference integrity is checked separately
310:         data = n.get('data') or {}
311:         if not data.get('semantic_obligation') and 'semantic_contract' not in data:
312:             continue
313:         gate.checked.append(ref)
314:         check = _Check(sds, n)
315:         rule = check.rule
316:         if not isinstance(rule, dict):
317:             check.flag('BLOCKED', 'SEMANTIC_CONTRACT_MISSING',
318:                        'Required semantic contract not declared')
319:         else:
320:             kind = rule.get('type')
321:             implementation = _RULES.get(kind)
322:             if implementation is None:
323:                 check.flag('BLOCKED', 'UNSUPPORTED_SEMANTIC_RULE',
324:                            f'Rule type {kind!r} cannot be checked by this gate')
325:             else:
326:                 implementation(check)
327:         gate.findings.extend(check.findings)
328:     if any(f.status == 'FAIL' for f in gate.findings):
329:         gate.status = 'FAIL'
330:     elif gate.findings:
331:         gate.status = 'BLOCKED'
332:     return gate
```

## src/contract_completeness.py:128-141

```text
128: def _ip_qualified(ip: Dict[str, Any], authorized_ip_waiver: bool = False) -> bool:
129:     """A free-form WAIVED status is not authorization to omit an IP contract.
130: 
131:     The existing bounded prototype accepts pinned vendor/version or a BOUND
132:     binding state. WAIVED requires an independently checked, applicable
133:     CONTRACT_EXCLUSION; it is not a self-authorizing IP property.
134:     """
135:     data = ip.get("data") or {}
136:     binding = data.get("binding_status")
137:     if binding == "WAIVED":
138:         return authorized_ip_waiver
139:     if binding == "BOUND":
140:         return True  # Existing I2.2.1 binding-state semantics, intentionally preserved.
141:     return bool(data.get("vendor") and data.get("version"))
```

## src/contract_completeness.py:375-427

```text
375:     # I2.5: opt-in contract profiles augment the established bounded checker.
376:     # SPECIFIED means structurally described, NOT physically qualified.
377:     from contract_profiles import evaluate_contract_profiles
378:     for pf in evaluate_contract_profiles(sds, scope_node_ids):
379:         findings.append(ContractFinding(
380:             area=f"profile_{pf.area}", severity=pf.severity,
381:             message=f"{pf.node_id}: {pf.message}", node_ids=[pf.node_id],
382:         ))
383: 
384:     # I2.6: strict opt-in actual object-local integration checks. Legacy
385:     # graphs remain compatible but are not thereby fully qualified.
386:     from exact_integration import evaluate_exact_integration
387:     for finding in evaluate_exact_integration(sds, scope_node_ids):
388:         findings.append(ContractFinding(
389:             area=f"exact_{finding.area}", severity=finding.severity,
390:             message=f"{finding.node_id}: {finding.message}", node_ids=[finding.node_id],
391:         ))
392: 
393:     # Generalized opt-in semantic preflight on existing REQUIREMENT refs.
394:     # Neither a PASS here nor structural completeness is an approval.
395:     from canonical_semantics import evaluate as evaluate_canonical_semantics
396:     generic_gate = evaluate_canonical_semantics(sds, scope_node_ids)
397:     for sf in generic_gate.findings:
398:         findings.append(ContractFinding(
399:             area='canonical_semantics', severity='BLOCKER',
400:             message=f'{sf.status} {sf.code} ({sf.where}): {sf.detail}',
401:             node_ids=[sf.where],
402:         ))
403:     if generic_gate.checked and generic_gate.status == 'PASS':
404:         findings.append(ContractFinding(
405:             area='canonical_semantics', severity='SATISFIED',
406:             message=f'{len(generic_gate.checked)} opted-in semantic requirements '
407:                     'mutually consistent; no design approval or independent qualification',
408:             node_ids=generic_gate.checked,
409:         ))
410: 
411:     # Independent declarative policy inventory checks obligations that have
412:     # been deleted altogether from a candidate SDS. No project matching here.
413:     from obligation_completeness import evaluate as evaluate_obligations
414:     obligation_gate = evaluate_obligations(sds, scope_node_ids)
415:     for obligation in obligation_gate.findings:
416:         findings.append(ContractFinding(
417:             area='obligation_completeness', severity='BLOCKER',
418:             message=f'BLOCKED {obligation.code} [{obligation.obligation_id}]: {obligation.detail}',
419:             node_ids=[obligation.where],
420:         ))
421:     if obligation_gate.status == 'PASS':
422:         findings.append(ContractFinding(
423:             area='obligation_completeness', severity='SATISFIED',
424:             message=f'{len(obligation_gate.checked)} required obligation slots present '
425:                     'under independently pinned declarative profiles; no authorization',
426:             node_ids=obligation_gate.checked,
427:         ))
```

## src/contract_completeness.py:393-409

```text
393:     # Generalized opt-in semantic preflight on existing REQUIREMENT refs.
394:     # Neither a PASS here nor structural completeness is an approval.
395:     from canonical_semantics import evaluate as evaluate_canonical_semantics
396:     generic_gate = evaluate_canonical_semantics(sds, scope_node_ids)
397:     for sf in generic_gate.findings:
398:         findings.append(ContractFinding(
399:             area='canonical_semantics', severity='BLOCKER',
400:             message=f'{sf.status} {sf.code} ({sf.where}): {sf.detail}',
401:             node_ids=[sf.where],
402:         ))
403:     if generic_gate.checked and generic_gate.status == 'PASS':
404:         findings.append(ContractFinding(
405:             area='canonical_semantics', severity='SATISFIED',
406:             message=f'{len(generic_gate.checked)} opted-in semantic requirements '
407:                     'mutually consistent; no design approval or independent qualification',
408:             node_ids=generic_gate.checked,
409:         ))
```

## src/contract_completeness.py:76-119

```text
76: def _exclusion_authorized(sds: Dict[str, Any], excl_scope: List[str]) -> bool:
77:     """
78:     I2.2.1 #4: exclusion is only effective if PRODUCT_INTENT (or higher) is
79:     validated on the exclusion scope via existing authority machinery.
80:     """
81:     try:
82:         from authority import is_scope_authorized
83:     except Exception:
84:         return False
85:     if not excl_scope:
86:         return False
87:     for gate in ("PRODUCT_INTENT", "IMPLEMENTATION", "INTEGRATION", "PHYSICAL_RELEASE"):
88:         ok, _ = is_scope_authorized(sds, gate, excl_scope)
89:         if ok:
90:             return True
91:     return False
92: 
93: 
94: def _authorized_exclusions(
95:     sds: Dict[str, Any], scope: Set[str]
96: ) -> Dict[str, Dict[str, Any]]:
97:     out: Dict[str, Dict[str, Any]] = {}
98:     for n in sds.get("nodes", []):
99:         data = n.get("data") or {}
100:         is_excl = n.get("kind") == EXCLUSION_KIND or data.get("contract_exclusion")
101:         if not is_excl:
102:             continue
103:         area = data.get("area")
104:         just = (data.get("justification") or "").strip()
105:         excl_scope = list(data.get("scope_node_ids") or [])
106:         if not area or len(just) < 20:
107:             continue
108:         if excl_scope and not (set(excl_scope) & scope):
109:             continue
110:         # Must be authorized on the exclusion scope (or full evaluation scope if omitted)
111:         auth_scope = excl_scope if excl_scope else list(scope)
112:         if not _exclusion_authorized(sds, auth_scope):
113:             continue
114:         out[area] = {
115:             "id": n["id"],
116:             "justification": just,
117:             "scope_node_ids": auth_scope,
118:         }
119:     return out
```

## src/contract_profiles.py:147-180

```text
147: def evaluate_contract_profiles(sds: Dict[str, Any], scope_node_ids: List[str]) -> List[ProfileFinding]:
148:     """Only profile-enabled scopes are checked; legacy scopes retain old semantics.
149: 
150:     Missing profile on a legacy scope means NOT ASSESSED, never 'full SDS complete'.
151:     Future extensible profiles require a separate normative lifecycle/review.
152:     """
153:     by = {n['id']: n for n in sds.get('nodes', [])}
154:     findings: List[ProfileFinding] = []
155:     sources = {s['id'] for s in sds.get('source_catalog', []) if isinstance(s, dict) and 'id' in s}
156:     for nid in sorted(set(scope_node_ids)):
157:         n = by.get(nid)
158:         if not n:
159:             findings.append(ProfileFinding(nid, 'profile', 'BLOCKER', 'Unknown scope node'))
160:             continue
161:         d = n.get('data') or {}
162:         profile = d.get('contract_profile')
163:         if profile is None:
164:             continue
165:         if profile != PROFILE:
166:             findings.append(ProfileFinding(nid, 'profile', 'BLOCKER', f'Unsupported contract profile {profile!r}; no silent fallback'))
167:             continue
168:         contracts = d.get('engineering_contracts')
169:         if not isinstance(contracts, dict):
170:             contracts = {}
171:         for area in DOMAINS:
172:             c = contracts.get(area)
173:             if not isinstance(c, dict) or not c:
174:                 findings.append(ProfileFinding(nid, area, 'BLOCKER', f'{PROFILE}: missing {area} contract'))
175:                 continue
176:             error = _check(area, c, by) or _check_refs(c, by, sources)
177:             findings.append(ProfileFinding(nid, area, 'BLOCKER' if error else 'SPECIFIED',
178:                                            error or 'Contract structure and references declared; independent qualification not established'))
179:         for extra in sorted(set(contracts) - set(DOMAINS)):
180:             findings.append(ProfileFinding(nid, 'profile', 'BLOCKER', f'Unsupported engineering contract domain {extra!r}'))
```

## src/contract_profiles.py:92-103

```text
92:         if c.get('applicability') == 'NO_INTERRUPTS':
93:             if not _has(c, ('rationale', 'review_requirement_ref')):
94:                 return 'NO_INTERRUPTS must have rationale and review requirement'
95:         elif c.get('applicability') == 'INTERRUPTS_PRESENT':
96:             routes = c.get('routes')
97:             if not _records(routes) or not all(_has(r, ('source_ref', 'target_ref', 'signal', 'verification_requirement_ref')) for r in routes):
98:                 return 'interrupt routes require source/target, signal and verification requirement'
99:             for r in routes:
100:                 if any(r[k] not in nodes for k in ('source_ref', 'target_ref')):
101:                     return 'interrupt source/target must be existing SDS nodes'
102:         else:
103:             return 'interrupt applicability must be explicit'
```

## src/customer_transactions.py:120-127

```text
120:         new_id=f'IP:{sum(n["kind"]=="IP_INSTANCE" for n in t["nodes"])+1:04d}'
121:         t['nodes'].append(_node(new_id,'IP_INSTANCE',name,[rid],{
122:             'mandate':mandate,'vendor':vendor,'version':version,
123:             'plane_ref':'PLANE:'+plane if plane else None,
124:             'interfaces':'UNKNOWN','ip_rights':'UNKNOWN','technology':'UNKNOWN',
125:             'physical_views':'UNKNOWN','qualification':'NOT_VERIFIED'}))
126:         if plane:_append_edge(t,'CONTAINS','PLANE:'+plane,new_id,[rid])
127:         else:_append_edge(t,'CONTAINS','PRODUCT:ROOT',new_id,[rid])
```

## src/customer_transactions.py:84-168

```text
84: def transaction(s,cmd,expected_revision,expected_sha):
85:     if not isinstance(cmd,dict):raise Rejected('Command must be a JSON object')
86:     if type(expected_revision)!=int or expected_revision!=s['revision'] or expected_sha!=u.sha(s):
87:         raise Rejected('Stale revision/hash: refresh before editing')
88:     _keys(cmd,('action',),('name','mandate','vendor','version','plane','src','dst','protocol','statement','ip_id','new_ip_name'))
89:     action=cmd['action']
90:     t=copy.deepcopy(s)
91:     ids={n['id']:n for n in t['nodes']}
92:     if action=='DECLARE_PLANE':
93:         _keys(cmd,('action','plane'))
94:         plane=_text(cmd['plane'],'plane').upper()
95:         if plane not in ('CONTROL','DATAPATH'):raise Rejected('Only CONTROL and DATAPATH planes supported in Slice 4')
96:         nid='PLANE:'+plane
97:         if nid in ids:raise Rejected('Plane already defined')
98:         rid=_record(t,action,{'plane':plane})
99:         t['nodes'].append(_node(nid,'SUBSYSTEM',plane.title()+' plane',[rid],
100:                        {'architectural_role':plane,'details':'UNKNOWN'}))
101:         _append_edge(t,'CONTAINS','PRODUCT:ROOT',nid,[rid])
102:     elif action=='NOMINATE_IP':
103:         _keys(cmd,('action','name','mandate'),('vendor','version','plane'))
104:         name=_text(cmd['name'],'name')
105:         mandate=_text(cmd['mandate'],'mandate').upper()
106:         if mandate not in ('MANDATED','PREFERRED','OPEN','UNRESOLVED'):
107:             raise Rejected('Invalid mandate')
108:         if any(n['kind']=='IP_INSTANCE' and n['name'].casefold()==name.casefold() for n in t['nodes']):
109:             raise Rejected('IP instance name already nominated')
110:         plane=cmd.get('plane')
111:         if plane not in (None,'','CONTROL','DATAPATH'):
112:             raise Rejected('Unknown plane selection')
113:         if plane and ('PLANE:'+plane) not in ids:
114:             raise Rejected('Declare the plane before assigning an IP')
115:         vendor=_optional(cmd.get('vendor'),'vendor')
116:         version=_optional(cmd.get('version'),'version')
117:         entered={'name':name,'mandate':mandate,'vendor':vendor,'version':version,
118:                  'plane':plane or None}
119:         rid=_record(t,action,entered)
120:         new_id=f'IP:{sum(n["kind"]=="IP_INSTANCE" for n in t["nodes"])+1:04d}'
121:         t['nodes'].append(_node(new_id,'IP_INSTANCE',name,[rid],{
122:             'mandate':mandate,'vendor':vendor,'version':version,
123:             'plane_ref':'PLANE:'+plane if plane else None,
124:             'interfaces':'UNKNOWN','ip_rights':'UNKNOWN','technology':'UNKNOWN',
125:             'physical_views':'UNKNOWN','qualification':'NOT_VERIFIED'}))
126:         if plane:_append_edge(t,'CONTAINS','PLANE:'+plane,new_id,[rid])
127:         else:_append_edge(t,'CONTAINS','PRODUCT:ROOT',new_id,[rid])
128:     elif action=='INTENDED_FLOW':
129:         _keys(cmd,('action','src','dst'),('protocol',))
130:         src=_text(cmd['src'],'src');dst=_text(cmd['dst'],'dst')
131:         if src==dst:raise Rejected('Self flow unsupported in first slice')
132:         if src not in ids or dst not in ids or any(ids[i]['kind']!='IP_INSTANCE' for i in (src,dst)):
133:             raise Rejected('Flow endpoints must be nominated IP instance IDs')
134:         if any(e['kind']=='INTENDED_FLOW' and e['src']==src and e['dst']==dst for e in t['edges']):
135:             raise Rejected('Already recorded this intended flow')
136:         protocol=_optional(cmd.get('protocol'),'protocol')
137:         rid=_record(t,action,{'src':src,'dst':dst,'protocol':protocol})
138:         _append_edge(t,'INTENDED_FLOW',src,dst,[rid],{
139:             'intent_state':'CUSTOMER_DIRECTED_UNVERIFIED','protocol':protocol,
140:             'port_mapping':'UNKNOWN','compatibility':'NOT_EVALUATED'})
141:     elif action=='ADD_REQUIREMENT':
142:         _keys(cmd,('action','statement'))
143:         statement=_text(cmd['statement'],'statement',1500)
144:         rid=_record(t,action,{'statement':statement})
145:         nid=f'REQ:{sum(n["kind"]=="REQUIREMENT" for n in t["nodes"])+1:04d}'
146:         t['nodes'].append(_node(nid,'REQUIREMENT',statement[:80],[rid],{
147:             'original_statement':statement,'measure_definition':'NOT_PARSED',
148:             'customer_approved':False}))
149:         _append_edge(t,'CONSTRAINS',nid,'PRODUCT:ROOT',[rid],{'status':'DIRECTED_UNVERIFIED'})
150:     elif action=='PROPOSE_IP_REPLACEMENT':
151:         _keys(cmd,('action','ip_id','new_ip_name'))
152:         old=ids.get(cmd['ip_id'])
153:         if not old or old['kind']!='IP_INSTANCE':raise Rejected('IP instance does not exist')
154:         if old['data']['mandate']=='MANDATED':
155:             raise Rejected('MANDATED IP cannot be replaced or proposed for automatic substitution')
156:         name=_text(cmd['new_ip_name'],'new_ip_name')
157:         rid=_record(t,action,{'ip_id':cmd['ip_id'],'new_ip_name':name})
158:         nid=f'DECISION:{sum(n["kind"]=="DECISION" for n in t["nodes"])+1:04d}'
159:         t['nodes'].append(_node(nid,'DECISION',f'Explore replacement for {old["name"]}',[rid],{
160:            'existing_ip_ref':cmd['ip_id'],'suggested_name':name,'approval':'NONE'},
161:            origin='ENGINEERING_PROPOSAL',status='UNRESOLVED'))
162:         _append_edge(t,'RELATED_TO',nid,old['id'],[rid])
163:     else:raise Rejected('Unknown or unauthorized action: '+str(action))
164:     t['revision']+=1
165:     if t['maturity']=='SOURCE_INTAKE':t['maturity']='EXPLORATION'
166:     _check(t)
167:     return t
168: 
```

## src/engineering.py:67-126

```text
67: def scoped_dependency_fingerprint(
68:     sds: Dict[str, Any],
69:     scope_node_ids: List[str],
70: ) -> str:
71:     """Fingerprint scope and its directional upstream dependency closure.
72: 
73:     Canonical graph endpoints are src/dst; legacy from/to is read for historical
74:     fixtures only. Non-CONTAINS dependency edges flow from dependent to required
75:     input (src -> dst); CONTAINS flows from child to parent (dst -> src).
76:     Informational links do not expand dependency closure. Unknown edge kinds
77:     incident on any reachable node fail closed, including after expansion.
78:     """
79:     nodes_by_id = {n["id"]: n for n in sds.get("nodes", [])}
80:     edges = sds.get("edges", [])
81: 
82:     def endpoints(edge):
83:         return (edge.get("src", edge.get("from")),
84:                 edge.get("dst", edge.get("to")))
85: 
86:     closure: Set[str] = set(scope_node_ids)
87:     missing = closure - set(nodes_by_id)
88:     if missing:
89:         raise DependencyClosureError(f"Scope contains unknown nodes: {sorted(missing)}")
90: 
91:     changed = True
92:     while changed:
93:         changed = False
94:         for edge in edges:
95:             kind = edge.get("kind")
96:             src, dst = endpoints(edge)
97:             if kind in INFORMATIONAL_KINDS:
98:                 continue
99:             if kind not in KNOWN_DEPENDENCY_KINDS:
100:                 if src in closure or dst in closure:
101:                     raise DependencyClosureError(
102:                         f"Unknown dependency edge kind '{kind}' on reachable graph "
103:                         f"(edge {edge.get('id')})")
104:                 continue
105:             dependency = src if kind == "CONTAINS" and dst in closure else (
106:                 dst if kind != "CONTAINS" and src in closure else None)
107:             if dependency is not None and dependency not in closure:
108:                 if dependency not in nodes_by_id:
109:                     raise DependencyClosureError(
110:                         f"Dependency points to unknown node {dependency} (edge {edge.get('id')})")
111:                 closure.add(dependency)
112:                 changed = True
113: 
114:     for edge in edges:
115:         src, dst = endpoints(edge)
116:         if ((src in closure or dst in closure)
117:                 and edge.get("kind") not in KNOWN_DEPENDENCY_KINDS | INFORMATIONAL_KINDS):
118:             raise DependencyClosureError(
119:                 f"Unknown dependency edge kind '{edge.get('kind')}' on complete reachable graph "
120:                 f"(edge {edge.get('id')})")
121: 
122:     scoped_nodes = [copy.deepcopy(nodes_by_id[i]) for i in sorted(closure)]
123:     scoped_edges = [copy.deepcopy(edge) for edge in edges
124:                     if any(x in closure for x in endpoints(edge))]
125:     return sha256_hex({"scope_node_ids": sorted(closure), "nodes": scoped_nodes,
126:                        "edges": scoped_edges})
```

## src/engineering.py:86-126

```text
86:     closure: Set[str] = set(scope_node_ids)
87:     missing = closure - set(nodes_by_id)
88:     if missing:
89:         raise DependencyClosureError(f"Scope contains unknown nodes: {sorted(missing)}")
90: 
91:     changed = True
92:     while changed:
93:         changed = False
94:         for edge in edges:
95:             kind = edge.get("kind")
96:             src, dst = endpoints(edge)
97:             if kind in INFORMATIONAL_KINDS:
98:                 continue
99:             if kind not in KNOWN_DEPENDENCY_KINDS:
100:                 if src in closure or dst in closure:
101:                     raise DependencyClosureError(
102:                         f"Unknown dependency edge kind '{kind}' on reachable graph "
103:                         f"(edge {edge.get('id')})")
104:                 continue
105:             dependency = src if kind == "CONTAINS" and dst in closure else (
106:                 dst if kind != "CONTAINS" and src in closure else None)
107:             if dependency is not None and dependency not in closure:
108:                 if dependency not in nodes_by_id:
109:                     raise DependencyClosureError(
110:                         f"Dependency points to unknown node {dependency} (edge {edge.get('id')})")
111:                 closure.add(dependency)
112:                 changed = True
113: 
114:     for edge in edges:
115:         src, dst = endpoints(edge)
116:         if ((src in closure or dst in closure)
117:                 and edge.get("kind") not in KNOWN_DEPENDENCY_KINDS | INFORMATIONAL_KINDS):
118:             raise DependencyClosureError(
119:                 f"Unknown dependency edge kind '{edge.get('kind')}' on complete reachable graph "
120:                 f"(edge {edge.get('id')})")
121: 
122:     scoped_nodes = [copy.deepcopy(nodes_by_id[i]) for i in sorted(closure)]
123:     scoped_edges = [copy.deepcopy(edge) for edge in edges
124:                     if any(x in closure for x in endpoints(edge))]
125:     return sha256_hex({"scope_node_ids": sorted(closure), "nodes": scoped_nodes,
126:                        "edges": scoped_edges})
```

## src/engineering_units.py:278-285

```text
278:             for ref in node['data'].get(field, []):
279:                 target = by.get(ref)
280:                 if target is None:
281:                     flag('ERROR', 'EU_CU_DANGLING_REFERENCE', node['id'],
282:                          f'{field} references missing node {ref}')
283:                 elif target['kind'] not in allowed:
284:                     flag('ERROR', 'EU_CU_REFERENCE_KIND', node['id'],
285:                          f'{field} references {ref} ({target["kind"]}), expected {sorted(allowed)}')
```

## src/engineering_units.py:278-300

```text
278:             for ref in node['data'].get(field, []):
279:                 target = by.get(ref)
280:                 if target is None:
281:                     flag('ERROR', 'EU_CU_DANGLING_REFERENCE', node['id'],
282:                          f'{field} references missing node {ref}')
283:                 elif target['kind'] not in allowed:
284:                     flag('ERROR', 'EU_CU_REFERENCE_KIND', node['id'],
285:                          f'{field} references {ref} ({target["kind"]}), expected {sorted(allowed)}')
286: 
287:         boundary = node['data']['scope']
288:         for field in ('owns_refs', 'excludes_refs'):
289:             for ref in boundary.get(field, []):
290:                 target = by.get(ref)
291:                 if not target:
292:                     flag('ERROR', 'EU_CU_DANGLING_OWNERSHIP_REF', node['id'],
293:                          f'{field} references missing canonical object {ref}')
294:                 elif target['kind'] in NON_OWNABLE_KINDS:
295:                     flag('ERROR', 'EU_CU_INVALID_OWNERSHIP_KIND', node['id'],
296:                          f'{field} references non-ownable {ref} ({target["kind"]})')
297:         overlap = set(boundary.get('owns_refs', [])) & set(boundary.get('excludes_refs', []))
298:         for object_id in sorted(overlap):
299:             flag('ERROR', 'EU_CU_SCOPE_CONTRADICTION', node['id'],
300:                  f'{object_id} is simultaneously owned and excluded')
```

## src/engineering_units.py:302-377

```text
302:     for edge in edges:
303:         src = by.get(edge['src'])
304:         dst = by.get(edge['dst'])
305:         if not src or not dst:
306:             continue  # The parent SDS validator reports dangling graph endpoints.
307:         src_kind, dst_kind = src['kind'], dst['kind']
308: 
309:         if edge['kind'] == 'CONTAINS' and (src_kind in UNIT_KINDS or dst_kind in UNIT_KINDS):
310:             valid = (src_kind == 'COMPOSITION_UNIT' and dst_kind in UNIT_KINDS or
311:                      src_kind == 'PRODUCT' and dst_kind == 'COMPOSITION_UNIT')
312:             if not valid:
313:                 flag('ERROR', 'EU_CU_CONTAINMENT_KIND', edge['id'],
314:                      f'Illegal unit containment: {src_kind} -> {dst_kind}')
315:                 continue
316:             pair = (edge['src'], edge['dst'])
317:             if pair in membership_pairs:
318:                 flag('ERROR', 'EU_CU_DUPLICATE_MEMBERSHIP', edge['id'],
319:                      f'Already linked {edge["src"]} -> {edge["dst"]}')
320:             membership_pairs.add(pair)
321:             parents[edge['dst']].append(edge['src'])
322:             children[edge['src']].append(edge['dst'])
323: 
324:         if edge['kind'] == 'DEPENDS_ON' and src_kind in UNIT_KINDS and dst_kind in UNIT_KINDS:
325:             if edge['src'] == edge['dst']:
326:                 flag('ERROR', 'EU_CU_SELF_DEPENDENCY', edge['id'],
327:                      'A unit cannot depend on itself')
328: 
329:     for node in units:
330:         nid, kind = node['id'], node['kind']
331:         direct_parents = parents[nid]
332:         if kind == 'ENGINEERING_UNIT' and len(direct_parents) != 1:
333:             flag('ERROR', 'EU_PARENT_CU_REQUIRED', nid,
334:                  'Each EU must have exactly one CONTAINS parent CU')
335:         elif kind == 'COMPOSITION_UNIT' and len(direct_parents) > 1:
336:             flag('ERROR', 'CU_MULTIPLE_PARENTS', nid,
337:                  'A CU may have at most one parent CU/PRODUCT')
338:         if kind == 'COMPOSITION_UNIT' and not children[nid]:
339:             flag('BLOCKER', 'CU_EMPTY', nid,
340:                  'Composition unit has no member EU or child CU to integrate')
341: 
342:     # Strict type/parent checks above complement the SDS's existing general
343:     # CONTAINS cycle detector. Dependency cycles are unresolved engineering
344:     # obligations, not automatic authorization to collapse unit boundaries.
345:     dependency_children: dict[str, set[str]] = defaultdict(set)
346:     for edge in edges:
347:         if edge['kind'] == 'DEPENDS_ON' and edge['src'] in by and edge['dst'] in by:
348:             if by[edge['src']]['kind'] in UNIT_KINDS and by[edge['dst']]['kind'] in UNIT_KINDS:
349:                 dependency_children[edge['src']].add(edge['dst'])
350: 
351:     visiting: set[str] = set()
352:     visited: set[str] = set()
353:     reported: set[str] = set()
354: 
355:     def walk_dependency(node_id: str) -> None:
356:         if node_id in visited:
357:             return
358:         if node_id in visiting:
359:             if node_id not in reported:
360:                 flag('BLOCKER', 'EU_CU_DEPENDENCY_CYCLE', node_id,
361:                      'Cross-unit dependency cycle needs explicit CU contract resolution')
362:                 reported.add(node_id)
363:             return
364:         visiting.add(node_id)
365:         for dep in sorted(dependency_children.get(node_id, ())):
366:             walk_dependency(dep)
367:         visiting.remove(node_id)
368:         visited.add(node_id)
369: 
370:     for unit in sorted(units, key=lambda n: n['id']):
371:         walk_dependency(unit['id'])
372: 
373:     for object_id, owners in _ownership_conflicts(sds):
374:         flag('BLOCKER', 'EU_EXCLUSIVE_OWNERSHIP_CONFLICT', ','.join(owners),
375:              f'Canonical object {object_id} has incompatible exclusive EU owners: {owners}')
376: 
377:     return issues
```

## src/engineering_units.py:342-371

```text
342:     # Strict type/parent checks above complement the SDS's existing general
343:     # CONTAINS cycle detector. Dependency cycles are unresolved engineering
344:     # obligations, not automatic authorization to collapse unit boundaries.
345:     dependency_children: dict[str, set[str]] = defaultdict(set)
346:     for edge in edges:
347:         if edge['kind'] == 'DEPENDS_ON' and edge['src'] in by and edge['dst'] in by:
348:             if by[edge['src']]['kind'] in UNIT_KINDS and by[edge['dst']]['kind'] in UNIT_KINDS:
349:                 dependency_children[edge['src']].add(edge['dst'])
350: 
351:     visiting: set[str] = set()
352:     visited: set[str] = set()
353:     reported: set[str] = set()
354: 
355:     def walk_dependency(node_id: str) -> None:
356:         if node_id in visited:
357:             return
358:         if node_id in visiting:
359:             if node_id not in reported:
360:                 flag('BLOCKER', 'EU_CU_DEPENDENCY_CYCLE', node_id,
361:                      'Cross-unit dependency cycle needs explicit CU contract resolution')
362:                 reported.add(node_id)
363:             return
364:         visiting.add(node_id)
365:         for dep in sorted(dependency_children.get(node_id, ())):
366:             walk_dependency(dep)
367:         visiting.remove(node_id)
368:         visited.add(node_id)
369: 
370:     for unit in sorted(units, key=lambda n: n['id']):
371:         walk_dependency(unit['id'])
```

## src/engineering_units.py:373-375

```text
373:     for object_id, owners in _ownership_conflicts(sds):
374:         flag('BLOCKER', 'EU_EXCLUSIVE_OWNERSHIP_CONFLICT', ','.join(owners),
375:              f'Canonical object {object_id} has incompatible exclusive EU owners: {owners}')
```

## src/exact_integration.py:45-94

```text
45:         if n is None:
46:             continue  # existing scope validation governs nonexistent nodes
47:         data = n.get('data') or {}
48:         profile = data.get('integration_contract_profile')
49:         if profile is None:
50:             continue
51:         if profile != PROFILE or n.get('kind') not in ('BLOCK','SUBSYSTEM'):
52:             record(nid, 'integration_profile', [f'Unsupported integration profile/kind: {profile} on {n.get("kind")}'])
53:             continue
54:         contract = data.get('exact_integration_contract')
55:         if not isinstance(contract, dict):
56:             record(nid, 'integration_profile', ['exact_integration_contract object required'])
57:             continue
58:         expected = {'required_port_ids','ip_instance_ids','clock_domain_ref',
59:                     'reset_domain_ref','address_region_ids','address_map_policy'}
60:         unknown = set(contract)-expected
61:         if unknown:
62:             record(nid,'integration_profile',[f'Unsupported integration contract keys: {sorted(unknown)}'])
63:         # IP binding pinned to exact contract object and reference to an actual
64:         # imported supplier/license source, not just BOUND status.
65:         errors=[]
66:         ids = contract.get('ip_instance_ids')
67:         if not isinstance(ids, list):
68:             errors.append('ip_instance_ids must be explicit, may be empty for IP-free subsystem')
69:             ids=[]
70:         if len(ids)!=len(set(ids)):
71:             errors.append('duplicate IP instance in integration inventory')
72:         actual = sorted(e.get('dst') for e in edges if e.get('kind')=='CONTAINS' and e.get('src')==nid
73:                         and nodes.get(e.get('dst'),{}).get('kind')=='IP_INSTANCE')
74:         if sorted(ids)!=actual:
75:             errors.append('ip_instance_ids must equal actual contained IP inventory')
76:         for ip_id in ids:
77:             ip=nodes.get(ip_id,{})
78:             d=ip.get('data') or {}
79:             cref=d.get('contract_ref')
80:             cnode=nodes.get(cref, {})
81:             cd=cnode.get('data') or {}
82:             if ip.get('kind')!='IP_INSTANCE' or cnode.get('kind')!='IP_CONTRACT':
83:                 errors.append(f'{ip_id}: missing typed IP_INSTANCE/IP_CONTRACT link')
84:                 continue
85:             if not all(_s(cd.get(k)) for k in ('vendor','version','configuration','rights_source_ref','views_manifest_sha256')):
86:                 errors.append(f'{ip_id}: IP contract must pin vendor/version/configuration, rights source and views digest')
87:             if cd.get('rights_source_ref') not in sources:
88:                 errors.append(f'{ip_id}: rights_source_ref must refer to a cataloged supplier/license source')
89:             digest=cd.get('views_manifest_sha256','')
90:             if not (isinstance(digest,str) and len(digest)==64 and all(x in '0123456789abcdefABCDEF' for x in digest)):
91:                 errors.append(f'{ip_id}: views_manifest_sha256 must be a SHA-256 hex digest')
92:             if not _s(d.get('vendor')) or not _s(d.get('version')) or (d.get('vendor'),d.get('version'))!=(cd.get('vendor'),cd.get('version')):
93:                 errors.append(f'{ip_id}: nominated instance vendor/version conflicts with pinned IP contract')
94:         record(nid,'ip_qualified_definition',errors)
```

## src/exact_integration.py:63-94

```text
63:         # IP binding pinned to exact contract object and reference to an actual
64:         # imported supplier/license source, not just BOUND status.
65:         errors=[]
66:         ids = contract.get('ip_instance_ids')
67:         if not isinstance(ids, list):
68:             errors.append('ip_instance_ids must be explicit, may be empty for IP-free subsystem')
69:             ids=[]
70:         if len(ids)!=len(set(ids)):
71:             errors.append('duplicate IP instance in integration inventory')
72:         actual = sorted(e.get('dst') for e in edges if e.get('kind')=='CONTAINS' and e.get('src')==nid
73:                         and nodes.get(e.get('dst'),{}).get('kind')=='IP_INSTANCE')
74:         if sorted(ids)!=actual:
75:             errors.append('ip_instance_ids must equal actual contained IP inventory')
76:         for ip_id in ids:
77:             ip=nodes.get(ip_id,{})
78:             d=ip.get('data') or {}
79:             cref=d.get('contract_ref')
80:             cnode=nodes.get(cref, {})
81:             cd=cnode.get('data') or {}
82:             if ip.get('kind')!='IP_INSTANCE' or cnode.get('kind')!='IP_CONTRACT':
83:                 errors.append(f'{ip_id}: missing typed IP_INSTANCE/IP_CONTRACT link')
84:                 continue
85:             if not all(_s(cd.get(k)) for k in ('vendor','version','configuration','rights_source_ref','views_manifest_sha256')):
86:                 errors.append(f'{ip_id}: IP contract must pin vendor/version/configuration, rights source and views digest')
87:             if cd.get('rights_source_ref') not in sources:
88:                 errors.append(f'{ip_id}: rights_source_ref must refer to a cataloged supplier/license source')
89:             digest=cd.get('views_manifest_sha256','')
90:             if not (isinstance(digest,str) and len(digest)==64 and all(x in '0123456789abcdefABCDEF' for x in digest)):
91:                 errors.append(f'{ip_id}: views_manifest_sha256 must be a SHA-256 hex digest')
92:             if not _s(d.get('vendor')) or not _s(d.get('version')) or (d.get('vendor'),d.get('version'))!=(cd.get('vendor'),cd.get('version')):
93:                 errors.append(f'{ip_id}: nominated instance vendor/version conflicts with pinned IP contract')
94:         record(nid,'ip_qualified_definition',errors)
```

## src/exact_integration.py:85-94

```text
85:             if not all(_s(cd.get(k)) for k in ('vendor','version','configuration','rights_source_ref','views_manifest_sha256')):
86:                 errors.append(f'{ip_id}: IP contract must pin vendor/version/configuration, rights source and views digest')
87:             if cd.get('rights_source_ref') not in sources:
88:                 errors.append(f'{ip_id}: rights_source_ref must refer to a cataloged supplier/license source')
89:             digest=cd.get('views_manifest_sha256','')
90:             if not (isinstance(digest,str) and len(digest)==64 and all(x in '0123456789abcdefABCDEF' for x in digest)):
91:                 errors.append(f'{ip_id}: views_manifest_sha256 must be a SHA-256 hex digest')
92:             if not _s(d.get('vendor')) or not _s(d.get('version')) or (d.get('vendor'),d.get('version'))!=(cd.get('vendor'),cd.get('version')):
93:                 errors.append(f'{ip_id}: nominated instance vendor/version conflicts with pinned IP contract')
94:         record(nid,'ip_qualified_definition',errors)
```

## src/golden_readiness.py:100-135

```text
100:     # v1.0: specification review and implementation verification closure are
101:     # different milestones. This Golden SDS *specification* gate requires the
102:     # former; it must NEVER claim the latter based on review records alone.
103:     try:
104:         from authority import _evidence_kinds_for_scope
105:         evidence_kinds = _evidence_kinds_for_scope(sds, scope_node_ids)
106:     except Exception:
107:         evidence_kinds = set()
108:     spec_review_closed = {'review', 'definition_complete'} <= evidence_kinds
109:     verification_evidenced = 'verification' in evidence_kinds
110:     record('G06_INDEPENDENT_VERIFICATION', spec_review_closed,
111:            f'Specification Review={"PASS" if spec_review_closed else "BLOCKED"} '
112:            '(scope-bound review and definition_complete evidence); '
113:            f'Verification Closure={"EVIDENCE_RECORDED" if verification_evidenced else "NOT_CLAIMED"} '
114:            '(separate implementation activity, not inferred from spec review)')
115: 
116:     try:
117:         from authority import is_scope_authorized
118:         authorized, reason = is_scope_authorized(sds, 'PRODUCT_INTENT', scope_node_ids)
119:     except Exception as exc:
120:         authorized, reason = False, f'authority check unavailable: {exc}'
121:     record('G07_ACCEPTANCE_AND_AUTHORITY',
122:            authorized and sds.get('authorizations', {}).get('customer_approved') is True,
123:            f'Validated PRODUCT_INTENT scope authority and customer approval required; {reason}')
124: 
125:     # No direct mutation of authority flags, decisions or SDS maturity occurs.
126:     return {'status': 'READY_FOR_GOLDEN_REVIEW' if all(
127:                 f.status == 'PASS' for f in findings) else 'NOT_READY',
128:             'items': [asdict(f) for f in findings],
129:             'evidence_dimensions': {
130:                 'specification_review': 'PASS' if spec_review_closed else 'BLOCKED',
131:                 'verification_closure': ('EVIDENCE_RECORDED' if verification_evidenced
132:                                          else 'NOT_CLAIMED'),
133:             },
134:             'approval_flags': dict(sds.get('authorizations') or {}),
135:             'required_profile_ids': list(required_profile_ids)}
```

## src/golden_readiness.py:45-63

```text
45:     profiles = evaluate_obligations(sds, scope_node_ids,
46:                                     required_profile_ids=required_profile_ids)
47:     pins = required_profile_digests or {}
48:     available = {
49:         profile.get('profile_id'): hashlib.sha256(path.read_bytes()).hexdigest()
50:         for path in sorted(PROFILE_DIR.glob('*.json'))
51:         for profile in [json.loads(path.read_text(encoding='utf-8'))]
52:     }
53:     pinned = bool(required_profile_ids) and all(
54:         pins.get(pid) and pins[pid] == available.get(pid) for pid in required_profile_ids)
55:     record('G02_OBLIGATION_INVENTORY', profiles.status == 'PASS'
56:            and bool(profiles.profiles) and pinned,
57:            f'{profiles.status}; pinned={pinned}; {len(profiles.checked)} slots; '
58:            f'missing: {[f.obligation_id for f in profiles.findings]}')
59: 
60:     complete = evaluate_implementation_completeness(sds, scope_node_ids)
61:     record('G03_STRUCTURAL_AND_SEMANTIC_CONTRACT', not complete.blockers,
62:            f'{len(complete.blockers)} completeness/semantic blocker(s): '
63:            f'{[f.area for f in complete.blockers]}')
```

## src/golden_readiness.py:65-70

```text
65:     sources = sds.get('source_catalog') or []
66:     sources_pinned = bool(sources) and all(
67:         x.get('verification') == 'FULL_FILE_VERIFIED' and
68:         x.get('source_sha256') and x.get('revision') for x in sources)
69:     record('G04_PROVENANCE_AND_BASELINE', sources_pinned and bool(sds.get('intake')),
70:            'Requires verified immutable source bytes, provenance and authoritative intake')
```

## src/golden_readiness.py:72-98

```text
72:     # v1.0: coverage is scoped. Global coverage flags describe an overall
73:     # source-intake snapshot and must not be imposed wholesale on a bounded EU.
74:     # Eligible exclusions reuse the existing PRODUCT_INTENT authority check.
75:     applicable = [f for f in complete.findings if
76:                   f.area in IMPLEMENTATION_CONTRACT_AREAS]
77:     closed_areas = {f.area for f in applicable if f.severity in
78:                     ('SATISFIED', 'EXCLUDED')}
79:     missing_areas = sorted(set(IMPLEMENTATION_CONTRACT_AREAS) - closed_areas)
80:     authorized = _authorized_exclusions(sds, set(scope_node_ids))
81:     claimed_exclusions = [n for n in sds.get('nodes', []) if
82:                           n.get('kind') == 'CONTRACT_EXCLUSION' or
83:                           (n.get('data') or {}).get('contract_exclusion')]
84:     unauthorized_claims = []
85:     for node in claimed_exclusions:
86:         d = node.get('data') or {}
87:         declared_scope = set(d.get('scope_node_ids') or [])
88:         if declared_scope and not declared_scope.intersection(scope_node_ids):
89:             continue
90:         if (authorized.get(d.get('area')) or {}).get('id') != node.get('id'):
91:             unauthorized_claims.append(node.get('id'))
92:     scoped_closed = (profiles.status == 'PASS' and not missing_areas and
93:                      not any(f.severity == 'BLOCKER' for f in applicable) and
94:                      not unauthorized_claims)
95:     record('G05_COVERAGE_AND_EXCLUSIONS', scoped_closed,
96:            f'Applicable areas closed: {sorted(closed_areas)}; missing: {missing_areas}; '
97:            f'uncleared exclusion claims: {unauthorized_claims}; '
98:            'global intake coverage flags are not a scope-specific closure test')
```

## src/governor_g1.py:1-9

```text
1: """G1 research governor: a non-dispatching, SDS-pinned activity control simulator.
2: 
3: The canonical SDS, scoped grants, and work-package projections remain the only
4: engineering authority. G1 owns ephemeral execution states, not design facts.
5: 
6: Stage policies supplied here are *simulation inputs*, not an authenticated SDS
7: source. Until stage profiles are actually governed and qualified in SDS, G1 may
8: simulate state transitions but cannot authorize a real engineering job.
9: """
```

## src/governor_g1.py:156-210

```text
156:     def register_unit_activity(self, unit_id: str, activity: str, unit_revision: str, *,
157:                                scope_node_ids: List[str], stage_contract_id: Optional[str] = None,
158:                                simulation_policy: Optional[StagePolicy] = None,
159:                                simulation_only_ack: bool = False,
160:                                supersedes: Optional[UnitActivityKey] = None) -> Dict[str, Any]:
161:         """Register an EU-scoped tuple on G1; never authorizes execution by itself.
162: 
163:         Real governed registration requires a pinned SDS stage contract. The
164:         simulation-policy path is explicitly opt-in and remains non-dispatching.
165:         A new revision of an existing EU/stage must identify its predecessor.
166:         """
167:         key = UnitActivityKey(unit_id, activity, unit_revision)
168:         by = {n['id']: n for n in self._sds.get('nodes', [])}
169:         if by.get(unit_id, {}).get('kind') != 'ENGINEERING_UNIT':
170:             raise GovernorError('Tuple unit must be a canonical SDS ENGINEERING_UNIT')
171:         if not isinstance(scope_node_ids, list) or unit_id not in scope_node_ids:
172:             raise GovernorError('EU tuple scope must include the canonical unit')
173:         if key in self.unit_activity_index:
174:             raise GovernorError('Duplicate unit/activity/revision tuple')
175:         predecessors = [k for k in self.unit_activity_index
176:                         if k.unit_id == unit_id and k.activity == activity and k != key]
177:         if predecessors and (supersedes not in predecessors):
178:             raise GovernorError('A new same-unit/stage revision requires an exact predecessor pin')
179:         if not predecessors and supersedes is not None:
180:             raise GovernorError('Unknown predecessor tuple')
181:         if supersedes is not None and supersedes in self.unit_activity_successors:
182:             raise GovernorError('Predecessor tuple already superseded; branch requires separate governance')
183:         if (stage_contract_id is None) == (simulation_policy is None):
184:             raise GovernorError('Specify exactly one governed contract or simulation policy')
185:         if simulation_policy is not None:
186:             if not simulation_only_ack or not isinstance(simulation_policy, StagePolicy):
187:                 raise GovernorError('Explicit non-dispatching simulation acknowledgement required')
188:             if simulation_policy.activity != activity:
189:                 raise GovernorError('Tuple stage and policy mismatch')
190:         ident = 'EU-TUPLE:' + sha256_hex([key.unit_id, key.activity, key.revision])
191:         if stage_contract_id is not None:
192:             self.register_governed(ident, scope_node_ids, stage_contract_id=stage_contract_id, activity=activity)
193:         else:
194:             self.register(ident, scope_node_ids, simulation_policy)
195:         self.activities[ident].unit_key = key
196:         self.unit_activity_index[key] = ident
197:         if supersedes is not None:
198:             self.unit_activity_successors[supersedes] = key
199:         self._emit(ident, 'UNIT_TUPLE_REGISTERED', unit_id=unit_id, activity=activity,
200:                    unit_revision=unit_revision, supersedes=repr(supersedes))
201:         if supersedes is not None:
202:             old_id = self.unit_activity_index[supersedes]
203:             # A frozen accepted revision remains pinned and usable for old
204:             # baselines. PROVISIONAL/in-progress output is not immutable.
205:             if self.activities[old_id].state != 'ACCEPTED':
206:                 self._stale_with_dependents({old_id}, 'UPSTREAM_REVISION_ADVANCED')
207:             else:
208:                 self._emit(old_id, 'ACCEPTED_REVISION_PRESERVED', new_tuple=ident)
209:         return self.snapshot(ident)
210: 
```

## src/governor_g1.py:217-231

```text
217:     def publish_unit_output(self, key: UnitActivityKey, artifact_digest: str) -> Dict[str, Any]:
218:         """Pin a model output by full content digest; revisions are write-once."""
219:         ident, act = self._require_unit(key)
220:         if act.state not in {'PROVISIONAL', 'ACCEPTED'}:
221:             raise GovernorError('Output publication requires PROVISIONAL or ACCEPTED tuple')
222:         self._check_required_upstreams(act)
223:         self._check_leases(act)
224:         if not isinstance(artifact_digest, str) or not FULL_SHA256.fullmatch(artifact_digest):
225:             raise GovernorError('Full lowercase sha256 artifact digest required')
226:         if act.artifact_digest and act.artifact_digest != artifact_digest:
227:             raise GovernorError('Output changed within pinned activity revision')
228:         if not act.artifact_digest:
229:             act.artifact_digest = artifact_digest
230:             self._emit(ident, 'UNIT_OUTPUT_PINNED', artifact_digest=artifact_digest)
231:         return self.snapshot(ident)
```

## src/governor_g1.py:233-272

```text
233:     def declare_provisional_lease(self, consumer: UnitActivityKey, upstream: UnitActivityKey,
234:                                   assumption_id: str) -> Dict[str, Any]:
235:         """Pin an upstream output/assumption; no implicit cross-EU authority."""
236:         consumer_id, downstream = self._require_unit(consumer)
237:         upstream_id, supplier = self._require_unit(upstream)
238:         if consumer == upstream:
239:             raise GovernorError('Self-dependency lease forbidden')
240:         if downstream.state not in {'IN_PROGRESS', 'PROVISIONAL'} or not downstream.policy.allow_provisional:
241:             raise GovernorError('Consumer must be executing under provisional policy')
242:         if supplier.state not in {'PROVISIONAL', 'ACCEPTED'} or not supplier.artifact_digest:
243:             raise GovernorError('Upstream must expose a pinned provisional/accepted output')
244:         if not isinstance(assumption_id, str) or not assumption_id.strip():
245:             raise GovernorError('Explicit assumption ID required')
246:         if downstream.artifact_digest:
247:             raise GovernorError('Cannot change assumptions after consumer output is pinned')
248:         if any(x.assumption_id == assumption_id for x in downstream.provisional_leases):
249:             raise GovernorError('Duplicate downstream assumption ID')
250:         if consumer.unit_id != upstream.unit_id:
251:             if not any(e.get('kind') == 'DEPENDS_ON' and e.get('src') == consumer.unit_id
252:                        and e.get('dst') == upstream.unit_id for e in self._sds.get('edges', [])):
253:                 raise GovernorError('Cross-EU lease requires canonical consumer-to-supplier DEPENDS_ON')
254:         elif consumer.activity == upstream.activity:
255:             raise GovernorError('Same-EU same-stage lease requires separate revision activity contract')
256:         # Reject a cycle through existing exact runtime lease pins.
257:         pending = [upstream_id]
258:         visited = set()
259:         while pending:
260:             cursor = pending.pop()
261:             if cursor == consumer_id:
262:                 raise GovernorError('Provisional lease cycle')
263:             if cursor in visited:
264:                 continue
265:             visited.add(cursor)
266:             pending.extend(self.unit_activity_index[l.upstream]
267:                            for l in self.activities[cursor].provisional_leases)
268:         lease = ProvisionalLease(upstream, supplier.artifact_digest, assumption_id)
269:         downstream.provisional_leases.append(lease)
270:         self._emit(consumer_id, 'PROVISIONAL_LEASE_PINNED', upstream=repr(upstream),
271:                    upstream_artifact_digest=lease.artifact_digest, assumption_id=assumption_id)
272:         return self.snapshot(consumer_id)
```

## src/governor_g1.py:274-295

```text
274:     def _lease_impact(self, roots: set[str]) -> set[str]:
275:         """Transitive dependent tuples only; independent stages stay untouched."""
276:         affected = set(roots)
277:         while True:
278:             additions = {ident for ident, act in self.activities.items() if ident not in affected
279:                          and any(self.unit_activity_index[lease.upstream] in affected
280:                                  for lease in act.provisional_leases)}
281:             if not additions:
282:                 return affected
283:             affected.update(additions)
284: 
285:     def _stale_with_dependents(self, roots: set[str], reason: str) -> set[str]:
286:         affected = self._lease_impact(roots)
287:         for ident in sorted(affected):
288:             act = self.activities[ident]
289:             cause = reason if ident in roots else 'UPSTREAM_LEASE_INVALIDATED'
290:             if act.state != 'STALE':
291:                 act.state = 'STALE'
292:                 act.blockers = sorted(set(act.blockers + ['RECONCILIATION_REQUIRED']))
293:                 act.stale_reasons = sorted(set(act.stale_reasons + [cause]))
294:                 self._emit(ident, 'UNIT_ACTIVITY_STALE', reason=cause)
295:         return affected
```

## src/governor_g1.py:285-304

```text
285:     def _stale_with_dependents(self, roots: set[str], reason: str) -> set[str]:
286:         affected = self._lease_impact(roots)
287:         for ident in sorted(affected):
288:             act = self.activities[ident]
289:             cause = reason if ident in roots else 'UPSTREAM_LEASE_INVALIDATED'
290:             if act.state != 'STALE':
291:                 act.state = 'STALE'
292:                 act.blockers = sorted(set(act.blockers + ['RECONCILIATION_REQUIRED']))
293:                 act.stale_reasons = sorted(set(act.stale_reasons + [cause]))
294:                 self._emit(ident, 'UNIT_ACTIVITY_STALE', reason=cause)
295:         return affected
296: 
297:     def invalidate_unit_activity(self, key: UnitActivityKey, *, reason: str) -> Dict[str, Any]:
298:         """Explicit source invalidation; never mutate an SDS node or output bytes."""
299:         ident, _ = self._require_unit(key)
300:         if not isinstance(reason, str) or not reason.strip():
301:             raise GovernorError('Recorded invalidation reason required')
302:         changed = self._stale_with_dependents({ident}, reason)
303:         return {'stale_activity_ids': sorted(changed), 'dispatch_authorized': False,
304:                 'sds_mutated': False}
```

## src/governor_g1.py:306-316

```text
306:     def _check_leases(self, act: Activity, *, require_accepted: bool = False) -> None:
307:         if not act.unit_key:
308:             return
309:         for lease in act.provisional_leases:
310:             upstream_id, supplier = self._require_unit(lease.upstream)
311:             if (supplier.state not in {'PROVISIONAL', 'ACCEPTED'}
312:                     or supplier.artifact_digest != lease.artifact_digest):
313:                 self._stale_with_dependents({upstream_id}, 'UPSTREAM_PIN_INVALID')
314:                 raise GovernorError('Pinned upstream lease invalidated')
315:             if require_accepted and supplier.state != 'ACCEPTED':
316:                 raise GovernorError('Upstream lease remains provisional; acceptance blocked')
```

## src/governor_g1.py:306-329

```text
306:     def _check_leases(self, act: Activity, *, require_accepted: bool = False) -> None:
307:         if not act.unit_key:
308:             return
309:         for lease in act.provisional_leases:
310:             upstream_id, supplier = self._require_unit(lease.upstream)
311:             if (supplier.state not in {'PROVISIONAL', 'ACCEPTED'}
312:                     or supplier.artifact_digest != lease.artifact_digest):
313:                 self._stale_with_dependents({upstream_id}, 'UPSTREAM_PIN_INVALID')
314:                 raise GovernorError('Pinned upstream lease invalidated')
315:             if require_accepted and supplier.state != 'ACCEPTED':
316:                 raise GovernorError('Upstream lease remains provisional; acceptance blocked')
317: 
318:     def _check_required_upstreams(self, act: Activity) -> None:
319:         """Prevent unleased provisional output on canonical EU dependencies."""
320:         if not act.unit_key:
321:             return
322:         by = {n['id']: n for n in self._sds.get('nodes', [])}
323:         required = {e['dst'] for e in self._sds.get('edges', [])
324:                     if e.get('kind') == 'DEPENDS_ON' and e.get('src') == act.unit_key.unit_id
325:                     and by.get(e.get('dst'), {}).get('kind') == 'ENGINEERING_UNIT'}
326:         pinned = {lease.upstream.unit_id for lease in act.provisional_leases}
327:         if not required.issubset(pinned):
328:             raise GovernorError('Provisional EU output requires pinned leases for upstream EU dependencies: '
329:                                 + ', '.join(sorted(required - pinned)))
```

## src/governor_g1.py:331-345

```text
331:     def _check_governed_pin(self,act:Activity)->Dict[str,Any]:
332:         if not act.governed_contract:raise GovernorError('SDS stage contract not bound')
333:         c=act.governed_contract['contract']
334:         try:
335:             current=project_stage_contract(self._sds,contract_id=c['id'],
336:                 scope_node_ids=list(act.scope_node_ids),activity=act.policy.activity,
337:                 expected_revision=self._revision,expected_engineering_digest=self._digest)
338:         except (StageContractError, Exception) as exc:
339:             act.state='STALE';raise GovernorError('SDS stage contract stale: '+str(exc)) from exc
340:         if current['contract_digest']!=act.governed_contract['contract_digest']:
341:             act.state='STALE';raise GovernorError('SDS stage contract changed')
342:         if self._package(act)['governance']['state']!='SPECIFICATION_ELIGIBLE':
343:             act.state='STALE';raise GovernorError('SDS work package authority/readiness invalid')
344:         return current
345: 
```

## src/governor_g1.py:346-376

```text
346:     def _validate_governed_evidence(self,act:Activity, evidence:Dict[str,Dict[str,Any]], phase:str):
347:         c=self._check_governed_pin(act)
348:         obligations=c['contract'][phase+'_obligations']
349:         if not isinstance(evidence,dict) or set(evidence)!={x['id'] for x in obligations}:
350:             raise GovernorError('Missing, extra or duplicate SDS-stage evidence obligation')
351:         for item in obligations:
352:             ref=evidence[item['id']]
353:             if not isinstance(ref,dict):raise GovernorError('Evidence record must be structured')
354:             required={'evidence_ref','evidence_kind','result','artifact_digest','tool_version',
355:                       'execution_context','sds_revision','sds_engineering_digest',
356:                       'scope_fingerprint','stage_contract_digest'}
357:             if not required.issubset(ref):raise GovernorError('Incomplete pinned stage evidence record')
358:             if any(not isinstance(ref[k],str) or not ref[k].strip() for k in
359:                    ('evidence_ref','evidence_kind','artifact_digest','tool_version','execution_context')):
360:                 raise GovernorError('Missing evidence provenance/execution fields')
361:             if (ref['evidence_kind']!=item['evidence_kind']
362:                     or ref['sds_revision']!=self._revision
363:                     or ref['sds_engineering_digest']!=self._digest
364:                     or ref['scope_fingerprint']!=c['scope_fingerprint']
365:                     or ref['stage_contract_digest']!=c['contract_digest']):
366:                 raise GovernorError('Evidence does not match required SDS stage contract and revision')
367:             if len(ref['artifact_digest'])!=64 or any(x not in '0123456789abcdef' for x in ref['artifact_digest']):
368:                 raise GovernorError('Artifact digest must be a SHA-256 hex string')
369:             try:
370:                 evaluate_metric_report(item['acceptance_rule'], ref, item['evidence_kind'])
371:                 if isinstance(item['acceptance_rule'],dict) and item['acceptance_rule'].get('type')=='CONDITION_MATRIX':
372:                     verify_report_attestation(ref,self._evidence_trust_store)
373:             except (EvidenceMetricError,AttestationError) as exc:
374:                 raise GovernorError('SDS stage metric evidence rejected: '+str(exc)) from exc
375:         return copy.deepcopy(evidence)
376: 
```

## src/governor_g1.py:400-421

```text
400:     def accept_governed(self,activity_id:str,review:Dict[str,Any]):
401:         act=self._get(activity_id)
402:         if not act.governed_contract or act.state!='UNDER_REVIEW':
403:             raise GovernorError('SDS-governed acceptance requires UNDER_REVIEW')
404:         self._check_required_upstreams(act)
405:         self._check_leases(act, require_accepted=True)
406:         current=self._check_governed_pin(act)
407:         if not isinstance(review,dict):raise GovernorError('Reviewer record required')
408:         required={'review_id','reviewer_role','decision','sds_revision','sds_engineering_digest',
409:                   'stage_contract_digest','exit_evidence_digests'}
410:         if not required.issubset(review) or not isinstance(review['review_id'],str) or not review['review_id'].strip():
411:             raise GovernorError('Reviewer record incomplete')
412:         if (review['reviewer_role']!=current['contract']['reviewer_role']
413:                 or review['decision']!='APPROVE'
414:                 or review['sds_revision']!=self._revision
415:                 or review['sds_engineering_digest']!=self._digest
416:                 or review['stage_contract_digest']!=current['contract_digest']
417:                 or review['exit_evidence_digests']!=act.exit_evidence):
418:             raise GovernorError('Reviewer decision not applicable to current SDS stage/evidence')
419:         act.state='ACCEPTED';self._emit(activity_id,'SDS_GOVERNED_SIMULATED_ACCEPTANCE',review_id=review['review_id'])
420:         return self.snapshot(activity_id)
421: 
```

## src/governor_g1.py:422-442

```text
422:     def qualify_entry(self, activity_id: str, evidence: Dict[str,str], *, simulation_policy_ack: bool=False):
423:         act=self._get(activity_id)
424:         if act.governed_contract: raise GovernorError('SDS-governed activity requires qualify_entry_governed')
425:         if act.state != 'BLOCKED':
426:             raise GovernorError('Entry qualification requires BLOCKED; STALE needs a new pinned approved SDS baseline')
427:         pkg=self._package(act)
428:         if pkg['governance']['state']!='SPECIFICATION_ELIGIBLE':
429:             raise GovernorError('Current SDS scope is blocked or authorization invalid')
430:         if scoped_dependency_fingerprint(self._sds,list(act.scope_node_ids))!=act.scope_fingerprint:
431:             raise GovernorError('Scope dependency fingerprint changed')
432:         if not simulation_policy_ack:
433:             raise GovernorError('Simulation-only stage policy must be acknowledged')
434:         required=set(act.policy.entry_evidence)
435:         if set(evidence)!=required or any(not isinstance(v,str) or not v.strip() for v in evidence.values()):
436:             raise GovernorError('Missing or unspecified entry evidence references')
437:         act.entry_evidence=copy.deepcopy(evidence)
438:         act.blockers=['NON_DISPATCHING_RESEARCH_SIMULATION']
439:         act.state='AUTHORIZED'
440:         self._emit(activity_id,'ENTRY_QUALIFIED_SIMULATED',stage=act.policy.activity)
441:         return self.snapshot(activity_id)
442: 
```

## src/governor_g1.py:47-104

```text
47: class ProvisionalLease:
48:     """Exact upstream runtime output pin and explicit downstream assumption."""
49:     upstream: UnitActivityKey
50:     artifact_digest: str
51:     assumption_id: str
52: 
53: @dataclass(frozen=True)
54: class StagePolicy:
55:     """Non-authoritative test policy; never grants real dispatch rights."""
56:     activity: str
57:     entry_evidence: Tuple[str, ...]
58:     exit_evidence: Tuple[str, ...]
59:     allow_provisional: bool = False
60: 
61:     def __post_init__(self):
62:         if self.activity not in STAGES:
63:             raise GovernorError('Unknown activity')
64:         if not self.entry_evidence or not self.exit_evidence:
65:             raise GovernorError('Entry and exit evidence obligations must be declared')
66:         if any(not isinstance(x, str) or not x for x in self.entry_evidence + self.exit_evidence):
67:             raise GovernorError('Evidence obligation IDs must be nonempty strings')
68:         if len(set(self.entry_evidence)) != len(self.entry_evidence) or len(set(self.exit_evidence)) != len(self.exit_evidence):
69:             raise GovernorError('Duplicate evidence obligations')
70: 
71: @dataclass
72: class Activity:
73:     activity_id: str
74:     scope_node_ids: Tuple[str, ...]
75:     policy: StagePolicy
76:     state: str = 'BLOCKED'
77:     package_digest: str = ''
78:     engineering_digest: str = ''
79:     scope_fingerprint: str = ''
80:     entry_evidence: Dict[str, str] = field(default_factory=dict)
81:     exit_evidence: Dict[str, str] = field(default_factory=dict)
82:     blockers: List[str] = field(default_factory=list)
83:     governed_contract: Dict[str,Any] = field(default_factory=dict)
84:     unit_key: Optional[UnitActivityKey] = None
85:     artifact_digest: str = ''
86:     provisional_leases: List[ProvisionalLease] = field(default_factory=list)
87:     stale_reasons: List[str] = field(default_factory=list)
88: 
89: class GovernorG1:
90:     """In-memory controlled lifecycle simulator; no external actions, no dispatch.
91: 
92:     No acceptance without explicit evidence refs, pinned same-source revision and
93:     external review confirmation.  Evidence refs are not custody-validated; all
94:     positive transitions are only simulation observations.
95:     """
96:     def __init__(self, sds: Dict[str, Any], *, evidence_trust_store=None):
97:         self._evidence_trust_store = copy.deepcopy(evidence_trust_store or {})
98:         self._sds = copy.deepcopy(sds)
99:         self._revision = sds.get('revision')
100:         self._digest = engineering_digest(sds)
101:         self.activities: Dict[str, Activity] = {}
102:         self.unit_activity_index: Dict[UnitActivityKey, str] = {}
103:         self.unit_activity_successors: Dict[UnitActivityKey, UnitActivityKey] = {}
104:         self.events: List[Dict[str, Any]] = []
```

## src/governor_g1.py:474-486

```text
474:     def accept(self, activity_id, *, independent_review_confirmed: bool=False):
475:         act=self._get(activity_id)
476:         if act.governed_contract: raise GovernorError('SDS-governed activity requires accept_governed')
477:         if act.state!='UNDER_REVIEW' or not independent_review_confirmed:
478:             raise GovernorError('Acceptance requires UNDER_REVIEW and confirmed external review')
479:         self._check_required_upstreams(act)
480:         self._check_leases(act, require_accepted=True)
481:         if self._package(act)['governance']['state']!='SPECIFICATION_ELIGIBLE':
482:             act.state='STALE'; raise GovernorError('Source authorization invalid at acceptance')
483:         # This is only a simulated acceptance; evidence provenance/custody not verified.
484:         act.state='ACCEPTED'; self._emit(activity_id,'SIMULATED_ACCEPTANCE')
485:         return self.snapshot(activity_id)
486: 
```

## src/governor_g1.py:487-518

```text
487:     def propose_change(self, proposed_sds: Dict[str,Any], *, dependency_mapping_complete: bool=False):
488:         """No SDS mutation: fail-conservative impact proposal and simulated selective holds."""
489:         if proposed_sds.get('project_id')!=self._sds.get('project_id'):
490:             raise GovernorError('Change belongs to different product')
491:         if not isinstance(proposed_sds.get('revision'),int) or proposed_sds['revision']<=self._revision:
492:             raise GovernorError('Proposed SDS must advance revision')
493:         if not isinstance(dependency_mapping_complete,bool):
494:             raise GovernorError('Dependency confidence must be explicit')
495:         scopes={ident:list(act.scope_node_ids) for ident,act in self.activities.items()}
496:         if scopes:
497:             try:
498:                 report=evaluate_change_impact(self._sds,proposed_sds,scopes=scopes)
499:                 affected=set(report['affected_scope_names'])
500:             except Exception:
501:                 report={'error':'DEPENDENCY_EVALUATION_FAILED'}
502:                 affected=set(scopes)
503:         else:
504:             report={'scope_results':[]}; affected=set()
505:         if not dependency_mapping_complete:
506:             # Incomplete graph means cannot assert any scope is unaffected.
507:             affected=set(scopes)
508:         roots = set(affected)
509:         affected = self._stale_with_dependents(roots, 'SDS_DEPENDENCY_CHANGE')
510:         for ident in sorted(roots):
511:             self._emit(ident,'CHANGE_HOLD',reason='INCOMPLETE_DEPENDENCY_MAPPING' if not dependency_mapping_complete else 'DEPENDENCY_CHANGE')
512:         return {'affected_activity_ids':sorted(affected),
513:                 'unaffected_activity_ids':sorted(set(scopes)-affected),
514:                 'lease_propagated_activity_ids':sorted(affected-roots),
515:                 'impact_report':report,
516:                 'change_approved':False,'sds_mutated':False,
517:                 'dispatch_authorized':False}
518: 
```

## src/integration_closure.py:16-52

```text
16: def audit_integration(sds: Dict[str, Any], *, scope_node_ids: List[str]) -> Dict[str, Any]:
17:     source=copy.deepcopy(sds)
18:     nodes={n['id']:n for n in source.get('nodes',[])}
19:     ids=sorted(set(scope_node_ids))
20:     if not ids or len(ids)!=len(scope_node_ids) or any(n not in nodes for n in ids):
21:         raise ValueError('Scope must comprise unique, existing SDS node IDs')
22:     findings=[]
23:     def add(code,detail,refs,classification='BLOCKER'):
24:         findings.append({'code':code,'classification':classification,'detail':str(detail),
25:                          'affected_node_ids':sorted(set(refs))})
26:     for f in evaluate_implementation_completeness(source,ids).blockers:
27:         add('CONTRACT_'+f.area.upper(),f.message,list(f.node_ids))
28:     for f in evaluate_contract_profiles(source,ids):
29:         if f.severity=='BLOCKER':add('PROFILE_'+f.area.upper(),f.message,[f.node_id])
30:     for f in evaluate_exact_integration(source,ids):
31:         if f.severity=='BLOCKER':add('INTEGRATION_'+f.area.upper(),f.message,[f.node_id])
32:     for f in validate(source):
33:         if f.get('severity')=='ERROR':add('SCHEMA_OR_MODEL',f.get('detail',''),ids)
34:     for nid in ids:
35:         n=nodes[nid]
36:         if n.get('status')=='UNRESOLVED' or n.get('kind')=='OPEN_QUESTION':
37:             add('UNRESOLVED_SCOPE_FACT',nid,[nid])
38:         if (n.get('data') or {}).get('contract_profile') is None:
39:             add('ADVANCED_PROFILE_UNASSESSED','Extended semiconductor domains not assessed', [nid], 'UNASSESSED')
40:         if (n.get('data') or {}).get('integration_contract_profile') is None:
41:             add('EXACT_INTEGRATION_UNASSESSED','Exact integration contract not assessed',[nid], 'UNASSESSED')
42:     # Do not assert fully ready if advanced domains remain unassessed.
43:     findings=sorted(findings,key=lambda x:(x['classification'],x['code'],x['affected_node_ids'],x['detail']))
44:     result={'format':'silicana-i28-integration-closure-ledger-v0.1',
45:             'project_id':source.get('project_id'),'revision':source.get('revision'),
46:             'engineering_digest':engineering_digest(source),'scope_node_ids':ids,
47:             'findings':findings,'blocker_count':sum(f['classification']=='BLOCKER' for f in findings),
48:             'unassessed_count':sum(f['classification']=='UNASSESSED' for f in findings),
49:             'full_semiconductor_closure_claim':False,
50:             'note':'Specification diagnostics, no automatic closure, approvals, IP rights or tool qualification.'}
51:     result['report_digest']=sha256_hex(result)
52:     return result
```

## src/integration_closure.py:55-93

```text
55: def evaluate_change_impact(before: Dict[str,Any], after: Dict[str,Any], *,
56:                            scopes: Dict[str,List[str]]) -> Dict[str,Any]:
57:     """Examine actual before/after SDS snapshots, using current work-package projections."""
58:     if not isinstance(scopes,dict) or not scopes:
59:         raise ValueError('Nonempty named scopes required')
60:     a=copy.deepcopy(before); b=copy.deepcopy(after)
61:     if a.get('project_id')!=b.get('project_id'):
62:         raise ValueError('Cannot compare unrelated projects')
63:     if a.get('revision')==b.get('revision') and engineering_digest(a)!=engineering_digest(b):
64:         raise ValueError('Changed engineering content without new revision')
65:     results=[]
66:     for name,scope in sorted(scopes.items()):
67:         old=project_work_package(a,scope_node_ids=scope,expected_revision=a['revision'],
68:                                  expected_engineering_digest=engineering_digest(a))
69:         new=project_work_package(b,scope_node_ids=scope,expected_revision=b['revision'],
70:                                  expected_engineering_digest=engineering_digest(b))
71:         old_fp=old['source']['projection_fingerprint']; new_fp=new['source']['projection_fingerprint']
72:         # Projection includes adjacent, read-only boundary nodes, so its digest
73:         # can change without invalidating a scope's directional inputs.
74:         # Gate-impact must follow the SAME directed closure as I1 authority.
75:         try:
76:             changed=(scoped_dependency_fingerprint(a,scope)!=scoped_dependency_fingerprint(b,scope))
77:         except DependencyClosureError:
78:             changed=True
79:         results.append({'scope_name':name,'scope_node_ids':sorted(scope),
80:                         'changed_projection':old_fp!=new_fp,'affected_dependency_closure':changed,
81:                         'authorization_before':old['governance']['implementation_authorized'],
82:                         'authorization_after':new['governance']['implementation_authorized'],
83:                         'eligibility_before':old['governance']['state'],
84:                         'eligibility_after':new['governance']['state'],
85:                         'action':'RECONCILIATION_REVIEW' if changed else 'NO_PROJECTION_CHANGE',
86:                         'governor_dispatch_authorized':False})
87:     result={'format':'silicana-i28-change-impact-v0.1',
88:             'before_digest':engineering_digest(a),'after_digest':engineering_digest(b),
89:             'affected_scope_names':[r['scope_name'] for r in results if r['affected_dependency_closure']],
90:             'scope_results':results,
91:             'note':'Conservative diff report; does not grant permission to resume any work.'}
92:     result['report_digest']=sha256_hex(result)
93:     return result
```

## src/integration_closure.py:71-93

```text
71:         old_fp=old['source']['projection_fingerprint']; new_fp=new['source']['projection_fingerprint']
72:         # Projection includes adjacent, read-only boundary nodes, so its digest
73:         # can change without invalidating a scope's directional inputs.
74:         # Gate-impact must follow the SAME directed closure as I1 authority.
75:         try:
76:             changed=(scoped_dependency_fingerprint(a,scope)!=scoped_dependency_fingerprint(b,scope))
77:         except DependencyClosureError:
78:             changed=True
79:         results.append({'scope_name':name,'scope_node_ids':sorted(scope),
80:                         'changed_projection':old_fp!=new_fp,'affected_dependency_closure':changed,
81:                         'authorization_before':old['governance']['implementation_authorized'],
82:                         'authorization_after':new['governance']['implementation_authorized'],
83:                         'eligibility_before':old['governance']['state'],
84:                         'eligibility_after':new['governance']['state'],
85:                         'action':'RECONCILIATION_REVIEW' if changed else 'NO_PROJECTION_CHANGE',
86:                         'governor_dispatch_authorized':False})
87:     result={'format':'silicana-i28-change-impact-v0.1',
88:             'before_digest':engineering_digest(a),'after_digest':engineering_digest(b),
89:             'affected_scope_names':[r['scope_name'] for r in results if r['affected_dependency_closure']],
90:             'scope_results':results,
91:             'note':'Conservative diff report; does not grant permission to resume any work.'}
92:     result['report_digest']=sha256_hex(result)
93:     return result
```

## src/maturity.py:16-75

```text
16: MATURITY_ORDER = [
17:     "SOURCE_INTAKE",
18:     "EXPLORATION",
19:     "INTEGRATION_CANDIDATE",
20:     "PRODUCT_INTENT_BASELINE",
21:     "IMPLEMENTATION_READY",
22:     "RELEASE_CANDIDATE",
23: ]
24: 
25: MATURITY_REQUIRED_GATE = {
26:     "PRODUCT_INTENT_BASELINE": "PRODUCT_INTENT",
27:     "IMPLEMENTATION_READY": "IMPLEMENTATION",
28:     "RELEASE_CANDIDATE": "PHYSICAL_RELEASE",
29: }
30: 
31: 
32: def _scope(sds: Dict[str, Any]) -> List[str]:
33:     boundary = sds.get("scope_boundary")
34:     if boundary:
35:         return list(boundary)
36:     return [n["id"] for n in sds.get("nodes", []) if n.get("kind") != "EVIDENCE"]
37: 
38: 
39: def advance_maturity(sds: Dict[str, Any], target: str) -> Dict[str, Any]:
40:     """
41:     Advance maturity to target only if:
42:     - target is a known maturity value
43:     - target is at most one step ahead of current (no skipping)
44:     - if target requires a gate, is_scope_authorized succeeds for full scope_boundary
45:     """
46:     if target not in MATURITY_ORDER:
47:         raise AuthorityError(f"Unknown maturity target: {target}")
48:     current = sds.get("maturity", "SOURCE_INTAKE")
49:     if current not in MATURITY_ORDER:
50:         raise AuthorityError(f"Unknown current maturity: {current}")
51:     ci, ti = MATURITY_ORDER.index(current), MATURITY_ORDER.index(target)
52:     if ti < ci:
53:         raise AuthorityError("Maturity cannot regress via advance_maturity")
54:     if ti - ci > 1:
55:         raise AuthorityError(
56:             f"Maturity cannot skip levels: {current} → {target}. Advance one step at a time."
57:         )
58:     if ti == ci:
59:         return copy.deepcopy(sds)
60: 
61:     gate = MATURITY_REQUIRED_GATE.get(target)
62:     if gate:
63:         scope = _scope(sds)
64:         ok, reason = is_scope_authorized(sds, gate, scope)
65:         if not ok:
66:             raise AuthorityError(
67:                 f"Cannot set maturity {target}: required gate {gate} not valid ({reason})"
68:             )
69: 
70:     out = copy.deepcopy(sds)
71:     out["maturity"] = target
72:     # Ensure engineering identity present on v0.5 docs
73:     if out.get("schema_version") == "silicana-sds-v0.5":
74:         out["engineering_digest"] = engineering_digest(out)
75:     return out
```

## src/obligation_completeness.py:128-185

```text
128:     nodes = {n.get('id'): n for n in sds.get('nodes', []) if isinstance(n, dict)}
129:     seen: set[str] = set()
130:     for profile in selection:
131:         pid = profile.get('profile_id')
132:         errors = validate_profile_definition(profile)
133:         if errors:
134:             report.findings.append(ObligationFinding(
135:                 'BLOCKED', 'OBLIGATION_PROFILE_INVALID', str(pid),
136:                 f'Strict declarative profile violation: {errors}', str(pid)))
137:             continue
138:         report.profiles.append(pid)
139:         for entry in profile['obligations']:
140:             oid = entry.get('obligation_id')
141:             ref = entry.get('node_ref')
142:             kind = entry.get('node_kind')
143:             if not all(isinstance(x, str) and x for x in (oid, ref, kind)) or oid in seen:
144:                 report.findings.append(ObligationFinding(
145:                     'BLOCKED', 'OBLIGATION_PROFILE_INVALID', str(oid),
146:                     f'Missing/duplicate obligation identifier in {pid}', str(pid)))
147:                 continue
148:             seen.add(oid)
149:             report.checked.append(oid)
150:             subject = nodes.get(ref)
151:             if subject is None:
152:                 report.findings.append(ObligationFinding(
153:                     'BLOCKED', 'OBLIGATION_NODE_MISSING', oid,
154:                     f'{oid}: mandatory {kind} {ref} is entirely absent', ref))
155:                 continue
156:             if subject.get('kind') != kind:
157:                 report.findings.append(ObligationFinding(
158:                     'BLOCKED', 'OBLIGATION_KIND_MISMATCH', oid,
159:                     f'{oid}: expected {kind} at {ref}, got {subject.get("kind")}', ref))
160:                 continue
161:             for field_path in entry.get('required_fields', []):
162:                 if not _present(_path(subject, field_path)):
163:                     report.findings.append(ObligationFinding(
164:                         'BLOCKED', 'OBLIGATION_FIELD_MISSING', oid,
165:                         f'{oid}: {ref}.{field_path} missing or unresolved', ref))
166:             owner = entry.get('referenced_by')
167:             if owner:
168:                 owner_ref = owner.get('node_ref')
169:                 owner_path = owner.get('field_path')
170:                 owner_node = nodes.get(owner_ref)
171:                 refs = _path(owner_node, owner_path) if owner_node and owner_path else None
172:                 if not isinstance(refs, list) or ref not in refs:
173:                     report.findings.append(ObligationFinding(
174:                         'BLOCKED', 'OBLIGATION_UNREFERENCED', oid,
175:                         f'{oid}: {ref} absent from {owner_ref}.{owner_path}', ref))
176:             for edge_rule in entry.get('required_edges', []):
177:                 if not any(all(e.get(k) == v for k, v in edge_rule.items())
178:                            for e in sds.get('edges', [])):
179:                     report.findings.append(ObligationFinding(
180:                         'BLOCKED', 'OBLIGATION_EDGE_MISSING', oid,
181:                         f'{oid}: mandatory canonical edge {edge_rule} absent', ref))
182:     if report.findings:
183:         report.status = 'BLOCKED'
184:     elif report.profiles:
185:         report.status = 'PASS'
```

## src/obligation_completeness.py:139-185

```text
139:         for entry in profile['obligations']:
140:             oid = entry.get('obligation_id')
141:             ref = entry.get('node_ref')
142:             kind = entry.get('node_kind')
143:             if not all(isinstance(x, str) and x for x in (oid, ref, kind)) or oid in seen:
144:                 report.findings.append(ObligationFinding(
145:                     'BLOCKED', 'OBLIGATION_PROFILE_INVALID', str(oid),
146:                     f'Missing/duplicate obligation identifier in {pid}', str(pid)))
147:                 continue
148:             seen.add(oid)
149:             report.checked.append(oid)
150:             subject = nodes.get(ref)
151:             if subject is None:
152:                 report.findings.append(ObligationFinding(
153:                     'BLOCKED', 'OBLIGATION_NODE_MISSING', oid,
154:                     f'{oid}: mandatory {kind} {ref} is entirely absent', ref))
155:                 continue
156:             if subject.get('kind') != kind:
157:                 report.findings.append(ObligationFinding(
158:                     'BLOCKED', 'OBLIGATION_KIND_MISMATCH', oid,
159:                     f'{oid}: expected {kind} at {ref}, got {subject.get("kind")}', ref))
160:                 continue
161:             for field_path in entry.get('required_fields', []):
162:                 if not _present(_path(subject, field_path)):
163:                     report.findings.append(ObligationFinding(
164:                         'BLOCKED', 'OBLIGATION_FIELD_MISSING', oid,
165:                         f'{oid}: {ref}.{field_path} missing or unresolved', ref))
166:             owner = entry.get('referenced_by')
167:             if owner:
168:                 owner_ref = owner.get('node_ref')
169:                 owner_path = owner.get('field_path')
170:                 owner_node = nodes.get(owner_ref)
171:                 refs = _path(owner_node, owner_path) if owner_node and owner_path else None
172:                 if not isinstance(refs, list) or ref not in refs:
173:                     report.findings.append(ObligationFinding(
174:                         'BLOCKED', 'OBLIGATION_UNREFERENCED', oid,
175:                         f'{oid}: {ref} absent from {owner_ref}.{owner_path}', ref))
176:             for edge_rule in entry.get('required_edges', []):
177:                 if not any(all(e.get(k) == v for k, v in edge_rule.items())
178:                            for e in sds.get('edges', [])):
179:                     report.findings.append(ObligationFinding(
180:                         'BLOCKED', 'OBLIGATION_EDGE_MISSING', oid,
181:                         f'{oid}: mandatory canonical edge {edge_rule} absent', ref))
182:     if report.findings:
183:         report.status = 'BLOCKED'
184:     elif report.profiles:
185:         report.status = 'PASS'
```

## src/unified_sds.py:103-126

```text
103:     # v0.5 path: maturity labels above INTEGRATION_CANDIDATE require validated scoped authority
104:     if is_v05:
105:         maturity = sds.get('maturity')
106:         gated = {
107:             'PRODUCT_INTENT_BASELINE': 'PRODUCT_INTENT',
108:             'IMPLEMENTATION_READY': 'IMPLEMENTATION',
109:             'RELEASE_CANDIDATE': 'PHYSICAL_RELEASE',
110:         }
111:         if maturity in gated:
112:             try:
113:                 from authority import is_scope_authorized
114:                 boundary = list(sds.get('scope_boundary') or [
115:                     n['id'] for n in sds.get('nodes', []) if n.get('kind') != 'EVIDENCE'
116:                 ])
117:                 if not boundary:
118:                     flag('ERROR', 'MATURITY_WITHOUT_SCOPE', 'maturity',
119:                          f'{maturity} requires a nonempty engineering scope_boundary')
120:                 else:
121:                     ok, reason = is_scope_authorized(sds, gated[maturity], boundary)
122:                     if not ok:
123:                         flag('ERROR', 'MATURITY_WITHOUT_AUTHORITY', 'maturity',
124:                              f'{maturity} requires validated {gated[maturity]} authorization: {reason}')
125:             except Exception as ex:
126:                 flag('ERROR', 'MATURITY_AUTHORITY_CHECK_FAILED', 'maturity', str(ex))
```

## src/unified_sds.py:182-205

```text
182:     # Hierarchy and architecture edge-type validation
183:     parents=defaultdict(set);children=defaultdict(list)
184:     for e in sds['edges']:
185:         a=by.get(e['src']);b=by.get(e['dst'])
186:         if not a or not b:continue
187:         if e['kind']=='CONTAINS':
188:             parents[e['dst']].add(e['src']);children[e['src']].append(e['dst'])
189:         if e['kind']=='FABRIC_ENDPOINT_OF' and (a['kind']!='FABRIC' or b['kind']!='FABRIC_ENDPOINT' or b['data'].get('fabric_ref')!=a['id']):
190:             flag('ERROR','FABRIC_ENDPOINT_OF_MISMATCH',e['id'],'Fabric owner/endpoint mismatch')
191:     for k,p in parents.items():
192:         if len(p)>1:flag('ERROR','MULTIPLE_PARENTS',k,'Ambiguous hierarchy parents')
193:     active=set();seen=set()
194:     def walk(n):
195:         if n in active:flag('ERROR','CONTAINMENT_CYCLE',n,'Containment cycle');return
196:         if n in seen:return
197:         active.add(n)
198:         for ch in children.get(n,[]):walk(ch)
199:         active.remove(n);seen.add(n)
200:     for n in by:walk(n)
201:     # SLC-003.1: EU/CU are canonical intent nodes in this same SDS graph.
202:     # Membership reuses CONTAINS; runtime state and architecture baselines
203:     # remain outside this product definition. This performs no writeback.
204:     if any(n['kind'] in ('ENGINEERING_UNIT', 'COMPOSITION_UNIT') for n in sds['nodes']):
205:         from engineering_units import check_canonical_units
```

## src/unified_sds.schema.json:210-233

```text
210:     "authorizations": {
211:       "type": "object",
212:       "additionalProperties": false,
213:       "required": [
214:         "customer_approved",
215:         "engineering_implementation",
216:         "dmc_dispatch",
217:         "release_approved"
218:       ],
219:       "properties": {
220:         "customer_approved": {
221:           "type": "boolean"
222:         },
223:         "engineering_implementation": {
224:           "type": "boolean"
225:         },
226:         "dmc_dispatch": {
227:           "type": "boolean"
228:         },
229:         "release_approved": {
230:           "type": "boolean"
231:         }
232:       }
233:     },
```

## src/unified_sds.schema.json:249-260

```text
249:     "authorization_log": {
250:       "type": "array",
251:       "items": {
252:         "type": "object"
253:       }
254:     },
255:     "scope_authorizations": {
256:       "type": "object"
257:     },
258:     "evidence_registry": {
259:       "type": "object"
260:     },
```

## src/unified_sds.schema.json:365-381

```text
365:         "source_refs": {
366:           "type": "array",
367:           "items": {
368:             "type": "string",
369:             "minLength": 1
370:           }
371:         },
372:         "source_line": {
373:           "type": [
374:             "null",
375:             "integer"
376:           ],
377:           "minimum": 0
378:         },
379:         "data": {
380:           "type": "object"
381:         }
```

## src/unified_sds.schema.json:379-381

```text
379:         "data": {
380:           "type": "object"
381:         }
```

## tests/test_canonical_semantics_memory_fabric.py:142-153

```text
142:     def test_21_unconditional_latency_under_stall_fails(self):
143:         self.contract('REQ:LATENCY')['unconditional_bound'] = True
144:         self.assert_gate('FAIL', 'UNCONDITIONAL_LATENCY_WITH_UNBOUNDED_STALL')
145: 
146:     def test_22_missing_latency_traffic_condition_blocks(self):
147:         self.contract('REQ:LATENCY').pop('latency_condition')
148:         self.assert_gate('BLOCKED', 'MISSING_VALUE')
149: 
150:     def test_23_latency_allocation_over_budget_fails(self):
151:         self.by['CON:MEM_LAT']['data']['latency_cycles'] = 5
152:         self.assert_gate('FAIL', 'LATENCY_BUDGET_EXCEEDED')
153: 
```

## tests/test_canonical_semantics_memory_fabric.py:162-169

```text
162:     def test_26_unknown_rule_is_blocked_not_silently_skipped(self):
163:         self.contract('REQ:BW_T1')['type'] = 'unstated_photonic_property'
164:         self.assert_gate('BLOCKED', 'UNSUPPORTED_SEMANTIC_RULE')
165: 
166:     def test_27_required_semantic_contract_missing_blocks(self):
167:         self.by['REQ:ADDRESS']['data'].pop('semantic_contract')
168:         self.assert_gate('BLOCKED', 'SEMANTIC_CONTRACT_MISSING')
169: 
```

## tests/test_canonical_semantics_memory_fabric.py:55-69

```text
55:     def test_03_overlap_must_fail_from_values(self):
56:         self.by['AR:T1']['data']['base'] = 0x0800
57:         self.assert_gate('FAIL', 'ADDRESS_WINDOW_OVERLAP')
58:         self.assertIn('ADDRESS_OVERLAP', [i['code'] for i in validate(self.sds)])
59: 
60:     def test_04_unknown_extent_blocks(self):
61:         self.by['AR:T1']['data'].pop('size_bytes')
62:         self.assert_gate('BLOCKED', 'MISSING_VALUE')
63:         self.assertIn('ADDRESS_EXTENT_UNKNOWN', [i['code'] for i in validate(self.sds)])
64: 
65:     def test_05_bad_decode_target_edge_blocks(self):
66:         self.sds['edges'] = [e for e in self.sds['edges']
67:                              if not (e['kind'] == 'MAPS_TO' and e['src'] == 'AR:T1')]
68:         self.assert_gate('BLOCKED', 'DECODE_EDGE_MISSING')
69: 
```

## tests/test_canonical_semantics_memory_fabric.py:80-91

```text
80:     def test_08_discard_accepted_beats_fails(self):
81:         self.by['IF:T0_REQ']['data']['accepted_no_drop'] = False
82:         self.assert_gate('FAIL', 'CONTRACT_CONTRADICTION')
83: 
84:     def test_09_missing_credit_return_event_blocks(self):
85:         self.contract('REQ:CREDIT_T1').pop('return_event')
86:         self.assert_gate('BLOCKED', 'MISSING_VALUE')
87: 
88:     def test_10_different_credit_return_event_fails(self):
89:         self.by['IF:T0_REQ']['data']['return_event'] = 'REQUEST_HANDSHAKE'
90:         self.assert_gate('FAIL', 'CONTRACT_CONTRADICTION')
91: 
```

## tests/test_core_purity_obligation_inventory.py:100-159

```text
100:     def test_04_sw_whole_reset_requirement_missing(self):
101:         self.delete_node_and_all_unit_refs(self.switch, 'REQ:S4_RESET')
102:         self.assert_missing(self.switch, SW_SCOPE, 'OBL:SW:RESET')
103: 
104:     def test_05_sw_whole_fairness_requirement_missing(self):
105:         self.delete_node_and_all_unit_refs(self.switch, 'REQ:S4_FAIR')
106:         self.assert_missing(self.switch, SW_SCOPE, 'OBL:SW:FAIRNESS')
107: 
108:     def test_06_sw_whole_overflow_policy_missing(self):
109:         self.delete_node_and_all_unit_refs(self.switch, 'REQ:S4_FLOW')
110:         self.assert_missing(self.switch, SW_SCOPE, 'OBL:SW:OVERFLOW')
111: 
112:     def test_07_sw_whole_ordering_interface_missing(self):
113:         self.delete_node_and_all_unit_refs(self.switch, 'IF:S4_ING0')
114:         self.assert_missing(self.switch, SW_SCOPE, 'OBL:SW:INGRESS_IF')
115: 
116:     def test_08_sw_composition_child_eu_missing(self):
117:         self.delete_node_and_all_unit_refs(self.switch, 'EU:S4_CSR')
118:         self.assert_missing(self.switch, SW_SCOPE, 'OBL:SW:CSR_EU')
119: 
120:     def test_09_sw_required_requirement_unlinked_from_cu(self):
121:         cu = next(n for n in self.switch['nodes'] if n['id'] == SW_SCOPE)
122:         cu['data']['requirement_refs'].remove('REQ:S4_RESET')
123:         self.assert_missing(self.switch, SW_SCOPE, 'OBL:SW:RESET',
124:                             'OBLIGATION_UNREFERENCED')
125: 
126:     def test_10_memory_whole_reset_rule_missing_despite_semantic_gate_pass(self):
127:         self.delete_node_and_all_unit_refs(self.memory, 'REQ:DOMAINS')
128:         self.assertEqual(evaluate_semantics(self.memory, [MEM_SCOPE]).status, 'PASS')
129:         self.assert_missing(self.memory, MEM_SCOPE, 'OBL:MEM:RESET')
130: 
131:     def test_11_memory_whole_order_rule_missing(self):
132:         self.delete_node_and_all_unit_refs(self.memory, 'REQ:ORDER_T0')
133:         self.assert_missing(self.memory, MEM_SCOPE, 'OBL:MEM:ORDER_T0')
134: 
135:     def test_12_memory_whole_credit_rule_missing(self):
136:         self.delete_node_and_all_unit_refs(self.memory, 'REQ:CREDIT_T0')
137:         self.assert_missing(self.memory, MEM_SCOPE, 'OBL:MEM:CREDIT_T0')
138: 
139:     def test_13_memory_whole_starvation_bound_rule_missing(self):
140:         self.delete_node_and_all_unit_refs(self.memory, 'REQ:ARB_T0')
141:         self.assert_missing(self.memory, MEM_SCOPE, 'OBL:MEM:FAIR_T0')
142: 
143:     def test_14_memory_entire_interface_and_overflow_policy_missing(self):
144:         self.delete_node_and_all_unit_refs(self.memory, 'IF:T0_REQ')
145:         self.assert_missing(self.memory, MEM_SCOPE, 'OBL:MEM:OVERFLOW_T0')
146: 
147:     def test_15_memory_overflow_field_removed(self):
148:         n = next(n for n in self.memory['nodes'] if n['id'] == 'IF:T1_REQ')
149:         n['data'].pop('stall_on_no_credit')
150:         self.assert_missing(self.memory, MEM_SCOPE, 'OBL:MEM:OVERFLOW_T1',
151:                             'OBLIGATION_FIELD_MISSING')
152: 
153:     def test_16_memory_reset_binding_edge_deleted(self):
154:         self.memory['edges'] = [e for e in self.memory['edges'] if not
155:                                 (e['kind'] == 'RESET_BY' and e['src'] == 'B:FABRIC')]
156:         self.assert_missing(self.memory, MEM_SCOPE, 'OBL:MEM:RST_BIND',
157:                             'OBLIGATION_EDGE_MISSING')
158: 
159:     def test_17_memory_entire_composition_absent(self):
```

## tests/test_core_purity_obligation_inventory.py:116-125

```text
116:     def test_08_sw_composition_child_eu_missing(self):
117:         self.delete_node_and_all_unit_refs(self.switch, 'EU:S4_CSR')
118:         self.assert_missing(self.switch, SW_SCOPE, 'OBL:SW:CSR_EU')
119: 
120:     def test_09_sw_required_requirement_unlinked_from_cu(self):
121:         cu = next(n for n in self.switch['nodes'] if n['id'] == SW_SCOPE)
122:         cu['data']['requirement_refs'].remove('REQ:S4_RESET')
123:         self.assert_missing(self.switch, SW_SCOPE, 'OBL:SW:RESET',
124:                             'OBLIGATION_UNREFERENCED')
125: 
```

## tests/test_core_purity_obligation_inventory.py:163-177

```text
163:     def test_18_missing_profile_from_policy_registry_fails_closed(self):
164:         g = evaluate_obligations(self.memory, [MEM_SCOPE],
165:                                  required_profile_ids=['OCP:MEM_FABRIC:V1'], profiles=[])
166:         self.assertEqual(g.status, 'BLOCKED')
167:         self.assertEqual(g.findings[0].code, 'OBLIGATION_PROFILE_MISSING')
168:         self.assertEqual(g.findings[0].obligation_id, 'OCP:MEM_FABRIC:V1')
169: 
170:     def test_19_unbound_profile_requires_explicit_golden_policy(self):
171:         self.memory['project_id'] = 'UNKNOWN-PROJECT'
172:         generic = evaluate_obligations(self.memory, [MEM_SCOPE])
173:         self.assertEqual(generic.status, 'NOT_EVALUATED')
174:         selected = evaluate_obligations(self.memory, [MEM_SCOPE],
175:                                         required_profile_ids=['OCP:MEM_FABRIC:V1'])
176:         self.assertEqual(selected.status, 'PASS')
177: 
```

## tests/test_g11_sds_stage_contracts.py:60-79

```text
60:     def test_missing_evidence_rejected(self):
61:         with self.assertRaises(GovernorError):gov().qualify_entry_governed('A',{})
62:     def test_wrong_evidence_kind_rejected(self):
63:         g=gov()
64:         with self.assertRaises(GovernorError):g.qualify_entry_governed('A',evidence(g,kind='unrelated'))
65:     def test_stale_evidence_pin_rejected(self):
66:         g=gov();e=evidence(g);e['RTL_ENTRY']['sds_engineering_digest']='0'*64
67:         with self.assertRaises(GovernorError):g.qualify_entry_governed('A',e)
68:     def test_governed_valid_lifecycle_simulation_only(self):
69:         g=gov();s=g.qualify_entry_governed('A',evidence(g));self.assertEqual(s['state'],'AUTHORIZED')
70:         self.assertFalse(s['dispatch_authorized']);g.start('A');g.provisional('A')
71:         with self.assertRaises(GovernorError):g.submit_review('A',{'RTL_EXIT':'fake'})
72:         g.submit_review_governed('A',evidence(g,'exit'))
73:         with self.assertRaises(GovernorError):g.accept('A',independent_review_confirmed=True)
74:         a=g.activities['A'];c=a.governed_contract
75:         review={'review_id':'fixture-review-1','reviewer_role':'ENGINEERING_REVIEWER','decision':'APPROVE',
76:             'sds_revision':c['sds_revision'],'sds_engineering_digest':c['sds_engineering_digest'],
77:             'stage_contract_digest':c['contract_digest'],'exit_evidence_digests':dict(a.exit_evidence)}
78:         self.assertEqual(g.accept_governed('A',review)['state'],'ACCEPTED')
79:         self.assertFalse(g.snapshot('A')['production_acceptance'])
```

## tests/test_g11_sds_stage_contracts.py:65-79

```text
65:     def test_stale_evidence_pin_rejected(self):
66:         g=gov();e=evidence(g);e['RTL_ENTRY']['sds_engineering_digest']='0'*64
67:         with self.assertRaises(GovernorError):g.qualify_entry_governed('A',e)
68:     def test_governed_valid_lifecycle_simulation_only(self):
69:         g=gov();s=g.qualify_entry_governed('A',evidence(g));self.assertEqual(s['state'],'AUTHORIZED')
70:         self.assertFalse(s['dispatch_authorized']);g.start('A');g.provisional('A')
71:         with self.assertRaises(GovernorError):g.submit_review('A',{'RTL_EXIT':'fake'})
72:         g.submit_review_governed('A',evidence(g,'exit'))
73:         with self.assertRaises(GovernorError):g.accept('A',independent_review_confirmed=True)
74:         a=g.activities['A'];c=a.governed_contract
75:         review={'review_id':'fixture-review-1','reviewer_role':'ENGINEERING_REVIEWER','decision':'APPROVE',
76:             'sds_revision':c['sds_revision'],'sds_engineering_digest':c['sds_engineering_digest'],
77:             'stage_contract_digest':c['contract_digest'],'exit_evidence_digests':dict(a.exit_evidence)}
78:         self.assertEqual(g.accept_governed('A',review)['state'],'ACCEPTED')
79:         self.assertFalse(g.snapshot('A')['production_acceptance'])
```

## tests/test_g11_sds_stage_contracts.py:68-86

```text
68:     def test_governed_valid_lifecycle_simulation_only(self):
69:         g=gov();s=g.qualify_entry_governed('A',evidence(g));self.assertEqual(s['state'],'AUTHORIZED')
70:         self.assertFalse(s['dispatch_authorized']);g.start('A');g.provisional('A')
71:         with self.assertRaises(GovernorError):g.submit_review('A',{'RTL_EXIT':'fake'})
72:         g.submit_review_governed('A',evidence(g,'exit'))
73:         with self.assertRaises(GovernorError):g.accept('A',independent_review_confirmed=True)
74:         a=g.activities['A'];c=a.governed_contract
75:         review={'review_id':'fixture-review-1','reviewer_role':'ENGINEERING_REVIEWER','decision':'APPROVE',
76:             'sds_revision':c['sds_revision'],'sds_engineering_digest':c['sds_engineering_digest'],
77:             'stage_contract_digest':c['contract_digest'],'exit_evidence_digests':dict(a.exit_evidence)}
78:         self.assertEqual(g.accept_governed('A',review)['state'],'ACCEPTED')
79:         self.assertFalse(g.snapshot('A')['production_acceptance'])
80:     def test_wrong_reviewer_role_rejected(self):
81:         g=gov();g.qualify_entry_governed('A',evidence(g));g.start('A');g.submit_review_governed('A',evidence(g,'exit'))
82:         a=g.activities['A'];c=a.governed_contract
83:         review={'review_id':'r','reviewer_role':'UNAUTHORIZED','decision':'APPROVE',
84:             'sds_revision':c['sds_revision'],'sds_engineering_digest':c['sds_engineering_digest'],
85:             'stage_contract_digest':c['contract_digest'],'exit_evidence_digests':dict(a.exit_evidence)}
86:         with self.assertRaises(GovernorError):g.accept_governed('A',review)
```

## tests/test_g1_governor_kernel.py:31-40

```text
31:     def test_no_accept_before_review(self):
32:         g=setup();ready(g);g.start('A')
33:         with self.assertRaises(GovernorError):g.accept('A',independent_review_confirmed=True)
34:     def test_no_review_without_exit_evidence(self):
35:         g=setup();ready(g);g.start('A')
36:         with self.assertRaises(GovernorError):g.submit_review('A',{})
37:     def test_provisional_then_review_then_simulated_acceptance(self):
38:         g=setup();ready(g);g.start('A');g.provisional('A');g.submit_review('A',{'G1_SIM_EXIT':'TEST_ONLY_EXIT'})
39:         self.assertEqual(g.accept('A',independent_review_confirmed=True)['state'],'ACCEPTED')
40:         self.assertFalse(g.snapshot('A')['production_acceptance'])
```

## tests/test_g1_governor_kernel.py:44-74

```text
44:     def test_changed_upstream_selectively_holds_downstream(self):
45:         g=setup(True);ready(g,'A');ready(g,'B');g.start('A');g.start('B')
46:         nxt=get_sds();nxt['revision']=1;next(n for n in nxt['nodes'] if n['id']=='BLOCK:B')['name']='changed'
47:         nxt['engineering_digest']=engineering_digest(nxt)
48:         out=g.propose_change(nxt,dependency_mapping_complete=True)
49:         self.assertEqual(out['affected_activity_ids'],['B'])
50:         self.assertEqual(g.snapshot('A')['state'],'IN_PROGRESS')
51:         self.assertEqual(g.snapshot('B')['state'],'STALE')
52:     def test_upstream_change_holds_both(self):
53:         g=setup(True);ready(g,'A');ready(g,'B')
54:         nxt=get_sds();nxt['revision']=1;next(n for n in nxt['nodes'] if n['id']=='BLOCK:A')['name']='changed'
55:         nxt['engineering_digest']=engineering_digest(nxt)
56:         out=g.propose_change(nxt,dependency_mapping_complete=True)
57:         self.assertEqual(out['affected_activity_ids'],['A','B'])
58:     def test_unknown_mapping_holds_all(self):
59:         g=setup(True);nxt=get_sds();nxt['revision']=1
60:         out=g.propose_change(nxt,dependency_mapping_complete=False)
61:         self.assertEqual(out['affected_activity_ids'],['A','B'])
62:     def test_proposed_change_does_not_mutate_sds(self):
63:         original=get_sds();g=GovernorG1(original);g.register('A',['BLOCK:A','IP:1'],policy())
64:         before=copy.deepcopy(original);nxt=copy.deepcopy(original);nxt['revision']=1
65:         g.propose_change(nxt);self.assertEqual(original,before)
66:     def test_stale_authorization_blocks_entry(self):
67:         s=get_sds();next(n for n in s['nodes'] if n['id']=='BLOCK:A')['name']='changed';s['engineering_digest']=engineering_digest(s)
68:         g=GovernorG1(s);g.register('A',['BLOCK:A','IP:1'],policy())
69:         with self.assertRaises(GovernorError):g.qualify_entry('A',{'G1_SIM_ENTRY':'x'},simulation_policy_ack=True)
70:     def test_stale_cannot_resume_on_old_revision(self):
71:         g=setup();ready(g)
72:         nxt=get_sds();nxt['revision']=1
73:         g.propose_change(nxt,dependency_mapping_complete=False)
74:         with self.assertRaises(GovernorError):g.qualify_entry('A',{'G1_SIM_ENTRY':'x'},simulation_policy_ack=True)
```

## tests/test_g1_governor_kernel.py:66-74

```text
66:     def test_stale_authorization_blocks_entry(self):
67:         s=get_sds();next(n for n in s['nodes'] if n['id']=='BLOCK:A')['name']='changed';s['engineering_digest']=engineering_digest(s)
68:         g=GovernorG1(s);g.register('A',['BLOCK:A','IP:1'],policy())
69:         with self.assertRaises(GovernorError):g.qualify_entry('A',{'G1_SIM_ENTRY':'x'},simulation_policy_ack=True)
70:     def test_stale_cannot_resume_on_old_revision(self):
71:         g=setup();ready(g)
72:         nxt=get_sds();nxt['revision']=1
73:         g.propose_change(nxt,dependency_mapping_complete=False)
74:         with self.assertRaises(GovernorError):g.qualify_entry('A',{'G1_SIM_ENTRY':'x'},simulation_policy_ack=True)
```

## tests/test_g1_governor_kernel.py:85-88

```text
85:     def test_no_false_physical_gate(self):
86:         g=GovernorG1(get_sds());g.register('PHY',['BLOCK:A','IP:1'],StagePolicy('PHYSICAL',('G1_PHYSICAL_ENTRY',),('G1_PHYSICAL_EXIT',)))
87:         self.assertEqual(g.snapshot('PHY')['state'],'BLOCKED')
88:         self.assertFalse(g.snapshot('PHY')['dispatch_authorized'])
```

## tests/test_slc0032_unit_activity_leases.py:120-138

```text
120:     def test_lease_records_exact_digest_and_assumption(self):
121:         g = governor()
122:         register(g, 'EU:B'); register(g, 'EU:C')
123:         kb, kc = key('EU:B'), key('EU:C')
124:         start(g, kc); publish(g, kc)
125:         start(g, kb)
126:         s = g.declare_provisional_lease(kb, kc, 'ASM-CLOCK')
127:         self.assertEqual(s['provisional_leases'][0]['artifact_digest'], 'sha256:' + 'a' * 64)
128:         self.assertEqual(s['provisional_leases'][0]['assumption_id'], 'ASM-CLOCK')
129: 
130:     def test_duplicate_assumption_rejected(self):
131:         g = governor()
132:         register(g, 'EU:B'); register(g, 'EU:C')
133:         kb, kc = key('EU:B'), key('EU:C')
134:         start(g, kc); publish(g, kc); start(g, kb)
135:         g.declare_provisional_lease(kb, kc, 'ASM-X')
136:         with self.assertRaises(GovernorError):
137:             g.declare_provisional_lease(kb, kc, 'ASM-X')
138: 
```

## tests/test_slc0032_unit_activity_leases.py:139-162

```text
139:     def test_artifact_digest_is_write_once_and_full_length(self):
140:         g = governor()
141:         register(g, 'EU:C')
142:         k = key('EU:C')
143:         start(g, k); publish(g, k)
144:         with self.assertRaises(GovernorError):
145:             g.publish_unit_output(k, 'sha256:1234')
146:         with self.assertRaisesRegex(GovernorError, 'changed'):
147:             g.publish_unit_output(k, 'sha256:' + 'b' * 64)
148: 
149:     def test_revision_advance_invalidates_provisional_chain_only(self):
150:         g = governor()
151:         for n in ('EU:A', 'EU:B', 'EU:C', 'EU:D'):
152:             register(g, n)
153:         ka, kb, kc, kd = (key(n) for n in ('EU:A', 'EU:B', 'EU:C', 'EU:D'))
154:         start(g, kc); publish(g, kc)
155:         start(g, kb); g.declare_provisional_lease(kb, kc, 'ASM-BC'); publish(g, kb, 'b')
156:         start(g, ka); g.declare_provisional_lease(ka, kb, 'ASM-AB')
157:         start(g, kd)
158:         register(g, 'EU:C', rev='r2', supersedes=kc)
159:         for k in (ka, kb, kc):
160:             self.assertEqual(g.snapshot(g.unit_activity_index[k])['state'], 'STALE')
161:         self.assertEqual(g.snapshot(g.unit_activity_index[kd])['state'], 'IN_PROGRESS')
162: 
```

## tests/test_slc0032_unit_activity_leases.py:195-208

```text
195:     def test_downstream_acceptance_waits_for_upstream_acceptance(self):
196:         g = governor()
197:         register(g, 'EU:B'); register(g, 'EU:C')
198:         kb, kc = key('EU:B'), key('EU:C')
199:         start(g, kc); publish(g, kc)
200:         start(g, kb); g.declare_provisional_lease(kb, kc, 'ASM-BC')
201:         ib, ic = g.unit_activity_index[kb], g.unit_activity_index[kc]
202:         g.submit_review(ib, {'EXIT': 'SYNTHETIC_EXIT'})
203:         with self.assertRaisesRegex(GovernorError, 'remains provisional'):
204:             g.accept(ib, independent_review_confirmed=True)
205:         g.submit_review(ic, {'EXIT': 'SYNTHETIC_EXIT'})
206:         g.accept(ic, independent_review_confirmed=True)
207:         self.assertEqual(g.accept(ib, independent_review_confirmed=True)['state'], 'ACCEPTED')
208: 
```

## tests/test_slc0032_unit_activity_leases.py:223-248

```text
223:     def test_unleased_canonical_eu_dependency_blocks_provisional(self):
224:         g = governor()
225:         register(g, 'EU:B')
226:         kb = key('EU:B')
227:         start(g, kb)
228:         with self.assertRaisesRegex(GovernorError, 'upstream EU dependencies'):
229:             g.provisional(g.unit_activity_index[kb])
230: 
231:     def test_unleased_canonical_eu_dependency_blocks_acceptance(self):
232:         g = governor()
233:         register(g, 'EU:B')
234:         kb = key('EU:B')
235:         start(g, kb)
236:         with self.assertRaisesRegex(GovernorError, 'upstream EU dependencies'):
237:             g.submit_review(g.unit_activity_index[kb], {'EXIT': 'SYNTHETIC_EXIT'})
238: 
239:     def test_lease_cannot_be_added_after_consumer_output_pinned(self):
240:         g = governor()
241:         register(g, 'EU:B'); register(g, 'EU:C')
242:         kb, kc = key('EU:B'), key('EU:C')
243:         start(g, kc); publish(g, kc)
244:         start(g, kb); g.declare_provisional_lease(kb, kc, 'ASM-BC')
245:         publish(g, kb, 'b')
246:         with self.assertRaisesRegex(GovernorError, 'after consumer output'):
247:             g.declare_provisional_lease(kb, kc, 'ASM-NEW')
248: 
```

## tests/test_slc0032_unit_activity_leases.py:249-284

```text
249:     def test_one_successor_per_revision_to_avoid_silent_branches(self):
250:         g = governor()
251:         register(g)
252:         ka = key()
253:         register(g, rev='r2', supersedes=ka)
254:         with self.assertRaisesRegex(GovernorError, 'already superseded'):
255:             register(g, rev='r3', supersedes=ka)
256: 
257:     def test_scope_change_propagates_to_leased_dependents(self):
258:         g = governor()
259:         register(g, 'EU:B'); register(g, 'EU:C'); register(g, 'EU:D')
260:         kb, kc, kd = key('EU:B'), key('EU:C'), key('EU:D')
261:         start(g, kc); publish(g, kc)
262:         start(g, kb); g.declare_provisional_lease(kb, kc, 'ASM-BC')
263:         start(g, kd)
264:         new_sds = copy.deepcopy(g._sds)
265:         new_sds['revision'] = 2
266:         report = {'affected_scope_names': [g.unit_activity_index[kc]], 'scope_results': []}
267:         with patch('governor_g1.evaluate_change_impact', return_value=report):
268:             result = g.propose_change(new_sds, dependency_mapping_complete=True)
269:         self.assertEqual(result['lease_propagated_activity_ids'], [g.unit_activity_index[kb]])
270:         self.assertEqual(g.snapshot(g.unit_activity_index[kd])['state'], 'IN_PROGRESS')
271:         self.assertFalse(result['sds_mutated'])
272: 
273:     def test_old_accepted_revision_must_be_explicitly_invalidated(self):
274:         g = governor()
275:         register(g, 'EU:C')
276:         kc = key('EU:C')
277:         start(g, kc); publish(g, kc)
278:         ic = g.unit_activity_index[kc]
279:         g.submit_review(ic, {'EXIT': 'SYNTHETIC_EXIT'})
280:         g.accept(ic, independent_review_confirmed=True)
281:         g.invalidate_unit_activity(kc, reason='SOURCE_REVOKED')
282:         self.assertEqual(g.snapshot(ic)['state'], 'STALE')
283:         self.assertIn('SOURCE_REVOKED', g.snapshot(ic)['stale_reasons'])
284: 
```

## tests/test_slc0032_unit_activity_leases.py:257-284

```text
257:     def test_scope_change_propagates_to_leased_dependents(self):
258:         g = governor()
259:         register(g, 'EU:B'); register(g, 'EU:C'); register(g, 'EU:D')
260:         kb, kc, kd = key('EU:B'), key('EU:C'), key('EU:D')
261:         start(g, kc); publish(g, kc)
262:         start(g, kb); g.declare_provisional_lease(kb, kc, 'ASM-BC')
263:         start(g, kd)
264:         new_sds = copy.deepcopy(g._sds)
265:         new_sds['revision'] = 2
266:         report = {'affected_scope_names': [g.unit_activity_index[kc]], 'scope_results': []}
267:         with patch('governor_g1.evaluate_change_impact', return_value=report):
268:             result = g.propose_change(new_sds, dependency_mapping_complete=True)
269:         self.assertEqual(result['lease_propagated_activity_ids'], [g.unit_activity_index[kb]])
270:         self.assertEqual(g.snapshot(g.unit_activity_index[kd])['state'], 'IN_PROGRESS')
271:         self.assertFalse(result['sds_mutated'])
272: 
273:     def test_old_accepted_revision_must_be_explicitly_invalidated(self):
274:         g = governor()
275:         register(g, 'EU:C')
276:         kc = key('EU:C')
277:         start(g, kc); publish(g, kc)
278:         ic = g.unit_activity_index[kc]
279:         g.submit_review(ic, {'EXIT': 'SYNTHETIC_EXIT'})
280:         g.accept(ic, independent_review_confirmed=True)
281:         g.invalidate_unit_activity(kc, reason='SOURCE_REVOKED')
282:         self.assertEqual(g.snapshot(ic)['state'], 'STALE')
283:         self.assertIn('SOURCE_REVOKED', g.snapshot(ic)['stale_reasons'])
284: 
```

## tests/test_slc0032_unit_activity_leases.py:77-86

```text
77:     def test_overlapping_stages_are_independent(self):
78:         g = governor()
79:         a = register(g, 'EU:A', 'MICROARCHITECTURE')
80:         b = register(g, 'EU:A', 'RTL')
81:         c = register(g, 'EU:B', 'MICROARCHITECTURE')
82:         start(g, key('EU:A', 'RTL'))
83:         self.assertEqual(g.snapshot(b['activity_id'])['state'], 'IN_PROGRESS')
84:         self.assertEqual(g.snapshot(a['activity_id'])['state'], 'BLOCKED')
85:         self.assertEqual(g.snapshot(c['activity_id'])['state'], 'BLOCKED')
86: 
```

## tests/test_slc003_canonical_units.py:105-112

```text
105:     def test_missing_bounded_ownership_rejected_by_schema(self):
106:         self.node('EU-CSR')['data']['scope']['owns'] = []
107:         self.assertIn('SCHEMA', codes(self.sds))
108: 
109:     def test_missing_scope_exclusions_rejected_by_schema(self):
110:         del self.node('EU-CSR')['data']['scope']['excludes']
111:         self.assertIn('SCHEMA', codes(self.sds))
112: 
```

## tests/test_slc003_canonical_units.py:125-162

```text
125:     def test_eu_must_belong_to_one_cu(self):
126:         self.sds['edges'] = [e for e in self.sds['edges'] if e['id'] != 'H-2']
127:         self.assertIn('EU_PARENT_CU_REQUIRED', codes(self.sds))
128: 
129:     def test_product_cannot_directly_own_eu(self):
130:         next(e for e in self.sds['edges'] if e['id'] == 'H-2')['src'] = 'PRODUCT-1'
131:         cs = codes(self.sds)
132:         self.assertIn('EU_CU_CONTAINMENT_KIND', cs)
133:         self.assertIn('EU_PARENT_CU_REQUIRED', cs)
134: 
135:     def test_cu_cannot_contain_non_unit(self):
136:         self.sds['edges'].append(edge('H-BAD', 'CONTAINS', 'CU-TOP', 'REQ-001'))
137:         self.assertIn('EU_CU_CONTAINMENT_KIND', codes(self.sds))
138: 
139:     def test_duplicate_membership_rejected(self):
140:         self.sds['edges'].append(edge('H-DUP', 'CONTAINS', 'CU-TOP', 'EU-CSR'))
141:         self.assertIn('EU_CU_DUPLICATE_MEMBERSHIP', codes(self.sds))
142: 
143:     def test_multi_parent_cu_rejected(self):
144:         self.sds['edges'].append(edge('H-MULTI', 'CONTAINS', 'PRODUCT-1', 'CU-FAB'))
145:         self.assertIn('CU_MULTIPLE_PARENTS', codes(self.sds))
146: 
147:     def test_containment_cycle_reuses_existing_guard(self):
148:         self.sds['edges'].append(edge('H-CYCLE', 'CONTAINS', 'CU-FAB', 'CU-TOP'))
149:         self.assertIn('CONTAINMENT_CYCLE', codes(self.sds))
150: 
151:     def test_empty_cu_blocks_qualification_not_intent(self):
152:         self.sds['edges'] = [e for e in self.sds['edges'] if e['id'] != 'H-4']
153:         self.assertIn('CU_EMPTY', codes(self.sds, 'BLOCKER'))
154: 
155:     def test_self_dependency_rejected(self):
156:         self.sds['edges'].append(edge('D-SELF', 'DEPENDS_ON', 'EU-CSR', 'EU-CSR'))
157:         self.assertIn('EU_CU_SELF_DEPENDENCY', codes(self.sds))
158: 
159:     def test_unit_dependency_cycle_blocks_integration(self):
160:         self.sds['edges'].append(edge('D-CYCLE', 'DEPENDS_ON', 'EU-CSR', 'EU-DP'))
161:         self.assertIn('EU_CU_DEPENDENCY_CYCLE', codes(self.sds, 'BLOCKER'))
162: 
```

## tests/test_slc003_canonical_units.py:147-162

```text
147:     def test_containment_cycle_reuses_existing_guard(self):
148:         self.sds['edges'].append(edge('H-CYCLE', 'CONTAINS', 'CU-FAB', 'CU-TOP'))
149:         self.assertIn('CONTAINMENT_CYCLE', codes(self.sds))
150: 
151:     def test_empty_cu_blocks_qualification_not_intent(self):
152:         self.sds['edges'] = [e for e in self.sds['edges'] if e['id'] != 'H-4']
153:         self.assertIn('CU_EMPTY', codes(self.sds, 'BLOCKER'))
154: 
155:     def test_self_dependency_rejected(self):
156:         self.sds['edges'].append(edge('D-SELF', 'DEPENDS_ON', 'EU-CSR', 'EU-CSR'))
157:         self.assertIn('EU_CU_SELF_DEPENDENCY', codes(self.sds))
158: 
159:     def test_unit_dependency_cycle_blocks_integration(self):
160:         self.sds['edges'].append(edge('D-CYCLE', 'DEPENDS_ON', 'EU-CSR', 'EU-DP'))
161:         self.assertIn('EU_CU_DEPENDENCY_CYCLE', codes(self.sds, 'BLOCKER'))
162: 
```

## tests/test_slc003_canonical_units.py:155-162

```text
155:     def test_self_dependency_rejected(self):
156:         self.sds['edges'].append(edge('D-SELF', 'DEPENDS_ON', 'EU-CSR', 'EU-CSR'))
157:         self.assertIn('EU_CU_SELF_DEPENDENCY', codes(self.sds))
158: 
159:     def test_unit_dependency_cycle_blocks_integration(self):
160:         self.sds['edges'].append(edge('D-CYCLE', 'DEPENDS_ON', 'EU-CSR', 'EU-DP'))
161:         self.assertIn('EU_CU_DEPENDENCY_CYCLE', codes(self.sds, 'BLOCKER'))
162: 
```

## tests/test_slc003_canonical_units.py:93-112

```text
93:     def test_missing_requirement_reference_is_rejected(self):
94:         self.node('EU-CSR')['data']['requirement_refs'] = ['REQ-NOT-FOUND']
95:         self.assertIn('EU_CU_DANGLING_REFERENCE', codes(self.sds))
96: 
97:     def test_wrong_kind_reference_is_rejected(self):
98:         self.node('EU-CSR')['data']['interface_refs'] = ['CON-001']
99:         self.assertIn('EU_CU_REFERENCE_KIND', codes(self.sds))
100: 
101:     def test_duplicate_requirement_refs_rejected_by_schema(self):
102:         self.node('EU-CSR')['data']['requirement_refs'] = ['REQ-001', 'REQ-001']
103:         self.assertIn('SCHEMA', codes(self.sds))
104: 
105:     def test_missing_bounded_ownership_rejected_by_schema(self):
106:         self.node('EU-CSR')['data']['scope']['owns'] = []
107:         self.assertIn('SCHEMA', codes(self.sds))
108: 
109:     def test_missing_scope_exclusions_rejected_by_schema(self):
110:         del self.node('EU-CSR')['data']['scope']['excludes']
111:         self.assertIn('SCHEMA', codes(self.sds))
112: 
```

## tests/test_v05_i1_3_adversarial.py:42-94

```text
42:     def test_caller_inserted_unregistered_evidence_rejected(self):
43:         """Spoofed VALIDATED_REVIEW_RECORD without registry entry must not satisfy gate."""
44:         doc = migrate_v04_to_v05(_minimal())
45:         scope = ["BLOCK:A"]
46:         fp = scoped_dependency_fingerprint(doc, scope)
47:         # Caller inserts EVIDENCE with perfect-looking fields but NO registry entry
48:         doc["nodes"].append({
49:             "id": "EV:SPOOF",
50:             "kind": "EVIDENCE",
51:             "name": "spoof",
52:             "status": "CANDIDATE",
53:             "source_refs": [],
54:             "data": {
55:                 "kind": "review",
56:                 "supports": scope,
57:                 "provenance": "VALIDATED_REVIEW_RECORD",
58:                 "tool": "attacker",
59:                 "applicable_scope_fingerprint": fp,
60:             },
61:         })
62:         doc["engineering_digest"] = engineering_digest(doc)
63:         with self.assertRaises(AuthorityError) as cm:
64:             grant_scope_authority(doc, gate="PRODUCT_INTENT", scope_node_ids=scope, **AUTH)
65:         self.assertIn("evidence", str(cm.exception).lower())
66: 
67:     def test_registered_evidence_accepted(self):
68:         doc = migrate_v04_to_v05(_minimal())
69:         scope = ["BLOCK:A"]
70:         doc = attach_validated_evidence(
71:             doc, evidence_id="EV:R", kind="review", supports=scope,
72:             provenance="VALIDATED_REVIEW_RECORD",
73:         )
74:         out = grant_scope_authority(doc, gate="PRODUCT_INTENT", scope_node_ids=scope, **AUTH)
75:         ok, reason = is_scope_authorized(out, "PRODUCT_INTENT", scope)
76:         self.assertTrue(ok, reason)
77: 
78:     def test_tampered_registered_evidence_content_rejected(self):
79:         doc = migrate_v04_to_v05(_minimal())
80:         scope = ["BLOCK:A"]
81:         doc = attach_validated_evidence(
82:             doc, evidence_id="EV:R", kind="review", supports=scope,
83:             provenance="VALIDATED_REVIEW_RECORD",
84:         )
85:         # Tamper node content after registration
86:         for n in doc["nodes"]:
87:             if n["id"] == "EV:R":
88:                 n["data"]["tool"] = "tampered"
89:         doc["engineering_digest"] = engineering_digest(doc)
90:         with self.assertRaises(AuthorityError):
91:             grant_scope_authority(doc, gate="PRODUCT_INTENT", scope_node_ids=scope, **AUTH)
92: 
93: 
94: class TestTransactionDigestIntegrity(unittest.TestCase):
```

## tests/test_v05_i1_3_adversarial.py:95-127

```text
95:     def test_altered_actor_invalidates_authorization(self):
96:         doc = migrate_v04_to_v05(_minimal())
97:         scope = ["BLOCK:A"]
98:         doc = attach_validated_evidence(
99:             doc, evidence_id="EV:R", kind="review", supports=scope,
100:             provenance="VALIDATED_REVIEW_RECORD",
101:         )
102:         doc = grant_scope_authority(doc, gate="PRODUCT_INTENT", scope_node_ids=scope, **AUTH)
103:         ok, _ = is_scope_authorized(doc, "PRODUCT_INTENT", scope)
104:         self.assertTrue(ok)
105:         # Alter actor in the log transaction
106:         for tx in doc["authorization_log"]:
107:             if tx.get("gate") == "PRODUCT_INTENT":
108:                 tx["actor"] = "attacker@evil.com"
109:         ok2, reason = is_scope_authorized(doc, "PRODUCT_INTENT", scope)
110:         self.assertFalse(ok2)
111:         self.assertIn("digest", reason.lower())
112: 
113:     def test_altered_tx_digest_field_rejected(self):
114:         doc = migrate_v04_to_v05(_minimal())
115:         scope = ["BLOCK:A"]
116:         doc = attach_validated_evidence(
117:             doc, evidence_id="EV:R", kind="review", supports=scope,
118:             provenance="VALIDATED_REVIEW_RECORD",
119:         )
120:         doc = grant_scope_authority(doc, gate="PRODUCT_INTENT", scope_node_ids=scope, **AUTH)
121:         for tx in doc["authorization_log"]:
122:             if tx.get("gate") == "PRODUCT_INTENT":
123:                 tx["tx_digest"] = "0" * 64
124:         ok, reason = is_scope_authorized(doc, "PRODUCT_INTENT", scope)
125:         self.assertFalse(ok)
126:         self.assertIn("digest", reason.lower())
127: 
```

## tests/test_v05_i2_1_schema.py:67-105

```text
67:     def test_cannot_label_implementation_ready_without_authority(self):
68:         doc = migrate_v04_to_v05(_minimal_v04())
69:         doc["maturity"] = "IMPLEMENTATION_READY"
70:         issues = u.validate(doc)
71:         codes = [i["code"] for i in issues if i["severity"] == "ERROR"]
72:         self.assertIn("MATURITY_WITHOUT_AUTHORITY", codes)
73: 
74:     def test_advance_maturity_requires_gate(self):
75:         doc = migrate_v04_to_v05(_minimal_v04())
76:         # Can step exploration without gate
77:         doc["maturity"] = "EXPLORATION"
78:         out = advance_maturity(doc, "INTEGRATION_CANDIDATE")
79:         self.assertEqual(out["maturity"], "INTEGRATION_CANDIDATE")
80:         with self.assertRaises(AuthorityError):
81:             advance_maturity(out, "PRODUCT_INTENT_BASELINE")
82: 
83:     def test_advance_with_valid_authority(self):
84:         doc = migrate_v04_to_v05(_minimal_v04())
85:         scope = ["PRODUCT:ROOT", "BLOCK:A"]
86:         doc["scope_boundary"] = scope
87:         doc = attach_validated_evidence(
88:             doc, evidence_id="EV:R", kind="review", supports=scope,
89:             provenance="VALIDATED_REVIEW_RECORD",
90:         )
91:         doc = grant_scope_authority(doc, gate="PRODUCT_INTENT", scope_node_ids=scope, **AUTH)
92:         doc["maturity"] = "INTEGRATION_CANDIDATE"
93:         out = advance_maturity(doc, "PRODUCT_INTENT_BASELINE")
94:         self.assertEqual(out["maturity"], "PRODUCT_INTENT_BASELINE")
95:         issues = [i for i in u.validate(out) if i["severity"] == "ERROR" and "MATURITY" in i["code"]]
96:         self.assertEqual(issues, [])
97: 
98:     def test_skip_maturity_rejected(self):
99:         doc = migrate_v04_to_v05(_minimal_v04())
100:         doc["maturity"] = "SOURCE_INTAKE"
101:         with self.assertRaises(AuthorityError):
102:             advance_maturity(doc, "IMPLEMENTATION_READY")
103: 
104: 
105: class TestUnsupportedVersion(unittest.TestCase):
```

## tests/test_v05_i2_1_schema.py:67-97

```text
67:     def test_cannot_label_implementation_ready_without_authority(self):
68:         doc = migrate_v04_to_v05(_minimal_v04())
69:         doc["maturity"] = "IMPLEMENTATION_READY"
70:         issues = u.validate(doc)
71:         codes = [i["code"] for i in issues if i["severity"] == "ERROR"]
72:         self.assertIn("MATURITY_WITHOUT_AUTHORITY", codes)
73: 
74:     def test_advance_maturity_requires_gate(self):
75:         doc = migrate_v04_to_v05(_minimal_v04())
76:         # Can step exploration without gate
77:         doc["maturity"] = "EXPLORATION"
78:         out = advance_maturity(doc, "INTEGRATION_CANDIDATE")
79:         self.assertEqual(out["maturity"], "INTEGRATION_CANDIDATE")
80:         with self.assertRaises(AuthorityError):
81:             advance_maturity(out, "PRODUCT_INTENT_BASELINE")
82: 
83:     def test_advance_with_valid_authority(self):
84:         doc = migrate_v04_to_v05(_minimal_v04())
85:         scope = ["PRODUCT:ROOT", "BLOCK:A"]
86:         doc["scope_boundary"] = scope
87:         doc = attach_validated_evidence(
88:             doc, evidence_id="EV:R", kind="review", supports=scope,
89:             provenance="VALIDATED_REVIEW_RECORD",
90:         )
91:         doc = grant_scope_authority(doc, gate="PRODUCT_INTENT", scope_node_ids=scope, **AUTH)
92:         doc["maturity"] = "INTEGRATION_CANDIDATE"
93:         out = advance_maturity(doc, "PRODUCT_INTENT_BASELINE")
94:         self.assertEqual(out["maturity"], "PRODUCT_INTENT_BASELINE")
95:         issues = [i for i in u.validate(out) if i["severity"] == "ERROR" and "MATURITY" in i["code"]]
96:         self.assertEqual(issues, [])
97: 
```

## tests/test_v05_i2_2_contracts.py:114-121

```text
114:     def test_mandate_alone_not_qualified_binding(self):
115:         scope = ["PRODUCT:ROOT", "BLOCK:A", "IP:1"]
116:         doc = migrate_v04_to_v05(_base())
117:         report = evaluate_implementation_completeness(doc, scope)
118:         self.assertTrue(any(b.area == "ip_binding" for b in report.blockers))
119: 
120: 
121: class TestClockResetIndependent(unittest.TestCase):
```

## tests/test_v05_i2_2_contracts.py:172-192

```text
172:     def test_unapproved_exclusions_do_not_waive(self):
173:         scope = ["PRODUCT:ROOT", "BLOCK:A", "IP:1"]
174:         doc = migrate_v04_to_v05(_base())
175:         doc = _add_unauth_exclusions(doc, scope)
176:         report = evaluate_implementation_completeness(doc, scope)
177:         self.assertFalse(report.ok_for_implementation())
178:         self.assertEqual(report.exclusions, [])  # none authorized
179: 
180:     def test_implementation_grant_blocked_with_unauth_exclusions(self):
181:         scope = ["PRODUCT:ROOT", "BLOCK:A", "IP:1"]
182:         doc2 = _ready(_base(), scope)
183:         doc2 = _add_unauth_exclusions(doc2, scope)
184:         from engineering import engineering_digest
185:         doc2["engineering_digest"] = engineering_digest(doc2)
186:         # No PRODUCT_INTENT → exclusions unauthorized → still incomplete
187:         report = evaluate_implementation_completeness(doc2, scope)
188:         self.assertFalse(report.ok_for_implementation())
189:         self.assertEqual(report.exclusions, [])
190: 
191: 
192: class TestPositivePath(unittest.TestCase):
```

## tests/test_v05_i2_3_1_dependency_integrity.py:40-64

```text
40:     def test_canonical_src_dst_upstream_change_invalidates(self):
41:         d = grant_intent(basic(), ['BLOCK:A'])
42:         self.assertTrue(is_scope_authorized(d, 'PRODUCT_INTENT', ['BLOCK:A'])[0])
43:         d['nodes'][next(i for i,n in enumerate(d['nodes']) if n['id']=='BLOCK:B')]['name'] = 'changed'
44:         self.assertFalse(is_scope_authorized(d, 'PRODUCT_INTENT', ['BLOCK:A'])[0])
45: 
46:     def test_unrelated_node_change_preserves_authorization(self):
47:         d = grant_intent(basic(), ['BLOCK:A'])
48:         d['nodes'][next(i for i,n in enumerate(d['nodes']) if n['id']=='BLOCK:UNRELATED')]['name']='changed'
49:         self.assertTrue(is_scope_authorized(d, 'PRODUCT_INTENT', ['BLOCK:A'])[0])
50: 
51:     def test_parent_hierarchy_change_invalidates(self):
52:         d = grant_intent(basic(), ['BLOCK:A'])
53:         d['nodes'][0]['name'] = 'New parent'
54:         self.assertFalse(is_scope_authorized(d, 'PRODUCT_INTENT', ['BLOCK:A'])[0])
55: 
56:     def test_reverse_dependent_change_does_not_invalidate(self):
57:         d = basic()
58:         d['nodes'].append(node('BLOCK:DEPENDENT'))
59:         d['edges'].append(edge('E-OTHER', 'DEPENDS_ON', 'BLOCK:DEPENDENT', 'BLOCK:B'))
60:         d = grant_intent(d, ['BLOCK:A'])
61:         # Existing incident edges do not change; B's downstream dependent is not A's input.
62:         d['nodes'][-1]['name'] = 'Changed dependent'
63:         self.assertTrue(is_scope_authorized(d, 'PRODUCT_INTENT', ['BLOCK:A'])[0])
64: 
```

## tests/test_v05_i2_3_1_dependency_integrity.py:40-74

```text
40:     def test_canonical_src_dst_upstream_change_invalidates(self):
41:         d = grant_intent(basic(), ['BLOCK:A'])
42:         self.assertTrue(is_scope_authorized(d, 'PRODUCT_INTENT', ['BLOCK:A'])[0])
43:         d['nodes'][next(i for i,n in enumerate(d['nodes']) if n['id']=='BLOCK:B')]['name'] = 'changed'
44:         self.assertFalse(is_scope_authorized(d, 'PRODUCT_INTENT', ['BLOCK:A'])[0])
45: 
46:     def test_unrelated_node_change_preserves_authorization(self):
47:         d = grant_intent(basic(), ['BLOCK:A'])
48:         d['nodes'][next(i for i,n in enumerate(d['nodes']) if n['id']=='BLOCK:UNRELATED')]['name']='changed'
49:         self.assertTrue(is_scope_authorized(d, 'PRODUCT_INTENT', ['BLOCK:A'])[0])
50: 
51:     def test_parent_hierarchy_change_invalidates(self):
52:         d = grant_intent(basic(), ['BLOCK:A'])
53:         d['nodes'][0]['name'] = 'New parent'
54:         self.assertFalse(is_scope_authorized(d, 'PRODUCT_INTENT', ['BLOCK:A'])[0])
55: 
56:     def test_reverse_dependent_change_does_not_invalidate(self):
57:         d = basic()
58:         d['nodes'].append(node('BLOCK:DEPENDENT'))
59:         d['edges'].append(edge('E-OTHER', 'DEPENDS_ON', 'BLOCK:DEPENDENT', 'BLOCK:B'))
60:         d = grant_intent(d, ['BLOCK:A'])
61:         # Existing incident edges do not change; B's downstream dependent is not A's input.
62:         d['nodes'][-1]['name'] = 'Changed dependent'
63:         self.assertTrue(is_scope_authorized(d, 'PRODUCT_INTENT', ['BLOCK:A'])[0])
64: 
65:     def test_unknown_edge_on_reachable_dependency_rejected(self):
66:         d = basic()
67:         d['edges'].append(edge('EX', 'UNRECOGNIZED', 'BLOCK:B', 'BLOCK:UNRELATED'))
68:         with self.assertRaises(DependencyClosureError):
69:             scoped_dependency_fingerprint(d, ['BLOCK:A'])
70: 
71:     def test_stale_authorization_blocks_projected_package(self):
72:         from test_v05_i2_3_work_packages import full, emit
73:         d=full()
74:         self.assertEqual(emit(d)['governance']['state'], 'SPECIFICATION_ELIGIBLE')
```

## tests/test_v05_i2_6_exact_integration.py:43-62

```text
43:     def test_01_structural_reference_pass(self):
44:         d=example(); self.assertEqual(self.errors(d),[])
45:         self.assertEqual(len(self.findings(d)),4)
46: 
47:     def test_02_unrecognized_profile_rejected(self):
48:         d=example();next(n for n in d['nodes'] if n['id']=='BLOCK:A')['data']['integration_contract_profile']='fake'
49:         self.assertTrue(self.errors(d))
50: 
51:     def test_03_unqualified_binding_state_not_enough(self):
52:         d=example();next(n for n in d['nodes'] if n['id']=='IP:1')['data'].pop('contract_ref')
53:         self.assertIn('missing typed IP_INSTANCE/IP_CONTRACT',str(self.errors(d)))
54: 
55:     def test_04_fake_supplier_rights_source_blocked(self):
56:         d=example();next(n for n in d['nodes'] if n['id']=='IPCONTRACT:1')['data']['rights_source_ref']='FABRICATED'
57:         self.assertIn('rights_source_ref',str(self.errors(d)))
58: 
59:     def test_05_version_mismatch_blocked(self):
60:         d=example();next(n for n in d['nodes'] if n['id']=='IPCONTRACT:1')['data']['version']='BAD'
61:         self.assertIn('conflicts',str(self.errors(d)))
62: 
```

## tests/test_v05_i2_6_exact_integration.py:51-62

```text
51:     def test_03_unqualified_binding_state_not_enough(self):
52:         d=example();next(n for n in d['nodes'] if n['id']=='IP:1')['data'].pop('contract_ref')
53:         self.assertIn('missing typed IP_INSTANCE/IP_CONTRACT',str(self.errors(d)))
54: 
55:     def test_04_fake_supplier_rights_source_blocked(self):
56:         d=example();next(n for n in d['nodes'] if n['id']=='IPCONTRACT:1')['data']['rights_source_ref']='FABRICATED'
57:         self.assertIn('rights_source_ref',str(self.errors(d)))
58: 
59:     def test_05_version_mismatch_blocked(self):
60:         d=example();next(n for n in d['nodes'] if n['id']=='IPCONTRACT:1')['data']['version']='BAD'
61:         self.assertIn('conflicts',str(self.errors(d)))
62: 
```

## tests/test_v05_i2_6_exact_integration.py:55-62

```text
55:     def test_04_fake_supplier_rights_source_blocked(self):
56:         d=example();next(n for n in d['nodes'] if n['id']=='IPCONTRACT:1')['data']['rights_source_ref']='FABRICATED'
57:         self.assertIn('rights_source_ref',str(self.errors(d)))
58: 
59:     def test_05_version_mismatch_blocked(self):
60:         d=example();next(n for n in d['nodes'] if n['id']=='IPCONTRACT:1')['data']['version']='BAD'
61:         self.assertIn('conflicts',str(self.errors(d)))
62: 
```

## tests/test_v05_i2_7_9_conformance_and_governor.py:23-49

```text
23:     def test_01_local_excerpt_digest_checked_and_upstream_not_qualified(self):
24:         r=conformance()
25:         self.assertEqual(r['local_excerpt_sha256'],hashlib.sha256(excerpt_bytes()).hexdigest())
26:         self.assertFalse(r['fully_qualified'])
27:         self.assertIn('UPSTREAM_SOURCE_UNPINNED',{f['code'] for f in r['findings']})
28:         self.assertIn('PARTIAL_ENGINEERING_COVERAGE',{f['code'] for f in r['findings']})
29:     def test_02_full_claims_are_not_silently_approved(self):
30:         r=conformance()
31:         self.assertEqual(r['source_status'],'CURATED_PARTIAL_EXCERPT_NOT_UPSTREAM_QUALIFIED')
32:         self.assertTrue(r['matched_excerpt_claims'])
33:         self.assertFalse(r['fully_qualified'])
34:     def test_03_mutated_clock_detected(self):
35:         d=read('opentitan_unified_candidate.json');next(n for n in d['nodes'] if n['id']=='SRC_CLK:main')['data']['frequency_hz']+=1
36:         r=conformance(s=d)
37:         self.assertIn('SOURCE_VALUE_MISMATCH',{f['code'] for f in r['findings']})
38:     def test_04_mutated_route_detected(self):
39:         d=read('opentitan_unified_candidate.json')
40:         e=next(x for x in d['edges'] if x['kind']=='ROUTE_TO'); e['dst']='EP:missing'
41:         self.assertIn('SOURCE_ROUTE_MISMATCH',{f['code'] for f in conformance(s=d)['findings']})
42:     def test_05_bad_excerpt_hash_detected(self):
43:         self.assertIn('EXCERPT_DIGEST_MISMATCH',{f['code'] for f in conformance(content=b'tamper')['findings']})
44:     def test_06_byte_pin_requires_bytes(self):
45:         with self.assertRaises(SourceConformanceError):
46:             evaluate_source_conformance({}, {}, expected_excerpt_sha256='0'*64)
47:     def test_07_source_locator_change_detected(self):
48:         d=read('opentitan_unified_candidate.json');d['source_catalog'][0]['locator']='not upstream'
49:         self.assertIn('SOURCE_LOCATOR_MISMATCH',{f['code'] for f in conformance(s=d)['findings']})
```

## tests/test_v05_i2_7_9_conformance_and_governor.py:55-84

```text
55:     def test_09_extended_domains_unassessed_not_full_qualified(self):
56:         r=audit_integration(sample(),scope_node_ids=SCOPES['A'])
57:         self.assertGreater(r['unassessed_count'],0)
58:         self.assertFalse(r['full_semiconductor_closure_claim'])
59:     def test_10_missing_reset_diagnosed(self):
60:         d=sample();d['edges']=[e for e in d['edges'] if e['id']!='EB5']
61:         a=audit_integration(d,scope_node_ids=SCOPES['B'])
62:         self.assertIn('CONTRACT_RESET',{f['code'] for f in a['findings']})
63:     def test_11_upstream_change_affects_two_scopes(self):
64:         d=sample();new=copy.deepcopy(d);new['revision']+=1
65:         next(n for n in new['nodes'] if n['id']=='BLOCK:A')['name']='changed'
66:         new['engineering_digest']=engineering_digest(new)
67:         r=evaluate_change_impact(d,new,scopes=SCOPES)
68:         self.assertEqual(r['affected_scope_names'],['A','B'])
69:     def test_12_downstream_change_preserves_upstream_projection(self):
70:         d=sample();new=copy.deepcopy(d);new['revision']+=1
71:         next(n for n in new['nodes'] if n['id']=='BLOCK:B')['name']='changed'
72:         new['engineering_digest']=engineering_digest(new)
73:         r=evaluate_change_impact(d,new,scopes=SCOPES)
74:         self.assertEqual(r['affected_scope_names'],['B'])
75:     def test_13_same_revision_different_content_rejected(self):
76:         a=sample();b=copy.deepcopy(a);next(n for n in b['nodes'] if n['id']=='BLOCK:A')['name']='changed'
77:         with self.assertRaisesRegex(ValueError,'without new revision'):
78:             evaluate_change_impact(a,b,scopes=SCOPES)
79:     def test_14_conflict_is_diagnostic_only_no_mutation(self):
80:         d=sample();snapshot=copy.deepcopy(d)
81:         self.assertEqual(audit_integration(d,scope_node_ids=SCOPES['B']),audit_integration(d,scope_node_ids=SCOPES['B']))
82:         self.assertEqual(d,snapshot)
83: 
84: class TestI29Preflight(unittest.TestCase):
```

## tests/test_v05_i2_7_9_conformance_and_governor.py:63-78

```text
63:     def test_11_upstream_change_affects_two_scopes(self):
64:         d=sample();new=copy.deepcopy(d);new['revision']+=1
65:         next(n for n in new['nodes'] if n['id']=='BLOCK:A')['name']='changed'
66:         new['engineering_digest']=engineering_digest(new)
67:         r=evaluate_change_impact(d,new,scopes=SCOPES)
68:         self.assertEqual(r['affected_scope_names'],['A','B'])
69:     def test_12_downstream_change_preserves_upstream_projection(self):
70:         d=sample();new=copy.deepcopy(d);new['revision']+=1
71:         next(n for n in new['nodes'] if n['id']=='BLOCK:B')['name']='changed'
72:         new['engineering_digest']=engineering_digest(new)
73:         r=evaluate_change_impact(d,new,scopes=SCOPES)
74:         self.assertEqual(r['affected_scope_names'],['B'])
75:     def test_13_same_revision_different_content_rejected(self):
76:         a=sample();b=copy.deepcopy(a);next(n for n in b['nodes'] if n['id']=='BLOCK:A')['name']='changed'
77:         with self.assertRaisesRegex(ValueError,'without new revision'):
78:             evaluate_change_impact(a,b,scopes=SCOPES)
```

## tests/test_v05_i2_7_9_conformance_and_governor.py:63-84

```text
63:     def test_11_upstream_change_affects_two_scopes(self):
64:         d=sample();new=copy.deepcopy(d);new['revision']+=1
65:         next(n for n in new['nodes'] if n['id']=='BLOCK:A')['name']='changed'
66:         new['engineering_digest']=engineering_digest(new)
67:         r=evaluate_change_impact(d,new,scopes=SCOPES)
68:         self.assertEqual(r['affected_scope_names'],['A','B'])
69:     def test_12_downstream_change_preserves_upstream_projection(self):
70:         d=sample();new=copy.deepcopy(d);new['revision']+=1
71:         next(n for n in new['nodes'] if n['id']=='BLOCK:B')['name']='changed'
72:         new['engineering_digest']=engineering_digest(new)
73:         r=evaluate_change_impact(d,new,scopes=SCOPES)
74:         self.assertEqual(r['affected_scope_names'],['B'])
75:     def test_13_same_revision_different_content_rejected(self):
76:         a=sample();b=copy.deepcopy(a);next(n for n in b['nodes'] if n['id']=='BLOCK:A')['name']='changed'
77:         with self.assertRaisesRegex(ValueError,'without new revision'):
78:             evaluate_change_impact(a,b,scopes=SCOPES)
79:     def test_14_conflict_is_diagnostic_only_no_mutation(self):
80:         d=sample();snapshot=copy.deepcopy(d)
81:         self.assertEqual(audit_integration(d,scope_node_ids=SCOPES['B']),audit_integration(d,scope_node_ids=SCOPES['B']))
82:         self.assertEqual(d,snapshot)
83: 
84: class TestI29Preflight(unittest.TestCase):
```

## tests/test_v10_golden_policy_profile_schema.py:31-61

```text
31:     def test_01_original_two_profiles_conform_to_strict_json_schema(self):
32:         self.assertEqual(len(load_profiles()), 2)
33:         for p in load_profiles():
34:             self.assertEqual(validate_profile_definition(p), [], p['profile_id'])
35: 
36:     def test_02_undeclared_top_level_and_nested_properties_rejected(self):
37:         self.profile['invented_format_extension'] = 1
38:         self.assertTrue(validate_profile_definition(self.profile))
39:         self.profile.pop('invented_format_extension')
40:         self.profile['obligations'][0]['alternate_requirements'] = ['REQ:OTHER']
41:         self.assertTrue(validate_profile_definition(self.profile))
42: 
43:     def test_03_missing_binding_and_bad_kind_fail_schema(self):
44:         self.profile['binding'].pop('scope_node_id')
45:         self.assertTrue(validate_profile_definition(self.profile))
46:         self.profile = json.loads(PROFILE.read_text())
47:         self.profile['obligations'][0]['node_kind'] = 'INVENTED_NODE_KIND'
48:         self.assertTrue(validate_profile_definition(self.profile))
49: 
50:     def test_04_duplicate_obligation_id_fails_even_if_json_items_differ(self):
51:         self.profile['obligations'][1]['obligation_id'] = self.profile['obligations'][0]['obligation_id']
52:         self.assertTrue(any('duplicate obligation_id' in x
53:                             for x in validate_profile_definition(self.profile)))
54: 
55:     def test_05_invalid_profile_is_blocked_not_accepted(self):
56:         from obligation_completeness import evaluate
57:         self.profile['binding']['rogue'] = True
58:         gate = evaluate(self.sds, SCOPE, profiles=[self.profile])
59:         self.assertEqual(gate.status, 'BLOCKED')
60:         self.assertEqual(gate.findings[0].code, 'OBLIGATION_PROFILE_INVALID')
61: 
```

## tests/test_v10_golden_policy_profile_schema.py:62-81

```text
62:     def test_06_g05_is_scoped_and_ignores_global_research_flags(self):
63:         self.assertFalse(self.sds['coverage']['pins_complete'])
64:         r = self.readiness()
65:         item = next(x for x in r['items'] if x['item_id'] == 'G05_COVERAGE_AND_EXCLUSIONS')
66:         self.assertEqual(item['status'], 'PASS', item)
67: 
68:     def test_07_unapproved_exclusion_claim_blocks_scoped_g05(self):
69:         self.sds['nodes'].append({
70:             'id': 'EXCL:UNAUTHORIZED', 'kind': 'CONTRACT_EXCLUSION',
71:             'name': 'Unapproved attempt to skip memory contract area',
72:             'status': 'CANDIDATE', 'origin': 'ENGINEERING_PROPOSAL',
73:             'source_refs': ['SRC:MEMFAB_RESEARCH'], 'source_line': None,
74:             'data': {'area': 'ports_interfaces', 'scope_node_ids': SCOPE,
75:                      'justification': 'This engineering exception was not authorized by anyone'},
76:         })
77:         r = self.readiness()
78:         item = next(x for x in r['items'] if x['item_id'] == 'G05_COVERAGE_AND_EXCLUSIONS')
79:         self.assertEqual(item['status'], 'BLOCKED', item)
80:         self.assertIn('EXCL:UNAUTHORIZED', item['detail'])
81: 
```

## tests/test_v10_golden_policy_profile_schema.py:68-81

```text
68:     def test_07_unapproved_exclusion_claim_blocks_scoped_g05(self):
69:         self.sds['nodes'].append({
70:             'id': 'EXCL:UNAUTHORIZED', 'kind': 'CONTRACT_EXCLUSION',
71:             'name': 'Unapproved attempt to skip memory contract area',
72:             'status': 'CANDIDATE', 'origin': 'ENGINEERING_PROPOSAL',
73:             'source_refs': ['SRC:MEMFAB_RESEARCH'], 'source_line': None,
74:             'data': {'area': 'ports_interfaces', 'scope_node_ids': SCOPE,
75:                      'justification': 'This engineering exception was not authorized by anyone'},
76:         })
77:         r = self.readiness()
78:         item = next(x for x in r['items'] if x['item_id'] == 'G05_COVERAGE_AND_EXCLUSIONS')
79:         self.assertEqual(item['status'], 'BLOCKED', item)
80:         self.assertIn('EXCL:UNAUTHORIZED', item['detail'])
81: 
```

## tests/test_v10_golden_policy_profile_schema.py:82-99

```text
82:     def test_08_g06_separates_spec_review_from_verification_closure(self):
83:         r = self.readiness()
84:         self.assertEqual(r['evidence_dimensions'], {
85:             'specification_review': 'BLOCKED',
86:             'verification_closure': 'NOT_CLAIMED',
87:         })
88:         self.assertEqual(len(r['items']), 7)
89: 
90:     def test_09_registered_spec_review_does_not_claim_verification_closure(self):
91:         from authority import attach_validated_evidence
92:         d = attach_validated_evidence(self.sds, evidence_id='EV:A01:REVIEW',
93:                                       kind='review', supports=SCOPE,
94:                                       provenance='VALIDATED_REVIEW_RECORD')
95:         d = attach_validated_evidence(d, evidence_id='EV:A01:DEFINITION',
96:                                       kind='definition_complete', supports=SCOPE,
97:                                       provenance='VALIDATED_TOOL_OUTPUT')
98:         r = review(d, SCOPE, required_profile_ids=[PID],
99:                    required_profile_digests=self.pins)
```

"""SILICANA SDS v0.5 I2.3 — read-only work-package projection.

A pinned SDS engineering specification for a future global factory governor,
NOT a dispatchable DMC, job scheduler, or independent source of truth.
Fail-closed blockers are explicit. No source mutation or approval promotion.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, List, Optional

from engineering import (engineering_digest, scoped_dependency_fingerprint,
                         sha256_hex, KNOWN_DEPENDENCY_KINDS, INFORMATIONAL_KINDS)
from authority import is_scope_authorized
from contract_completeness import evaluate_implementation_completeness
from unified_sds import validate


class WorkPackageInputError(ValueError):
    """Bad caller pin or unknown scope. No work package emitted."""


def _sorted_unique(items):
    return sorted(set(items))


def _append_blocker(blockers, code, detail):
    item = {"code": code, "detail": str(detail)}
    if item not in blockers:
        blockers.append(item)


def project_work_package(sds: Dict[str, Any], *, scope_node_ids: List[str],
                         expected_revision: int, expected_engineering_digest: str,
                         package_id: str = "SDS-SLICE") -> Dict[str, Any]:
    """Return immutable-by-convention, JSON-serializable, deterministic SDS projection.

    Pins are mandatory: no implicit latest. BLOCKED packages are inspection-only;
    they are NEVER permission to start any implementation job. Output contains
    references to existing SDS facts and unresolved proposals, not new decisions.
    """
    if not isinstance(sds, dict) or not isinstance(scope_node_ids, list):
        raise WorkPackageInputError("SDS must be an object and scope a list")
    if (not scope_node_ids or len(scope_node_ids) != len(set(scope_node_ids))
            or any(not isinstance(n, str) or not n for n in scope_node_ids)):
        raise WorkPackageInputError("Scope must contain distinct, nonempty node IDs")
    if not isinstance(expected_revision, int) or isinstance(expected_revision, bool):
        raise WorkPackageInputError("expected_revision must be an integer")
    if not isinstance(expected_engineering_digest, str) or len(expected_engineering_digest) != 64:
        raise WorkPackageInputError("expected_engineering_digest must be a 64-character digest")
    if not isinstance(package_id, str) or not package_id.strip():
        raise WorkPackageInputError("package_id must be nonempty")

    source = copy.deepcopy(sds)
    by = {n['id']: n for n in source.get('nodes', [])}
    ids = _sorted_unique(scope_node_ids)
    missing = [x for x in ids if x not in by]
    if missing:
        raise WorkPackageInputError(f"Unknown scope nodes: {missing}")
    if all(by[x].get('kind') == 'EVIDENCE' for x in ids):
        raise WorkPackageInputError("Scope must include engineering nodes")

    actual_digest = engineering_digest(source)
    blockers: List[Dict[str, str]] = []
    if source.get('schema_version') != 'silicana-sds-v0.5':
        _append_blocker(blockers, 'SCHEMA_VERSION', 'Only canonical v0.5 can become implementation-ready')
    if source.get('revision') != expected_revision:
        _append_blocker(blockers, 'REVISION_PIN_MISMATCH', 'Requested revision differs from current SDS revision')
    if actual_digest != expected_engineering_digest or source.get('engineering_digest') != actual_digest:
        _append_blocker(blockers, 'ENGINEERING_DIGEST_MISMATCH', 'SDS content or its stored digest does not match the supplied pin')

    issues = validate(source)
    for issue in issues:
        if issue.get('severity') == 'ERROR':
            _append_blocker(blockers, 'SDS_VALIDATION', f"{issue.get('code')}: {issue.get('detail')}")

    # Canonical graph uses src/dst (not from/to). Include upstream dependency
    # and parent hierarchy, while documenting shared/cross-scope interfaces.
    closure = set(ids)
    edges = source.get('edges', [])
    changed = True
    while changed:
        changed = False
        for edge in edges:
            kind, src, dst = edge.get('kind'), edge.get('src'), edge.get('dst')
            if kind not in KNOWN_DEPENDENCY_KINDS and kind not in INFORMATIONAL_KINDS:
                if src in closure or dst in closure:
                    _append_blocker(blockers, 'UNKNOWN_DEPENDENCY_KIND', f"{edge.get('id')}: {kind}")
                continue
            # Upstream dependencies are directional. CONTAINS ascends to parent.
            nxt = dst if kind in KNOWN_DEPENDENCY_KINDS and kind != 'CONTAINS' and src in closure else None
            if kind == 'CONTAINS' and dst in closure:
                nxt = src
            if nxt is not None:
                if nxt not in by:
                    _append_blocker(blockers, 'DANGLING_DEPENDENCY', f"{edge.get('id')}: {nxt}")
                elif nxt not in closure:
                    closure.add(nxt)
                    changed = True
    for edge in edges:
        kind, src, dst = edge.get('kind'), edge.get('src'), edge.get('dst')
        if (src in closure or dst in closure) and kind not in KNOWN_DEPENDENCY_KINDS | INFORMATIONAL_KINDS:
            _append_blocker(blockers, 'UNKNOWN_DEPENDENCY_KIND', f"{edge.get('id')}: {kind}")
        if (src in closure or dst in closure) and (src not in by or dst not in by):
            _append_blocker(blockers, 'DANGLING_DEPENDENCY', f"{edge.get('id')}: {src} -> {dst}")

    relevant_edges = sorted((copy.deepcopy(e) for e in edges
                            if e.get('src') in closure or e.get('dst') in closure),
                            key=lambda e: e.get('id', ''))
    shared = [copy.deepcopy(e) for e in relevant_edges
              if (e.get('src') in closure) != (e.get('dst') in closure)]
    # Scope crossing, relative to the *assigned* slice, remains visible even
    # when an upstream dependency was included in its read-only closure.
    assigned = set(ids)
    assigned_crossings = [copy.deepcopy(e) for e in relevant_edges
                          if (e.get('src') in assigned) != (e.get('dst') in assigned)]
    linked_ids = closure | {endpoint for e in relevant_edges for endpoint in (e.get('src'), e.get('dst'))
                            if endpoint in by}
    selected_nodes = [copy.deepcopy(by[x]) for x in sorted(linked_ids)]

    # Existing scope fingerprint is included as a compatibility reference.
    # I2.3 additionally computes a *full canonical src/dst projection fingerprint*
    # because earlier engineering.py closure historically used from/to.
    try:
        legacy_fingerprint = scoped_dependency_fingerprint(source, ids)
    except Exception as exc:
        legacy_fingerprint = None
        _append_blocker(blockers, 'SCOPE_FINGERPRINT', str(exc))
    projection_fp = sha256_hex({"scope": ids, "closure": sorted(closure),
                                "nodes": selected_nodes, "edges": relevant_edges})

    try:
        is_authorized, reason = is_scope_authorized(source, 'IMPLEMENTATION', ids)
    except Exception as exc:
        is_authorized, reason = False, str(exc)
    if not is_authorized:
        _append_blocker(blockers, 'IMPLEMENTATION_AUTHORITY', reason)
    report = evaluate_implementation_completeness(source, ids)
    for finding in report.blockers:
        _append_blocker(blockers, f"CONTRACT_{finding.area.upper()}", finding.message)

    # No arbitrary ready state: all known blockers/unknowns in the selected
    # engineering slice are visible and inhibit dispatch eligibility.
    unresolved_nodes = [n['id'] for n in selected_nodes
                        if n.get('status') == 'UNRESOLVED' or n.get('kind') == 'OPEN_QUESTION']
    if unresolved_nodes:
        _append_blocker(blockers, 'UNRESOLVED_ENGINEERING', ', '.join(sorted(unresolved_nodes)))
    proposals = [n['id'] for n in selected_nodes if n.get('origin') == 'ENGINEERING_PROPOSAL']
    # Proposals are NOT silently authorized; their source status is preserved.

    # These are references to requirements/constraints/evidence held in the
    # canonical source; no invented validation methods or artifact obligations.
    node_ids_by_kind = lambda kinds: [n['id'] for n in selected_nodes if n.get('kind') in kinds]
    payload = {
        'format': 'silicana-sds-work-package-definition-v0.1',
        'package_id': package_id,
        'source': {'project_id': source.get('project_id'), 'schema_version': source.get('schema_version'),
                   'revision': source.get('revision'), 'engineering_digest': actual_digest,
                   'stored_engineering_digest': source.get('engineering_digest'),
                   'scope_node_ids': ids, 'scope_fingerprint': legacy_fingerprint,
                   'projection_fingerprint': projection_fp},
        'specification': {'engineering_node_ids': sorted(closure), 'related_nodes': selected_nodes,
                          'relevant_edges': relevant_edges, 'cross_scope_edges': shared,
                          'assigned_scope_crossings': assigned_crossings,
                          'upstream_dependency_node_ids': sorted(closure - assigned),
                          'requirements': node_ids_by_kind({'REQUIREMENT'}),
                          'constraints': node_ids_by_kind({'CONSTRAINT'}),
                          'decisions': node_ids_by_kind({'DECISION'}),
                          'open_questions': node_ids_by_kind({'OPEN_QUESTION'}),
                          'unapproved_proposals': proposals,
                          'customer_directives': [n['id'] for n in selected_nodes if n.get('origin') == 'CUSTOMER_SOURCE'],
                          'ip_instances': node_ids_by_kind({'IP_INSTANCE'}),
                          'interfaces': node_ids_by_kind({'PORT', 'INTERFACE'}),
                          'clocks_resets': node_ids_by_kind({'CLOCK_SOURCE', 'CLOCK_DOMAIN', 'RESET_DOMAIN'}),
                          'addresses_csrs': node_ids_by_kind({'ADDRESS_SPACE', 'ADDRESS_REGION', 'ADDRESS_ANCHOR', 'CSR_BLOCK', 'REGISTER'}),
                          'source_catalog': copy.deepcopy(source.get('source_catalog', []))},
        'contract_profile_assessment': {
            'activated_scope_node_ids': sorted(x for x in ids if (by[x].get('data') or {}).get('contract_profile')),
            'scope_profile_coverage': 'DECLARED_ONLY' if any((by[x].get('data') or {}).get('contract_profile') for x in ids) else 'NOT_ASSESSED',
            'note': 'Declared contract shape only; no physical qualification or execution inferred',
        },
        'contract_checks': [{'area': f.area, 'status': f.severity, 'detail': f.message,
                             'node_ids': list(f.node_ids)} for f in report.findings],
        'qa_obligations': {
            'applicable_registered_evidence': sorted(
                evidence_id for evidence_id, reg in (source.get('evidence_registry') or {}).items()
                if set(reg.get('supports') or []) & assigned
            ),
            'explicit_verification_requirements': [
                n['id'] for n in selected_nodes if n.get('kind') == 'REQUIREMENT' and
                any(k in (n.get('data') or {}) for k in ('verification', 'qa', 'acceptance_criteria'))
            ],
            'note': 'Not inferred: no default lint/CDC/timing checks or PR scorecards added'
        },
        # Future governor consumes declarative QA/scorecard obligations, not
        # assertions that tests were executed. Reference and status remain
        # attached to the same canonical SDS node, never a second editable spec.
        'declared_profile_qa_contracts': [
            {'source_node_id': nid,
             'source_status': by[nid].get('status'),
             'source_origin': by[nid].get('origin'),
             'checks': copy.deepcopy(((by[nid].get('data') or {}).get('engineering_contracts') or {}).get('qa', {}).get('checks', {}))}
            for nid in ids if (by[nid].get('data') or {}).get('contract_profile') == 'digital_subsystem_v1'
        ],
        'explicit_deliverable_requirements': [n['id'] for n in selected_nodes
                                              if n.get('kind') == 'REQUIREMENT' and
                                              (n.get('data') or {}).get('deliverable_type')],
        'governance': {'implementation_authorized': is_authorized,
                       'authorization_reason': reason, 'blockers': sorted(blockers, key=lambda b: (b['code'], b['detail'])),
                       'state': 'BLOCKED' if blockers else 'SPECIFICATION_ELIGIBLE',
                       'dispatch_authorized': False,
                       'note': 'Specification projection only. Governor must independently authorize dispatch.'},
    }
    payload['package_digest'] = sha256_hex(payload)
    return payload

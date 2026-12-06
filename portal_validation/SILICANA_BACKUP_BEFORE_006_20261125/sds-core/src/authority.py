"""
SDS v0.5 — Scoped authority transactions (I1.2)

I1.2 corrections:
1. independently_authorized_engineering_scope requires validated justification record.
2. Evidence must carry validated provenance (not merely caller-created with matching kind).
3. Evidence applicability is tied to scope fingerprint at attachment time; stale after content change.
4. is_scope_authorized verifies grant originates from a recorded authority transaction.
5. (engineering.py) unknown edges on full reachable graph fail closed.
"""

from __future__ import annotations
import copy
import time
from typing import Any, Dict, List, Optional, Set, Tuple

from engineering import (
    engineering_digest,
    scoped_dependency_fingerprint,
    sha256_hex,
)
from contract_completeness import (
    require_implementation_completeness,
    ContractCompletenessError,
)

GATE_EVIDENCE_REQUIREMENTS = {
    "PRODUCT_INTENT": {"review"},
    "IMPLEMENTATION": {"review", "definition_complete"},
    "INTEGRATION": {"review", "definition_complete", "interface_verified"},
    "PHYSICAL_RELEASE": {"review", "definition_complete", "interface_verified", "physical_evidence"},
}
GATE_PREREQUISITES = {
    "PRODUCT_INTENT": set(),
    "IMPLEMENTATION": {"PRODUCT_INTENT"},
    "INTEGRATION": {"PRODUCT_INTENT", "IMPLEMENTATION"},
    "PHYSICAL_RELEASE": {"PRODUCT_INTENT", "IMPLEMENTATION", "INTEGRATION"},
}
ACTOR_CLASSES = {"LOCAL_UNAUTHENTICATED", "AUTHENTICATED_REVIEWER", "CUSTOMER_AUTHORIZED"}
PRODUCTION_GATES = {"PRODUCT_INTENT", "IMPLEMENTATION", "INTEGRATION", "PHYSICAL_RELEASE"}
TRUSTED_AUTH_CONTEXTS = {"SILICANA_TEST_AUTH_CONTEXT_V1"}

# Evidence is accepted only if its data.provenance is one of these (bounded prototype)
VALIDATED_EVIDENCE_PROVENANCE = {
    "VALIDATED_REVIEW_RECORD",
    "VALIDATED_TOOL_OUTPUT",
    "VALIDATED_FIXTURE",
}


class AuthorityError(Exception):
    pass


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _get_auth_log(sds: Dict[str, Any]) -> List[Dict[str, Any]]:
    return list(sds.get("authorization_log") or [])


def _get_scope_auths(sds: Dict[str, Any]) -> Dict[str, Any]:
    return dict(sds.get("scope_authorizations") or {})


def scope_key(scope_node_ids: List[str]) -> str:
    return sha256_hex(sorted(scope_node_ids))[:16]


def validate_actor_for_gate(actor_class, gate, *, auth_context, sds):
    if actor_class not in ACTOR_CLASSES:
        raise AuthorityError(f"Unknown actor_class: {actor_class}")
    if gate in PRODUCTION_GATES:
        if actor_class == "LOCAL_UNAUTHENTICATED":
            raise AuthorityError(
                f"Gate {gate} requires AUTHENTICATED_REVIEWER or CUSTOMER_AUTHORIZED; "
                f"LOCAL_UNAUTHENTICATED is not permitted for production grants"
            )
        if not auth_context or auth_context not in TRUSTED_AUTH_CONTEXTS:
            raise AuthorityError(
                "Production-class grant rejected: no trusted authentication context. "
                "Self-asserted AUTHENTICATED_REVIEWER / CUSTOMER_AUTHORIZED is not accepted. "
                "Production authorization is restricted until identity infrastructure is qualified."
            )
        mode = (sds.get("fixture_identity") or {}).get("provenance", "")
        if "PRODUCTION" in str(mode).upper() and auth_context == "SILICANA_TEST_AUTH_CONTEXT_V1":
            raise AuthorityError("Test authentication context cannot authorize a document marked PRODUCTION")


def _validate_scope(sds, scope_node_ids):
    if not scope_node_ids:
        raise AuthorityError("Scope must be nonempty")
    nodes_by_id = {n["id"]: n for n in sds.get("nodes", [])}
    missing = [i for i in scope_node_ids if i not in nodes_by_id]
    if missing:
        raise AuthorityError(f"Scope contains nonexistent node IDs: {missing}")
    eng = [i for i in scope_node_ids if nodes_by_id[i].get("kind") != "EVIDENCE"]
    if not eng:
        raise AuthorityError("Scope must contain at least one non-EVIDENCE engineering node")


def _evidence_kinds_for_scope(sds: Dict[str, Any], scope_node_ids: List[str]) -> Set[str]:
    """
    I1.3: Evidence must be present in the controlled evidence_registry.
    A caller-inserted EVIDENCE node with a spoofed provenance string is rejected.
    Registry entries bind evidence_id to content digest + scope fingerprint.
    """
    kinds: Set[str] = set()
    scope_set = set(scope_node_ids)
    registry = dict(sds.get("evidence_registry") or {})
    try:
        current_fp = scoped_dependency_fingerprint(sds, scope_node_ids)
    except Exception:
        return set()

    nodes_by_id = {n["id"]: n for n in sds.get("nodes", [])}

    for eid, reg in registry.items():
        n = nodes_by_id.get(eid)
        if not n or n.get("kind") != "EVIDENCE":
            continue
        data = n.get("data") or {}
        supports = data.get("supports")
        if not supports or not (set(supports) & scope_set):
            continue
        if data.get("kind") != reg.get("kind"):
            continue
        if data.get("provenance") != reg.get("provenance"):
            continue
        # Content binding: recompute evidence content digest and compare
        content = {
            "id": eid,
            "kind": data.get("kind"),
            "supports": data.get("supports"),
            "provenance": data.get("provenance"),
            "tool": data.get("tool"),
            "applicable_scope_fingerprint": data.get("applicable_scope_fingerprint"),
        }
        if sha256_hex(content) != reg.get("content_digest"):
            continue
        appl_fp = data.get("applicable_scope_fingerprint")
        if appl_fp is None or appl_fp != current_fp:
            continue
        if reg.get("scope_fingerprint") != current_fp:
            continue
        kinds.add(data["kind"])
    return kinds


def _gates_held_for_scope(sds, scope_node_ids):
    """
    Prerequisite evaluation must use the same integrity checks as
    is_scope_authorized (including tx_digest verification).
    A corrupted PRODUCT_INTENT transaction must not count as held.
    """
    sk = scope_key(scope_node_ids)
    auths = _get_scope_auths(sds)
    rec = auths.get(sk) or {}
    gates = rec.get("gates") or {}
    held = set()
    for g in gates:
        ok, _ = is_scope_authorized(sds, g, scope_node_ids)
        if ok:
            held.add(g)
    return held


def grant_scope_authority(
    sds: Dict[str, Any],
    *,
    gate: str,
    scope_node_ids: List[str],
    actor: str,
    actor_class: str,
    auth_context: Optional[str] = None,
    evidence_tx_refs: Optional[List[str]] = None,
    notes: str = "",
    independently_authorized_engineering_scope: bool = False,
    independent_scope_justification: Optional[str] = None,
) -> Dict[str, Any]:
    if gate not in GATE_EVIDENCE_REQUIREMENTS:
        raise AuthorityError(f"Unknown gate: {gate}")

    validate_actor_for_gate(actor_class, gate, auth_context=auth_context, sds=sds)
    _validate_scope(sds, scope_node_ids)

    eng_digest = engineering_digest(sds)
    if "engineering_digest" in sds and sds["engineering_digest"] != eng_digest:
        raise AuthorityError("Stale engineering_digest on document; recompute before grant")

    required = GATE_EVIDENCE_REQUIREMENTS[gate]
    present = _evidence_kinds_for_scope(sds, scope_node_ids)
    missing = required - present
    if missing:
        raise AuthorityError(f"Missing required bound evidence kinds for gate {gate}: {sorted(missing)}")

    # Defect 1: independent scope requires validated justification
    if independently_authorized_engineering_scope:
        if not independent_scope_justification or not str(independent_scope_justification).strip():
            raise AuthorityError(
                "independently_authorized_engineering_scope=True requires a nonempty "
                "independent_scope_justification record"
            )
        if len(str(independent_scope_justification).strip()) < 20:
            raise AuthorityError(
                "independent_scope_justification must be a substantive recorded justification "
                "(minimum 20 characters)"
            )
    else:
        needed = GATE_PREREQUISITES.get(gate, set())
        held = _gates_held_for_scope(sds, scope_node_ids)
        missing_prereq = needed - held
        if missing_prereq:
            raise AuthorityError(
                f"Gate {gate} requires prior authorization(s) on the same scope: "
                f"{sorted(missing_prereq)}. "
                f"Pass independently_authorized_engineering_scope=True only with a "
                f"validated independent_scope_justification."
            )

    # I2.2: IMPLEMENTATION gate requires contract completeness (or justified exclusions)
    if gate == "IMPLEMENTATION":
        try:
            require_implementation_completeness(sds, scope_node_ids)
        except ContractCompletenessError as ex:
            raise AuthorityError(str(ex)) from ex

    fp = scoped_dependency_fingerprint(sds, scope_node_ids)
    sk = scope_key(scope_node_ids)

    tx_id = f"TX-AUTH-{len(_get_auth_log(sds)) + 1:05d}"
    tx = {
        "tx_id": tx_id,
        "kind": f"GRANT_{gate}",
        "gate": gate,
        "actor": actor,
        "actor_class": actor_class,
        "auth_context": auth_context,
        "timestamp": _now(),
        "target_engineering_revision": sds.get("revision", 0),
        "target_engineering_digest": eng_digest,
        "scope_node_ids": sorted(scope_node_ids),
        "scope_fingerprint": fp,
        "evidence_tx_refs": list(evidence_tx_refs or []),
        "independently_authorized_engineering_scope": independently_authorized_engineering_scope,
        "independent_scope_justification": independent_scope_justification if independently_authorized_engineering_scope else None,
        "notes": notes,
    }
    tx["tx_digest"] = sha256_hex(tx)

    out = copy.deepcopy(sds)
    out["engineering_digest"] = eng_digest
    if "parent_revision" not in out:
        out["parent_revision"] = None

    log = _get_auth_log(out)
    log.append(tx)
    out["authorization_log"] = log

    auths = _get_scope_auths(out)
    rec = auths.get(sk) or {"scope_node_ids": sorted(scope_node_ids), "gates": {}}
    rec["scope_node_ids"] = sorted(scope_node_ids)
    gates = dict(rec.get("gates") or {})
    gates[gate] = {
        "engineering_digest": eng_digest,
        "scope_fingerprint": fp,
        "tx_id": tx_id,
        "actor": actor,
        "actor_class": actor_class,
        "auth_context": auth_context,
        "granted_at": tx["timestamp"],
    }
    rec["gates"] = gates
    auths[sk] = rec
    out["scope_authorizations"] = auths

    all_eng = [n["id"] for n in out.get("nodes", []) if n.get("kind") != "EVIDENCE"]
    boundary = set(out.get("scope_boundary") or all_eng)
    boundary_eng = boundary - {n["id"] for n in out.get("nodes", []) if n.get("kind") == "EVIDENCE"}
    if not boundary_eng:
        boundary_eng = set(all_eng)
    derived = dict(out.get("authorizations") or {
        "customer_approved": False, "engineering_implementation": False,
        "dmc_dispatch": False, "release_approved": False,
    })
    if set(scope_node_ids) >= boundary_eng or set(scope_node_ids) >= set(all_eng):
        if gate == "PRODUCT_INTENT":
            derived["customer_approved"] = True
        elif gate == "IMPLEMENTATION":
            derived["engineering_implementation"] = True
        elif gate == "INTEGRATION":
            derived["dmc_dispatch"] = True
        elif gate == "PHYSICAL_RELEASE":
            derived["release_approved"] = True
    out["authorizations"] = derived
    return out


def is_scope_authorized(sds, gate, scope_node_ids) -> Tuple[bool, str]:
    """
    I1.3: verify grant originates from a valid recorded authority transaction
    and that the transaction record has not been modified (tx_digest check).

    This detects certain forms of record corruption (altered fields / digest).
    It does not protect against wholesale rewriting of an unprotected store.
    """
    sk = scope_key(scope_node_ids)
    auths = _get_scope_auths(sds)
    if sk not in auths:
        return False, "no authorization record for scope"
    rec = auths[sk]
    gates = rec.get("gates") or {}
    if gate not in gates:
        return False, f"scope has no authorization for gate {gate}"
    info = gates[gate]

    current_fp = scoped_dependency_fingerprint(sds, scope_node_ids)
    if current_fp != info.get("scope_fingerprint"):
        return False, "scope dependency fingerprint changed; authorization no longer valid"

    tx_id = info.get("tx_id")
    log = _get_auth_log(sds)
    tx = next((t for t in log if t.get("tx_id") == tx_id), None)
    if not tx:
        return False, "authorization projection has no matching authority transaction"
    if tx.get("gate") != gate:
        return False, "transaction gate mismatch"
    if tx.get("target_engineering_digest") != info.get("engineering_digest"):
        return False, "transaction engineering digest mismatch"
    if sorted(tx.get("scope_node_ids") or []) != sorted(scope_node_ids):
        return False, "transaction scope mismatch"
    if tx.get("scope_fingerprint") != info.get("scope_fingerprint"):
        return False, "transaction scope fingerprint mismatch"

    # I1.3: recompute and verify tx_digest
    stored_digest = tx.get("tx_digest")
    if not stored_digest:
        return False, "transaction missing tx_digest"
    tx_body = {k: v for k, v in tx.items() if k != "tx_digest"}
    recomputed = sha256_hex(tx_body)
    if recomputed != stored_digest:
        return False, "transaction digest mismatch; record appears modified"

    return True, "valid"


def invalidate_affected_scopes(sds, changed_node_ids):
    out = copy.deepcopy(sds)
    changed = set(changed_node_ids)
    auths = _get_scope_auths(out)
    kept = {}
    for sk, rec in auths.items():
        scope_nodes = set(rec.get("scope_node_ids") or [])
        if scope_nodes & changed:
            continue
        new_gates = {}
        for g, info in (rec.get("gates") or {}).items():
            ok, _ = is_scope_authorized(out, g, list(scope_nodes))
            if ok:
                new_gates[g] = info
        if new_gates:
            kept[sk] = {"scope_node_ids": rec["scope_node_ids"], "gates": new_gates}
    out["scope_authorizations"] = kept
    derived = {
        "customer_approved": False, "engineering_implementation": False,
        "dmc_dispatch": False, "release_approved": False,
    }
    all_eng = [n["id"] for n in out.get("nodes", []) if n.get("kind") != "EVIDENCE"]
    boundary = set(out.get("scope_boundary") or all_eng)
    for rec in kept.values():
        if set(rec.get("scope_node_ids") or []) >= boundary or not boundary:
            for g in rec.get("gates") or {}:
                if g == "PRODUCT_INTENT":
                    derived["customer_approved"] = True
                elif g == "IMPLEMENTATION":
                    derived["engineering_implementation"] = True
                elif g == "INTEGRATION":
                    derived["dmc_dispatch"] = True
                elif g == "PHYSICAL_RELEASE":
                    derived["release_approved"] = True
    out["authorizations"] = derived
    return out


def attach_validated_evidence(
    sds: Dict[str, Any],
    *,
    evidence_id: str,
    kind: str,
    supports: List[str],
    provenance: str,
    tool: str = "test",
) -> Dict[str, Any]:
    """
    Controlled evidence-registration mechanism for the bounded prototype (I1.3).

    Only evidence registered through this function (or an equivalent trusted path)
    receives an evidence_registry entry. Caller-inserted EVIDENCE nodes without
    a matching registry entry cannot satisfy authorization gates — even if they
    carry a recognized provenance string and a correct fingerprint.

    Trust boundary: this is a prototype fixture/registration path, not a
    production evidence custody or cryptographic attestation system.
    """
    if provenance not in VALIDATED_EVIDENCE_PROVENANCE:
        raise AuthorityError(f"Invalid evidence provenance: {provenance}")
    if not supports:
        raise AuthorityError("Evidence supports must be nonempty")
    out = copy.deepcopy(sds)
    fp = scoped_dependency_fingerprint(out, supports)
    data = {
        "kind": kind,
        "supports": list(supports),
        "provenance": provenance,
        "tool": tool,
        "applicable_scope_fingerprint": fp,
    }
    content = {
        "id": evidence_id,
        "kind": kind,
        "supports": list(supports),
        "provenance": provenance,
        "tool": tool,
        "applicable_scope_fingerprint": fp,
    }
    content_digest = sha256_hex(content)
    node = {
        "id": evidence_id,
        "kind": "EVIDENCE",
        "name": evidence_id,
        "status": "CANDIDATE",
        "origin": "ENGINEERING_PROPOSAL",  # prototype evidence registration, not customer authority
        "source_refs": [],
        "source_line": None,
        "data": data,
    }
    out["nodes"] = [n for n in out["nodes"] if n["id"] != evidence_id] + [node]
    registry = dict(out.get("evidence_registry") or {})
    registry[evidence_id] = {
        "kind": kind,
        "provenance": provenance,
        "content_digest": content_digest,
        "scope_fingerprint": fp,
        "supports": list(supports),
        "registered_via": "attach_validated_evidence",
    }
    out["evidence_registry"] = registry
    out["engineering_digest"] = engineering_digest(out)
    return out

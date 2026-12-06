"""
SDS v0.5 — Maturity transitions (I2.1)

Maturity labels above INTEGRATION_CANDIDATE are not caller-assignable decorations.
They may only be set when the corresponding scoped authorization is valid under
I1.3.1 is_scope_authorized checks.
"""

from __future__ import annotations
import copy
from typing import Any, Dict, List, Optional

from authority import AuthorityError, is_scope_authorized
from engineering import engineering_digest

MATURITY_ORDER = [
    "SOURCE_INTAKE",
    "EXPLORATION",
    "INTEGRATION_CANDIDATE",
    "PRODUCT_INTENT_BASELINE",
    "IMPLEMENTATION_READY",
    "RELEASE_CANDIDATE",
]

MATURITY_REQUIRED_GATE = {
    "PRODUCT_INTENT_BASELINE": "PRODUCT_INTENT",
    "IMPLEMENTATION_READY": "IMPLEMENTATION",
    "RELEASE_CANDIDATE": "PHYSICAL_RELEASE",
}


def _scope(sds: Dict[str, Any]) -> List[str]:
    boundary = sds.get("scope_boundary")
    if boundary:
        return list(boundary)
    return [n["id"] for n in sds.get("nodes", []) if n.get("kind") != "EVIDENCE"]


def advance_maturity(sds: Dict[str, Any], target: str) -> Dict[str, Any]:
    """
    Advance maturity to target only if:
    - target is a known maturity value
    - target is at most one step ahead of current (no skipping)
    - if target requires a gate, is_scope_authorized succeeds for full scope_boundary
    """
    if target not in MATURITY_ORDER:
        raise AuthorityError(f"Unknown maturity target: {target}")
    current = sds.get("maturity", "SOURCE_INTAKE")
    if current not in MATURITY_ORDER:
        raise AuthorityError(f"Unknown current maturity: {current}")
    ci, ti = MATURITY_ORDER.index(current), MATURITY_ORDER.index(target)
    if ti < ci:
        raise AuthorityError("Maturity cannot regress via advance_maturity")
    if ti - ci > 1:
        raise AuthorityError(
            f"Maturity cannot skip levels: {current} → {target}. Advance one step at a time."
        )
    if ti == ci:
        return copy.deepcopy(sds)

    gate = MATURITY_REQUIRED_GATE.get(target)
    if gate:
        scope = _scope(sds)
        ok, reason = is_scope_authorized(sds, gate, scope)
        if not ok:
            raise AuthorityError(
                f"Cannot set maturity {target}: required gate {gate} not valid ({reason})"
            )

    out = copy.deepcopy(sds)
    out["maturity"] = target
    # Ensure engineering identity present on v0.5 docs
    if out.get("schema_version") == "silicana-sds-v0.5":
        out["engineering_digest"] = engineering_digest(out)
    return out

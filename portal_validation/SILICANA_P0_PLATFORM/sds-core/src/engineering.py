"""
SDS v0.5 — Engineering content identity (I1.2)

Engineering digest excludes authority state.

I1.2 defect 5: conservative dependency closure over the *complete reachable*
graph; unknown edge kinds anywhere in the expanded set fail closed.
"""

from __future__ import annotations
import copy
import hashlib
import json
from typing import Any, Dict, List, Set

ENGINEERING_KEYS = (
    "schema_version", "project_id", "revision", "parent_revision",
    "nodes", "edges", "scope_boundary", "source_catalog", "coverage",
    "work_package_definitions", "stage_contracts",
)
INTAKE_ENGINEERING_KEYS = (
    "legacy_schema", "original_file_sha256", "record_set_revision",
    "records_sha256", "records",
)
KNOWN_DEPENDENCY_KINDS = {
    "DEPENDS_ON", "IMPLEMENTS", "CLOCKED_BY", "RESET_BY", "POWERED_BY",
    "MAPS_TO", "CONNECTS_TO", "ROUTE_TO", "VERIFIED_BY", "CONSTRAINS",
    "CONTAINS",
}
INFORMATIONAL_KINDS = {
    "RELATED_TO", "INTENDED_FLOW", "FABRIC_ENDPOINT_OF",
}


def _canonical(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_hex(obj: Any) -> str:
    return hashlib.sha256(_canonical(obj).encode("utf-8")).hexdigest()


def extract_engineering_payload(sds: Dict[str, Any]) -> Dict[str, Any]:
    payload: Dict[str, Any] = {}
    for k in ENGINEERING_KEYS:
        if k in sds:
            payload[k] = copy.deepcopy(sds[k])
    if sds.get("intake") is not None:
        intake = sds["intake"]
        eng_intake = {k: copy.deepcopy(intake[k]) for k in INTAKE_ENGINEERING_KEYS if k in intake}
        payload["intake"] = eng_intake
    else:
        payload["intake"] = None
    if "fixture_identity" in sds:
        payload["fixture_identity"] = copy.deepcopy(sds["fixture_identity"])
    return payload


def engineering_digest(sds: Dict[str, Any]) -> str:
    return sha256_hex(extract_engineering_payload(sds))


class DependencyClosureError(Exception):
    pass


def scoped_dependency_fingerprint(
    sds: Dict[str, Any],
    scope_node_ids: List[str],
) -> str:
    """Fingerprint scope and its directional upstream dependency closure.

    Canonical graph endpoints are src/dst; legacy from/to is read for historical
    fixtures only. Non-CONTAINS dependency edges flow from dependent to required
    input (src -> dst); CONTAINS flows from child to parent (dst -> src).
    Informational links do not expand dependency closure. Unknown edge kinds
    incident on any reachable node fail closed, including after expansion.
    """
    nodes_by_id = {n["id"]: n for n in sds.get("nodes", [])}
    edges = sds.get("edges", [])

    def endpoints(edge):
        return (edge.get("src", edge.get("from")),
                edge.get("dst", edge.get("to")))

    closure: Set[str] = set(scope_node_ids)
    missing = closure - set(nodes_by_id)
    if missing:
        raise DependencyClosureError(f"Scope contains unknown nodes: {sorted(missing)}")

    changed = True
    while changed:
        changed = False
        for edge in edges:
            kind = edge.get("kind")
            src, dst = endpoints(edge)
            if kind in INFORMATIONAL_KINDS:
                continue
            if kind not in KNOWN_DEPENDENCY_KINDS:
                if src in closure or dst in closure:
                    raise DependencyClosureError(
                        f"Unknown dependency edge kind '{kind}' on reachable graph "
                        f"(edge {edge.get('id')})")
                continue
            dependency = src if kind == "CONTAINS" and dst in closure else (
                dst if kind != "CONTAINS" and src in closure else None)
            if dependency is not None and dependency not in closure:
                if dependency not in nodes_by_id:
                    raise DependencyClosureError(
                        f"Dependency points to unknown node {dependency} (edge {edge.get('id')})")
                closure.add(dependency)
                changed = True

    for edge in edges:
        src, dst = endpoints(edge)
        if ((src in closure or dst in closure)
                and edge.get("kind") not in KNOWN_DEPENDENCY_KINDS | INFORMATIONAL_KINDS):
            raise DependencyClosureError(
                f"Unknown dependency edge kind '{edge.get('kind')}' on complete reachable graph "
                f"(edge {edge.get('id')})")

    scoped_nodes = [copy.deepcopy(nodes_by_id[i]) for i in sorted(closure)]
    scoped_edges = [copy.deepcopy(edge) for edge in edges
                    if any(x in closure for x in endpoints(edge))]
    return sha256_hex({"scope_node_ids": sorted(closure), "nodes": scoped_nodes,
                       "edges": scoped_edges})


def ensure_engineering_identity(sds: Dict[str, Any]) -> Dict[str, Any]:
    out = copy.deepcopy(sds)
    if "parent_revision" not in out:
        out["parent_revision"] = None
    out["engineering_digest"] = engineering_digest(out)
    return out

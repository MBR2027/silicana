"""
SDS v0.5 — Migration from v0.4 (I1)

Preserves source identity and revision lineage. Does not invent authority.
"""

from __future__ import annotations
import copy
from typing import Any, Dict

from engineering import engineering_digest, ensure_engineering_identity


def migrate_v04_to_v05(doc: Dict[str, Any]) -> Dict[str, Any]:
    """
    One-way migration. Output is a v0.5 engineering document with:
    - schema_version updated
    - parent_revision / engineering_digest set
    - empty authorization_log and scope_authorizations
    - all authority bits false
    - original v0.4 content preserved in nodes/edges/intake/source_catalog
    """
    if not isinstance(doc, dict):
        raise ValueError("SDS document must be a dict")

    src_version = doc.get("schema_version", "")
    if "v0.5" in str(src_version):
        # already v0.5-ish; just ensure identity fields
        return ensure_engineering_identity(doc)

    out = copy.deepcopy(doc)
    out["schema_version"] = "silicana-sds-v0.5"
    out["parent_revision"] = doc.get("revision")
    # Keep the same revision number for continuity; callers may bump if desired
    if "revision" not in out:
        out["revision"] = 0

    # Authority must start clean
    out["authorizations"] = {
        "customer_approved": False,
        "engineering_implementation": False,
        "dmc_dispatch": False,
        "release_approved": False,
    }
    out["authorization_log"] = []
    out["scope_authorizations"] = {}
    out["scope_boundary"] = out.get("scope_boundary") or [n["id"] for n in out.get("nodes", [])]
    out["work_package_definitions"] = out.get("work_package_definitions") or []

    # Provenance marker (do not break fixture_identity additionalProperties:false)
    out["migration_note"] = {
        "migrated_from": src_version or "silicana-sds-v0.4-unified-candidate"
    }

    out["engineering_digest"] = engineering_digest(out)
    return out

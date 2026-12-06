#!/usr/bin/env python3
"""
SDS v0.5 I1.1 — Adversarial regression tests for the six I1 defects.

Each test reproduces the defect condition and asserts safe rejection
(or correct multi-gate behaviour) under I1.1 rules.
"""

from __future__ import annotations
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import unified_sds as u
from engineering import (
    engineering_digest,
    scoped_dependency_fingerprint,
    DependencyClosureError,
)
from authority import (
    AuthorityError,
    grant_scope_authority,
    is_scope_authorized,
    invalidate_affected_scopes,
    attach_validated_evidence,
)
from migrate import migrate_v04_to_v05


def _minimal():
    return {
        "schema_version": "silicana-sds-v0.4-unified-candidate",
        "project_id": "ADV-TEST",
        "revision": 0,
        "maturity": "SOURCE_INTAKE",
        "intake": {
            "legacy_schema": "test",
            "original_file_sha256": "abc",
            "record_set_revision": 0,
            "records_sha256": u.sha([]),
            "records": [],
            "approved": False,
        },
        "source_catalog": [],
        "fixture_identity": {"provenance": "TEST"},
        "nodes": [
            {"id": "PRODUCT:ROOT", "kind": "PRODUCT", "name": "P", "status": "CANDIDATE",
             "source_refs": [], "data": {}},
            {"id": "BLOCK:A", "kind": "BLOCK", "name": "A", "status": "CANDIDATE",
             "source_refs": [], "data": {}},
            {"id": "BLOCK:B", "kind": "BLOCK", "name": "B", "status": "CANDIDATE",
             "source_refs": [], "data": {}},
            {"id": "EVIDENCE:REVIEW1", "kind": "EVIDENCE", "name": "R", "status": "CANDIDATE",
             "source_refs": [], "data": {"kind": "review", "supports": ["PRODUCT:ROOT", "BLOCK:A", "BLOCK:B"], "tool": "human"}},
            {"id": "EVIDENCE:DEF1", "kind": "EVIDENCE", "name": "D", "status": "CANDIDATE",
             "source_refs": [], "data": {"kind": "definition_complete", "supports": ["BLOCK:A", "BLOCK:B"], "tool": "checklist"}},
            {"id": "EVIDENCE:UNBOUND", "kind": "EVIDENCE", "name": "U", "status": "CANDIDATE",
             "source_refs": [], "data": {"kind": "review", "supports": [], "tool": "human"}},
        ],
        "edges": [
            {"id": "EDGE:1", "kind": "CONTAINS", "from": "PRODUCT:ROOT", "to": "BLOCK:A",
             "source_refs": [], "data": {}},
            {"id": "EDGE:2", "kind": "CONTAINS", "from": "PRODUCT:ROOT", "to": "BLOCK:B",
             "source_refs": [], "data": {}},
        ],
        "coverage": {"scope": "BOUNDED_RESEARCH", "topology_complete": False,
                     "pins_complete": False, "address_map_complete": False,
                     "csr_complete": False, "clock_reset_complete": False,
                     "ip_qualification_complete": False},
        "authorizations": {"customer_approved": False, "engineering_implementation": False,
                           "dmc_dispatch": False, "release_approved": False},
    }


AUTH = dict(actor="r@x.com", actor_class="AUTHENTICATED_REVIEWER",
            auth_context="SILICANA_TEST_AUTH_CONTEXT_V1")

def _exclude_all_contracts(doc, scope):
    """Test helper: justified exclusions for all IMPLEMENTATION contract areas."""
    for area in ("hierarchy", "ip_binding", "ports_interfaces", "clock", "reset", "csr_address"):
        doc.setdefault("nodes", []).append({
            "id": f"EXCL:{area}:{len(doc.get('nodes', []))}",
            "kind": "CONTRACT_EXCLUSION",
            "name": area,
            "status": "CANDIDATE",
            "origin": "ENGINEERING_PROPOSAL",
            "source_refs": [],
            "source_line": None,
            "data": {
                "area": area,
                "justification": f"Unit-test fixture excludes {area} under controlled test scope",
                "scope_node_ids": list(scope),
                "contract_exclusion": True,
            },
        })
    return doc


def _prep(doc, scope):
    d = migrate_v04_to_v05(doc)
    d = _exclude_all_contracts(d, scope if isinstance(scope, list) else [scope])
    d = attach_validated_evidence(d, evidence_id="EVIDENCE:REVIEW1", kind="review",
                                  supports=scope, provenance="VALIDATED_REVIEW_RECORD")
    d = attach_validated_evidence(d, evidence_id="EVIDENCE:DEF1", kind="definition_complete",
                                  supports=scope if isinstance(scope, list) else [scope],
                                  provenance="VALIDATED_TOOL_OUTPUT")
    return d


class TestDefect1_ActorBypass(unittest.TestCase):
    def test_self_asserted_customer_authorized_rejected(self):
        doc = migrate_v04_to_v05(_minimal())
        with self.assertRaises(AuthorityError) as cm:
            grant_scope_authority(
                doc, gate="PRODUCT_INTENT", scope_node_ids=["BLOCK:A"],
                actor="attacker", actor_class="CUSTOMER_AUTHORIZED",
                auth_context=None,
            )
        self.assertIn("trusted authentication context", str(cm.exception).lower())

    def test_self_asserted_reviewer_without_context_rejected(self):
        doc = migrate_v04_to_v05(_minimal())
        with self.assertRaises(AuthorityError):
            grant_scope_authority(
                doc, gate="PRODUCT_INTENT", scope_node_ids=["BLOCK:A"],
                actor="attacker", actor_class="AUTHENTICATED_REVIEWER",
                # no auth_context
            )


class TestDefect2_UnboundEvidence(unittest.TestCase):
    def test_empty_supports_cannot_satisfy_gate(self):
        doc = migrate_v04_to_v05(_minimal())
        # Remove all bound review evidence; leave only UNBOUND
        doc["nodes"] = [n for n in doc["nodes"] if n["id"] != "EVIDENCE:REVIEW1"]
        doc["engineering_digest"] = engineering_digest(doc)
        with self.assertRaises(AuthorityError) as cm:
            grant_scope_authority(
                doc, gate="PRODUCT_INTENT", scope_node_ids=["BLOCK:A"], **AUTH
            )
        self.assertIn("evidence", str(cm.exception).lower())


class TestDefect3_InvalidScope(unittest.TestCase):
    def test_nonexistent_node_rejected(self):
        doc = migrate_v04_to_v05(_minimal())
        with self.assertRaises(AuthorityError) as cm:
            grant_scope_authority(
                doc, gate="PRODUCT_INTENT",
                scope_node_ids=["BLOCK:DOES_NOT_EXIST"], **AUTH
            )
        self.assertIn("nonexistent", str(cm.exception).lower())

    def test_empty_scope_rejected(self):
        doc = migrate_v04_to_v05(_minimal())
        with self.assertRaises(AuthorityError):
            grant_scope_authority(
                doc, gate="PRODUCT_INTENT", scope_node_ids=[], **AUTH
            )


class TestDefect4_GatePrerequisites(unittest.TestCase):
    def test_implementation_without_product_intent_rejected(self):
        scope = ["BLOCK:A", "BLOCK:B"]
        doc = _prep(_minimal(), scope)
        with self.assertRaises(AuthorityError) as cm:
            grant_scope_authority(
                doc, gate="IMPLEMENTATION",
                scope_node_ids=scope, **AUTH
            )
        self.assertIn("PRODUCT_INTENT", str(cm.exception))

    def test_implementation_after_product_intent_succeeds(self):
        scope = ["BLOCK:A", "BLOCK:B"]
        doc = _prep(_minimal(), scope)
        doc = grant_scope_authority(doc, gate="PRODUCT_INTENT", scope_node_ids=scope, **AUTH)
        doc = grant_scope_authority(doc, gate="IMPLEMENTATION", scope_node_ids=scope, **AUTH)
        ok, _ = is_scope_authorized(doc, "IMPLEMENTATION", scope)
        self.assertTrue(ok)


class TestDefect5_MultiGateStorage(unittest.TestCase):
    def test_both_gates_retained(self):
        scope = ["BLOCK:A", "BLOCK:B"]
        doc = _prep(_minimal(), scope)
        doc = grant_scope_authority(doc, gate="PRODUCT_INTENT", scope_node_ids=scope, **AUTH)
        doc = grant_scope_authority(doc, gate="IMPLEMENTATION", scope_node_ids=scope, **AUTH)
        ok1, _ = is_scope_authorized(doc, "PRODUCT_INTENT", scope)
        ok2, _ = is_scope_authorized(doc, "IMPLEMENTATION", scope)
        self.assertTrue(ok1, "PRODUCT_INTENT must still be present after IMPLEMENTATION grant")
        self.assertTrue(ok2)


class TestDefect6_DependencyClosure(unittest.TestCase):
    def test_unknown_edge_kind_fails_closed(self):
        doc = migrate_v04_to_v05(_minimal())
        doc["edges"].append({
            "id": "EDGE:UNKNOWN",
            "kind": "MYSTERIOUS_LINK",
            "from": "BLOCK:A",
            "to": "BLOCK:B",
            "source_refs": [],
            "data": {},
        })
        with self.assertRaises(DependencyClosureError):
            scoped_dependency_fingerprint(doc, ["BLOCK:A"])

    def test_parent_contains_included_in_fingerprint(self):
        doc = migrate_v04_to_v05(_minimal())
        fp1 = scoped_dependency_fingerprint(doc, ["BLOCK:A"])
        # Edit parent product — should change fingerprint of child scope
        for n in doc["nodes"]:
            if n["id"] == "PRODUCT:ROOT":
                n["data"] = {"req": "new"}
        fp2 = scoped_dependency_fingerprint(doc, ["BLOCK:A"])
        self.assertNotEqual(fp1, fp2, "parent product changes must affect child scope fingerprint")


if __name__ == "__main__":
    unittest.main()

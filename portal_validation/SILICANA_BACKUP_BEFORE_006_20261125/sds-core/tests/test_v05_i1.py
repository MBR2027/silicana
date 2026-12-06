#!/usr/bin/env python3
"""
SDS v0.5 Increment I1 — positive and negative tests.

Extends the existing foundation; does not replace v0.4 tests.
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
    extract_engineering_payload,
    scoped_dependency_fingerprint,
    ensure_engineering_identity,
)
from authority import (
    AuthorityError,
    grant_scope_authority,
    is_scope_authorized,
    invalidate_affected_scopes,
    GATE_EVIDENCE_REQUIREMENTS,
    attach_validated_evidence,
)
from migrate import migrate_v04_to_v05


def _minimal_v04():
    """Build a minimal valid-enough v0.4-style document for unit tests."""
    return {
        "schema_version": "silicana-sds-v0.4-unified-candidate",
        "project_id": "TEST-PROJ",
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
            {
                "id": "PRODUCT:ROOT",
                "kind": "PRODUCT",
                "name": "TestProduct",
                "status": "CANDIDATE",
                "source_refs": [],
                "data": {},
            },
            {
                "id": "BLOCK:A",
                "kind": "BLOCK",
                "name": "BlockA",
                "status": "CANDIDATE",
                "source_refs": [],
                "data": {},
            },
            {
                "id": "BLOCK:B",
                "kind": "BLOCK",
                "name": "BlockB",
                "status": "CANDIDATE",
                "source_refs": [],
                "data": {},
            },
            {
                "id": "EVIDENCE:REVIEW1",
                "kind": "EVIDENCE",
                "name": "DesignReview",
                "status": "CANDIDATE",
                "source_refs": [],
                "data": {
                    "kind": "review",
                    "supports": ["PRODUCT:ROOT", "BLOCK:A", "BLOCK:B"],
                    "tool": "human",
                },
            },
            {
                "id": "EVIDENCE:DEF1",
                "kind": "EVIDENCE",
                "name": "DefinitionComplete",
                "status": "CANDIDATE",
                "source_refs": [],
                "data": {
                    "kind": "definition_complete",
                    "supports": ["BLOCK:A", "BLOCK:B"],
                    "tool": "checklist",
                },
            },
        ],
        "edges": [
            {
                "id": "EDGE:1",
                "kind": "CONTAINS",
                "from": "PRODUCT:ROOT",
                "to": "BLOCK:A",
                "source_refs": [],
                "data": {},
            },
            {
                "id": "EDGE:2",
                "kind": "CONTAINS",
                "from": "PRODUCT:ROOT",
                "to": "BLOCK:B",
                "source_refs": [],
                "data": {},
            },
        ],
        "coverage": {
            "scope": "BOUNDED_RESEARCH",
            "topology_complete": False,
            "pins_complete": False,
            "address_map_complete": False,
            "csr_complete": False,
            "clock_reset_complete": False,
            "ip_qualification_complete": False,
        },
        "authorizations": {
            "customer_approved": False,
            "engineering_implementation": False,
            "dmc_dispatch": False,
            "release_approved": False,
        },
    }



def _ready(doc, scope=None):
    """Migrate and attach validated evidence for common gates."""
    from migrate import migrate_v04_to_v05
    from authority import attach_validated_evidence
    d = migrate_v04_to_v05(doc)
    scope = scope or ["PRODUCT:ROOT", "BLOCK:A", "BLOCK:B"]
    d = attach_validated_evidence(d, evidence_id="EVIDENCE:REVIEW1", kind="review",
                                  supports=scope, provenance="VALIDATED_REVIEW_RECORD")
    d = attach_validated_evidence(d, evidence_id="EVIDENCE:DEF1", kind="definition_complete",
                                  supports=["BLOCK:A", "BLOCK:B"], provenance="VALIDATED_TOOL_OUTPUT")
    return d

class TestEngineeringDigest(unittest.TestCase):
    def test_digest_stable_under_auth_change(self):
        doc = migrate_v04_to_v05(_minimal_v04())
        d1 = engineering_digest(doc)
        # Mutate only authority state
        doc2 = copy.deepcopy(doc)
        doc2["authorizations"]["customer_approved"] = True
        doc2["authorization_log"] = [{"tx_id": "X"}]
        d2 = engineering_digest(doc2)
        self.assertEqual(d1, d2, "engineering digest must ignore authorization state")

    def test_digest_changes_on_node_edit(self):
        doc = migrate_v04_to_v05(_minimal_v04())
        d1 = engineering_digest(doc)
        doc["nodes"][1]["data"] = {"changed": True}
        d2 = engineering_digest(doc)
        self.assertNotEqual(d1, d2)

    def test_payload_excludes_auth(self):
        doc = migrate_v04_to_v05(_minimal_v04())
        payload = extract_engineering_payload(doc)
        self.assertNotIn("authorizations", payload)
        self.assertNotIn("authorization_log", payload)
        self.assertNotIn("scope_authorizations", payload)


class TestMigration(unittest.TestCase):
    def test_migrate_sets_v05_and_clean_auth(self):
        v04 = _minimal_v04()
        v05 = migrate_v04_to_v05(v04)
        self.assertIn("v0.5", v05["schema_version"])
        self.assertFalse(any(v05["authorizations"].values()))
        self.assertEqual(v05["authorization_log"], [])
        self.assertIn("engineering_digest", v05)
        self.assertEqual(v05["parent_revision"], 0)

    def test_migrate_preserves_nodes(self):
        v04 = _minimal_v04()
        v05 = migrate_v04_to_v05(v04)
        self.assertEqual(len(v05["nodes"]), len(v04["nodes"]))
        self.assertEqual(v05["nodes"][0]["id"], "PRODUCT:ROOT")


class TestAuthorityGrants(unittest.TestCase):
    def test_grant_product_intent_with_review_evidence(self):
        doc = _ready(_minimal_v04())
        scope = ["PRODUCT:ROOT", "BLOCK:A", "BLOCK:B"]
        out = grant_scope_authority(
            doc,
            gate="PRODUCT_INTENT",
            scope_node_ids=scope,
            actor="reviewer@example.com",
            actor_class="AUTHENTICATED_REVIEWER",
            auth_context="SILICANA_TEST_AUTH_CONTEXT_V1",
        )
        ok, reason = is_scope_authorized(out, "PRODUCT_INTENT", scope)
        self.assertTrue(ok, reason)
        self.assertTrue(out["authorizations"]["customer_approved"])

    def test_local_actor_rejected_for_production_gate(self):
        doc = _ready(_minimal_v04())
        with self.assertRaises(AuthorityError):
            grant_scope_authority(
                doc,
                gate="PRODUCT_INTENT",
                scope_node_ids=["PRODUCT:ROOT"],
                actor="local",
                actor_class="LOCAL_UNAUTHENTICATED",
            )

    def test_missing_evidence_rejected(self):
        doc = migrate_v04_to_v05(_minimal_v04())
        # No validated evidence attached
        with self.assertRaises(AuthorityError):
            grant_scope_authority(
                doc,
                gate="PRODUCT_INTENT",
                scope_node_ids=["PRODUCT:ROOT"],
                actor="r@x.com",
                actor_class="AUTHENTICATED_REVIEWER",
                auth_context="SILICANA_TEST_AUTH_CONTEXT_V1",
            )


class TestScopeSpecificInvalidation(unittest.TestCase):
    def test_unrelated_scope_survives(self):
        doc = _ready(_minimal_v04(), scope=["BLOCK:A"])
        doc = grant_scope_authority(
            doc,
            gate="PRODUCT_INTENT",
            scope_node_ids=["BLOCK:A"],
            actor="r@x.com",
            actor_class="AUTHENTICATED_REVIEWER",
            auth_context="SILICANA_TEST_AUTH_CONTEXT_V1",
        )
        # Change BLOCK:B only (sibling; fingerprint of BLOCK:A includes parent but not sibling data if no dep)
        doc["nodes"] = [
            ({**n, "data": {"edited": True}} if n["id"] == "BLOCK:B" else n)
            for n in doc["nodes"]
        ]
        doc["engineering_digest"] = engineering_digest(doc)
        doc = invalidate_affected_scopes(doc, ["BLOCK:B"])
        ok, reason = is_scope_authorized(doc, "PRODUCT_INTENT", ["BLOCK:A"])
        self.assertTrue(ok, f"BLOCK:A auth should survive: {reason}")

    def test_affected_scope_invalidated(self):
        doc = _ready(_minimal_v04(), scope=["BLOCK:A"])
        doc = grant_scope_authority(
            doc,
            gate="PRODUCT_INTENT",
            scope_node_ids=["BLOCK:A"],
            actor="r@x.com",
            actor_class="AUTHENTICATED_REVIEWER",
            auth_context="SILICANA_TEST_AUTH_CONTEXT_V1",
        )
        doc["nodes"] = [
            ({**n, "data": {"edited": True}} if n["id"] == "BLOCK:A" else n)
            for n in doc["nodes"]
        ]
        doc["engineering_digest"] = engineering_digest(doc)
        doc = invalidate_affected_scopes(doc, ["BLOCK:A"])
        ok, reason = is_scope_authorized(doc, "PRODUCT_INTENT", ["BLOCK:A"])
        self.assertFalse(ok)


class TestFingerprint(unittest.TestCase):
    def test_fingerprint_changes_with_dependency(self):
        doc = migrate_v04_to_v05(_minimal_v04())
        fp1 = scoped_dependency_fingerprint(doc, ["BLOCK:A"])
        # Edit a contained dependency edge target content
        for n in doc["nodes"]:
            if n["id"] == "BLOCK:A":
                n["data"] = {"x": 1}
        fp2 = scoped_dependency_fingerprint(doc, ["BLOCK:A"])
        self.assertNotEqual(fp1, fp2)


class TestGateEvidence(unittest.TestCase):
    def test_implementation_requires_definition_complete(self):
        scope = ["BLOCK:A", "BLOCK:B"]
        doc = _ready(_minimal_v04(), scope=scope)
        # I2.2: justified exclusions for contracts not in this minimal fixture
        for area in ("ports_interfaces", "clock", "reset", "csr_address", "hierarchy", "ip_binding"):
            doc["nodes"].append({
                "id": f"EXCL:{area}", "kind": "CONTRACT_EXCLUSION", "name": area,
                "status": "CANDIDATE", "origin": "ENGINEERING_PROPOSAL",
                "source_refs": [], "source_line": None,
                "data": {
                    "area": area,
                    "justification": f"Minimal unit-test fixture intentionally excludes {area} obligations",
                    "scope_node_ids": scope,
                    "contract_exclusion": True,
                },
            })
        from engineering import engineering_digest
        doc["engineering_digest"] = engineering_digest(doc)
        # Re-bind evidence fingerprints after node changes
        from authority import attach_validated_evidence
        doc = attach_validated_evidence(doc, evidence_id="EVIDENCE:REVIEW1", kind="review",
                                        supports=scope, provenance="VALIDATED_REVIEW_RECORD")
        doc = attach_validated_evidence(doc, evidence_id="EVIDENCE:DEF1", kind="definition_complete",
                                        supports=scope, provenance="VALIDATED_TOOL_OUTPUT")
        doc = grant_scope_authority(
            doc,
            gate="PRODUCT_INTENT",
            scope_node_ids=scope,
            actor="r@x.com",
            actor_class="AUTHENTICATED_REVIEWER",
            auth_context="SILICANA_TEST_AUTH_CONTEXT_V1",
        )
        out = grant_scope_authority(
            doc,
            gate="IMPLEMENTATION",
            scope_node_ids=scope,
            actor="r@x.com",
            actor_class="AUTHENTICATED_REVIEWER",
            auth_context="SILICANA_TEST_AUTH_CONTEXT_V1",
        )
        ok, _ = is_scope_authorized(out, "IMPLEMENTATION", scope)
        self.assertTrue(ok)


if __name__ == "__main__":
    unittest.main()

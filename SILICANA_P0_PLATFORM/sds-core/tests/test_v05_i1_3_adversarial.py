#!/usr/bin/env python3
"""I1.3 adversarial tests: evidence registry + transaction digest integrity."""
from __future__ import annotations
import copy, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import unified_sds as u
from engineering import engineering_digest, scoped_dependency_fingerprint, sha256_hex
from authority import (
    AuthorityError, grant_scope_authority, is_scope_authorized,
    attach_validated_evidence,
)
from migrate import migrate_v04_to_v05

def _minimal():
    return {
        "schema_version": "silicana-sds-v0.4-unified-candidate",
        "project_id": "ADV13", "revision": 0, "maturity": "SOURCE_INTAKE",
        "intake": {"legacy_schema": "t", "original_file_sha256": "a", "record_set_revision": 0,
                   "records_sha256": u.sha([]), "records": [], "approved": False},
        "source_catalog": [], "fixture_identity": {"provenance": "TEST"},
        "nodes": [
            {"id": "PRODUCT:ROOT", "kind": "PRODUCT", "name": "P", "status": "CANDIDATE", "source_refs": [], "data": {}},
            {"id": "BLOCK:A", "kind": "BLOCK", "name": "A", "status": "CANDIDATE", "source_refs": [], "data": {}},
        ],
        "edges": [
            {"id": "E1", "kind": "CONTAINS", "from": "PRODUCT:ROOT", "to": "BLOCK:A", "source_refs": [], "data": {}},
        ],
        "coverage": {"scope": "BOUNDED_RESEARCH", "topology_complete": False, "pins_complete": False,
                     "address_map_complete": False, "csr_complete": False, "clock_reset_complete": False,
                     "ip_qualification_complete": False},
        "authorizations": {"customer_approved": False, "engineering_implementation": False,
                           "dmc_dispatch": False, "release_approved": False},
    }

AUTH = dict(actor="r@x.com", actor_class="AUTHENTICATED_REVIEWER",
            auth_context="SILICANA_TEST_AUTH_CONTEXT_V1")


class TestEvidenceRegistry(unittest.TestCase):
    def test_caller_inserted_unregistered_evidence_rejected(self):
        """Spoofed VALIDATED_REVIEW_RECORD without registry entry must not satisfy gate."""
        doc = migrate_v04_to_v05(_minimal())
        scope = ["BLOCK:A"]
        fp = scoped_dependency_fingerprint(doc, scope)
        # Caller inserts EVIDENCE with perfect-looking fields but NO registry entry
        doc["nodes"].append({
            "id": "EV:SPOOF",
            "kind": "EVIDENCE",
            "name": "spoof",
            "status": "CANDIDATE",
            "source_refs": [],
            "data": {
                "kind": "review",
                "supports": scope,
                "provenance": "VALIDATED_REVIEW_RECORD",
                "tool": "attacker",
                "applicable_scope_fingerprint": fp,
            },
        })
        doc["engineering_digest"] = engineering_digest(doc)
        with self.assertRaises(AuthorityError) as cm:
            grant_scope_authority(doc, gate="PRODUCT_INTENT", scope_node_ids=scope, **AUTH)
        self.assertIn("evidence", str(cm.exception).lower())

    def test_registered_evidence_accepted(self):
        doc = migrate_v04_to_v05(_minimal())
        scope = ["BLOCK:A"]
        doc = attach_validated_evidence(
            doc, evidence_id="EV:R", kind="review", supports=scope,
            provenance="VALIDATED_REVIEW_RECORD",
        )
        out = grant_scope_authority(doc, gate="PRODUCT_INTENT", scope_node_ids=scope, **AUTH)
        ok, reason = is_scope_authorized(out, "PRODUCT_INTENT", scope)
        self.assertTrue(ok, reason)

    def test_tampered_registered_evidence_content_rejected(self):
        doc = migrate_v04_to_v05(_minimal())
        scope = ["BLOCK:A"]
        doc = attach_validated_evidence(
            doc, evidence_id="EV:R", kind="review", supports=scope,
            provenance="VALIDATED_REVIEW_RECORD",
        )
        # Tamper node content after registration
        for n in doc["nodes"]:
            if n["id"] == "EV:R":
                n["data"]["tool"] = "tampered"
        doc["engineering_digest"] = engineering_digest(doc)
        with self.assertRaises(AuthorityError):
            grant_scope_authority(doc, gate="PRODUCT_INTENT", scope_node_ids=scope, **AUTH)


class TestTransactionDigestIntegrity(unittest.TestCase):
    def test_altered_actor_invalidates_authorization(self):
        doc = migrate_v04_to_v05(_minimal())
        scope = ["BLOCK:A"]
        doc = attach_validated_evidence(
            doc, evidence_id="EV:R", kind="review", supports=scope,
            provenance="VALIDATED_REVIEW_RECORD",
        )
        doc = grant_scope_authority(doc, gate="PRODUCT_INTENT", scope_node_ids=scope, **AUTH)
        ok, _ = is_scope_authorized(doc, "PRODUCT_INTENT", scope)
        self.assertTrue(ok)
        # Alter actor in the log transaction
        for tx in doc["authorization_log"]:
            if tx.get("gate") == "PRODUCT_INTENT":
                tx["actor"] = "attacker@evil.com"
        ok2, reason = is_scope_authorized(doc, "PRODUCT_INTENT", scope)
        self.assertFalse(ok2)
        self.assertIn("digest", reason.lower())

    def test_altered_tx_digest_field_rejected(self):
        doc = migrate_v04_to_v05(_minimal())
        scope = ["BLOCK:A"]
        doc = attach_validated_evidence(
            doc, evidence_id="EV:R", kind="review", supports=scope,
            provenance="VALIDATED_REVIEW_RECORD",
        )
        doc = grant_scope_authority(doc, gate="PRODUCT_INTENT", scope_node_ids=scope, **AUTH)
        for tx in doc["authorization_log"]:
            if tx.get("gate") == "PRODUCT_INTENT":
                tx["tx_digest"] = "0" * 64
        ok, reason = is_scope_authorized(doc, "PRODUCT_INTENT", scope)
        self.assertFalse(ok)
        self.assertIn("digest", reason.lower())

    def test_unchanged_transaction_still_valid(self):
        doc = migrate_v04_to_v05(_minimal())
        scope = ["BLOCK:A"]
        doc = attach_validated_evidence(
            doc, evidence_id="EV:R", kind="review", supports=scope,
            provenance="VALIDATED_REVIEW_RECORD",
        )
        doc = grant_scope_authority(doc, gate="PRODUCT_INTENT", scope_node_ids=scope, **AUTH)
        ok, reason = is_scope_authorized(doc, "PRODUCT_INTENT", scope)
        self.assertTrue(ok, reason)


if __name__ == "__main__":
    unittest.main()


class TestCorruptedPrerequisiteCannotAuthorize(unittest.TestCase):
    def test_corrupted_product_intent_blocks_implementation(self):
        """A modified PRODUCT_INTENT tx must not satisfy IMPLEMENTATION prerequisite."""
        doc = migrate_v04_to_v05(_minimal())
        scope = ["BLOCK:A"]
        doc = attach_validated_evidence(
            doc, evidence_id="EV:R", kind="review", supports=scope,
            provenance="VALIDATED_REVIEW_RECORD",
        )
        doc = attach_validated_evidence(
            doc, evidence_id="EV:D", kind="definition_complete", supports=scope,
            provenance="VALIDATED_TOOL_OUTPUT",
        )
        doc = grant_scope_authority(doc, gate="PRODUCT_INTENT", scope_node_ids=scope, **AUTH)
        ok, _ = is_scope_authorized(doc, "PRODUCT_INTENT", scope)
        self.assertTrue(ok)
        # Corrupt the PRODUCT_INTENT transaction actor
        for tx in doc["authorization_log"]:
            if tx.get("gate") == "PRODUCT_INTENT":
                tx["actor"] = "attacker@evil.com"
        # PRODUCT_INTENT itself must now fail
        ok2, reason = is_scope_authorized(doc, "PRODUCT_INTENT", scope)
        self.assertFalse(ok2)
        # IMPLEMENTATION must also be rejected (prerequisite not validly held)
        with self.assertRaises(AuthorityError) as cm:
            grant_scope_authority(doc, gate="IMPLEMENTATION", scope_node_ids=scope, **AUTH)
        self.assertIn("PRODUCT_INTENT", str(cm.exception))

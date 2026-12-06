#!/usr/bin/env python3
"""I2.1 — Additive schema, dual-read, maturity gating."""
from __future__ import annotations
import copy, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import unified_sds as u
from migrate import migrate_v04_to_v05
from authority import grant_scope_authority, attach_validated_evidence, AuthorityError
from maturity import advance_maturity
from engineering import engineering_digest

def _minimal_v04():
    return {
        "schema_version": "silicana-sds-v0.4-unified-candidate",
        "project_id": "I21", "revision": 0, "maturity": "SOURCE_INTAKE",
        "intake": {"legacy_schema": "t", "original_file_sha256": "a", "record_set_revision": 0,
                   "records_sha256": u.sha([]), "records": [], "approved": False},
        "source_catalog": [],
        "fixture_identity": {"provenance": "TEST", "facts_sha256": "00", "source_snapshot_pinned": False},
        "nodes": [
            {"id": "PRODUCT:ROOT", "kind": "PRODUCT", "name": "P", "status": "CANDIDATE",
             "origin": "CUSTOMER_SOURCE", "source_refs": [], "source_line": None, "data": {}},
            {"id": "BLOCK:A", "kind": "BLOCK", "name": "A", "status": "CANDIDATE",
             "origin": "CUSTOMER_SOURCE", "source_refs": [], "source_line": None, "data": {}},
        ],
        "edges": [{"id": "E1", "kind": "CONTAINS", "src": "PRODUCT:ROOT", "dst": "BLOCK:A",
                   "source_refs": [], "source_line": None, "data": {}}],
        "coverage": {"scope": "BOUNDED_RESEARCH", "topology_complete": False, "pins_complete": False,
                     "address_map_complete": False, "csr_complete": False, "clock_reset_complete": False,
                     "ip_qualification_complete": False},
        "authorizations": {"customer_approved": False, "engineering_implementation": False,
                           "dmc_dispatch": False, "release_approved": False},
    }

AUTH = dict(actor="r@x.com", actor_class="AUTHENTICATED_REVIEWER",
            auth_context="SILICANA_TEST_AUTH_CONTEXT_V1")


class TestDualRead(unittest.TestCase):
    def test_v04_document_still_schema_valid(self):
        doc = _minimal_v04()
        issues = [i for i in u.validate(doc) if i["severity"] == "ERROR"]
        # may have other structural issues; schema_version must not be one
        schema_errs = [i for i in issues if i["code"] == "SCHEMA" and "schema_version" in i.get("where", "")]
        self.assertEqual(schema_errs, [])

    def test_v04_true_authorization_still_rejected(self):
        doc = _minimal_v04()
        doc["authorizations"]["customer_approved"] = True
        issues = u.validate(doc)
        codes = [i["code"] for i in issues if i["severity"] == "ERROR"]
        self.assertTrue(
            "UNAUTHORIZED_PROMOTION" in codes or "SCHEMA" in codes,
            f"expected auth rejection, got {codes}",
        )

    def test_migration_produces_v05(self):
        v05 = migrate_v04_to_v05(_minimal_v04())
        self.assertEqual(v05["schema_version"], "silicana-sds-v0.5")
        self.assertIn("engineering_digest", v05)
        self.assertFalse(any(v05["authorizations"].values()))


class TestMaturityGating(unittest.TestCase):
    def test_cannot_label_implementation_ready_without_authority(self):
        doc = migrate_v04_to_v05(_minimal_v04())
        doc["maturity"] = "IMPLEMENTATION_READY"
        issues = u.validate(doc)
        codes = [i["code"] for i in issues if i["severity"] == "ERROR"]
        self.assertIn("MATURITY_WITHOUT_AUTHORITY", codes)

    def test_advance_maturity_requires_gate(self):
        doc = migrate_v04_to_v05(_minimal_v04())
        # Can step exploration without gate
        doc["maturity"] = "EXPLORATION"
        out = advance_maturity(doc, "INTEGRATION_CANDIDATE")
        self.assertEqual(out["maturity"], "INTEGRATION_CANDIDATE")
        with self.assertRaises(AuthorityError):
            advance_maturity(out, "PRODUCT_INTENT_BASELINE")

    def test_advance_with_valid_authority(self):
        doc = migrate_v04_to_v05(_minimal_v04())
        scope = ["PRODUCT:ROOT", "BLOCK:A"]
        doc["scope_boundary"] = scope
        doc = attach_validated_evidence(
            doc, evidence_id="EV:R", kind="review", supports=scope,
            provenance="VALIDATED_REVIEW_RECORD",
        )
        doc = grant_scope_authority(doc, gate="PRODUCT_INTENT", scope_node_ids=scope, **AUTH)
        doc["maturity"] = "INTEGRATION_CANDIDATE"
        out = advance_maturity(doc, "PRODUCT_INTENT_BASELINE")
        self.assertEqual(out["maturity"], "PRODUCT_INTENT_BASELINE")
        issues = [i for i in u.validate(out) if i["severity"] == "ERROR" and "MATURITY" in i["code"]]
        self.assertEqual(issues, [])

    def test_skip_maturity_rejected(self):
        doc = migrate_v04_to_v05(_minimal_v04())
        doc["maturity"] = "SOURCE_INTAKE"
        with self.assertRaises(AuthorityError):
            advance_maturity(doc, "IMPLEMENTATION_READY")


class TestUnsupportedVersion(unittest.TestCase):
    def test_unknown_schema_version_schema_error(self):
        doc = _minimal_v04()
        doc["schema_version"] = "silicana-sds-v9.9-bogus"
        issues = u.validate(doc)
        self.assertTrue(any(i["code"] == "SCHEMA" for i in issues if i["severity"] == "ERROR"))


if __name__ == "__main__":
    unittest.main()

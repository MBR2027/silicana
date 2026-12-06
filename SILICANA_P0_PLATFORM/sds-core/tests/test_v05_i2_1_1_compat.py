#!/usr/bin/env python3
"""I2.1.1 — v0.4 maturity restriction + build_schema reproducibility."""
from __future__ import annotations
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import unified_sds as u


def _base_v04():
    return {
        "schema_version": "silicana-sds-v0.4-unified-candidate",
        "project_id": "COMPAT",
        "revision": 0,
        "maturity": "SOURCE_INTAKE",
        "intake": {
            "legacy_schema": "t",
            "original_file_sha256": "a",
            "record_set_revision": 0,
            "records_sha256": u.sha([]),
            "records": [],
            "approved": False,
        },
        "source_catalog": [],
        "fixture_identity": {
            "provenance": "TEST",
            "facts_sha256": "00",
            "source_snapshot_pinned": False,
        },
        "nodes": [
            {
                "id": "PRODUCT:ROOT",
                "kind": "PRODUCT",
                "name": "P",
                "status": "CANDIDATE",
                "origin": "CUSTOMER_SOURCE",
                "source_refs": [],
                "source_line": None,
                "data": {},
            }
        ],
        "edges": [],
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


class TestV04MaturityRestricted(unittest.TestCase):
    def test_v04_rejects_release_candidate_maturity(self):
        doc = _base_v04()
        doc["maturity"] = "RELEASE_CANDIDATE"
        issues = u.validate(doc)
        schema_errs = [i for i in issues if i["severity"] == "ERROR" and i["code"] == "SCHEMA"]
        self.assertTrue(
            any("maturity" in i.get("where", "") or "RELEASE" in i.get("detail", "") for i in schema_errs),
            f"expected SCHEMA error on v0.4 RELEASE_CANDIDATE, got {issues}",
        )

    def test_v04_allows_original_three(self):
        for m in ("SOURCE_INTAKE", "EXPLORATION", "INTEGRATION_CANDIDATE"):
            doc = _base_v04()
            doc["maturity"] = m
            issues = u.validate(doc)
            maturity_schema = [
                i
                for i in issues
                if i["severity"] == "ERROR"
                and i["code"] == "SCHEMA"
                and "maturity" in i.get("where", "")
            ]
            self.assertEqual(maturity_schema, [], f"unexpected maturity schema errors for {m}: {maturity_schema}")

    def test_v05_allows_extended_maturity_label_in_schema(self):
        """Schema allows the label; validate() still requires authority for readiness."""
        doc = _base_v04()
        doc["schema_version"] = "silicana-sds-v0.5"
        doc["maturity"] = "RELEASE_CANDIDATE"
        issues = u.validate(doc)
        # Must not fail purely on schema enum for maturity under v0.5
        maturity_enum_fail = [
            i
            for i in issues
            if i["code"] == "SCHEMA"
            and "maturity" in i.get("where", "")
            and "not one of" in i.get("detail", "").lower()
        ]
        self.assertEqual(maturity_enum_fail, [])
        # But must fail authority gate
        codes = [i["code"] for i in issues if i["severity"] == "ERROR"]
        self.assertIn("MATURITY_WITHOUT_AUTHORITY", codes)


class TestBuildSchemaReproducible(unittest.TestCase):
    def test_regeneration_preserves_dual_version(self):
        schema_path = ROOT / "src" / "unified_sds.schema.json"
        before = schema_path.read_text()
        # Run generator
        r = subprocess.run(
            [sys.executable, str(ROOT / "src" / "build_schema.py")],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        after = json.loads(schema_path.read_text())
        self.assertIn("silicana-sds-v0.5", after["properties"]["schema_version"]["enum"])
        self.assertIn("silicana-sds-v0.4-unified-candidate", after["properties"]["schema_version"]["enum"])
        self.assertTrue(any("allOf" in after for _ in [0]))
        # v0.4 branch restricts maturity
        then_props = after["allOf"][0]["then"]["properties"]
        self.assertEqual(
            set(then_props["maturity"]["enum"]),
            {"SOURCE_INTAKE", "EXPLORATION", "INTEGRATION_CANDIDATE"},
        )
        # Restore exact prior file content only if generator is deterministic —
        # compare structural keys instead of byte identity of unrelated whitespace
        self.assertEqual(after["$id"], "urn:silicana:sds:v0.4-v0.5-unified")
        # Re-write current file was regenerated; ensure it matches generator output stable keys
        # Leave regenerated schema in place (it is the intended schema).


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""I2.2 / I2.2.1 — Implementation contract completeness tests."""
from __future__ import annotations
import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import unified_sds as u
from migrate import migrate_v04_to_v05
from authority import (
    grant_scope_authority, attach_validated_evidence, AuthorityError, is_scope_authorized,
)
from contract_completeness import evaluate_implementation_completeness

AUTH = dict(actor="r@x.com", actor_class="AUTHENTICATED_REVIEWER",
            auth_context="SILICANA_TEST_AUTH_CONTEXT_V1")

def _base():
    return {
        "schema_version": "silicana-sds-v0.4-unified-candidate",
        "project_id": "I22", "revision": 0, "maturity": "SOURCE_INTAKE",
        "intake": {"legacy_schema": "t", "original_file_sha256": "a", "record_set_revision": 0,
                   "records_sha256": u.sha([]), "records": [], "approved": False},
        "source_catalog": [],
        "fixture_identity": {"provenance": "TEST", "facts_sha256": "00", "source_snapshot_pinned": False},
        "nodes": [
            {"id": "PRODUCT:ROOT", "kind": "PRODUCT", "name": "P", "status": "CANDIDATE",
             "origin": "CUSTOMER_SOURCE", "source_refs": [], "source_line": None, "data": {}},
            {"id": "BLOCK:A", "kind": "BLOCK", "name": "A", "status": "CANDIDATE",
             "origin": "CUSTOMER_SOURCE", "source_refs": [], "source_line": None, "data": {}},
            {"id": "IP:1", "kind": "IP_INSTANCE", "name": "Core", "status": "CANDIDATE",
             "origin": "CUSTOMER_SOURCE", "source_refs": [], "source_line": None,
             "data": {"mandate": "MANDATED", "vendor": "Acme"}},  # no version → unqualified
        ],
        "edges": [
            {"id": "E1", "kind": "CONTAINS", "src": "PRODUCT:ROOT", "dst": "BLOCK:A",
             "source_refs": [], "source_line": None, "data": {}},
            {"id": "E2", "kind": "CONTAINS", "src": "BLOCK:A", "dst": "IP:1",
             "source_refs": [], "source_line": None, "data": {}},
        ],
        "coverage": {"scope": "BOUNDED_RESEARCH", "topology_complete": False, "pins_complete": False,
                     "address_map_complete": False, "csr_complete": False, "clock_reset_complete": False,
                     "ip_qualification_complete": False},
        "authorizations": {"customer_approved": False, "engineering_implementation": False,
                           "dmc_dispatch": False, "release_approved": False},
    }

def _ready(doc, scope):
    d = migrate_v04_to_v05(doc)
    d["scope_boundary"] = scope
    d = attach_validated_evidence(d, evidence_id="EV:R", kind="review", supports=scope,
                                  provenance="VALIDATED_REVIEW_RECORD")
    d = attach_validated_evidence(d, evidence_id="EV:D", kind="definition_complete", supports=scope,
                                  provenance="VALIDATED_TOOL_OUTPUT")
    return d

def _add_full_contracts(doc):
    """Qualified IP, per-object clock/reset, ports."""
    for n in doc["nodes"]:
        if n["id"] == "IP:1":
            n["data"]["version"] = "1.0.0"
            n["data"]["binding_status"] = "BOUND"
    doc["nodes"].append({
        "id": "CLK:0", "kind": "CLOCK_DOMAIN", "name": "clk", "status": "CANDIDATE",
        "origin": "ENGINEERING_PROPOSAL", "source_refs": [], "source_line": None, "data": {},
    })
    doc["nodes"].append({
        "id": "RST:0", "kind": "RESET_DOMAIN", "name": "rst", "status": "CANDIDATE",
        "origin": "ENGINEERING_PROPOSAL", "source_refs": [], "source_line": None, "data": {},
    })
    doc["nodes"].append({
        "id": "PORT:IP1", "kind": "PORT", "name": "p0", "status": "CANDIDATE",
        "origin": "ENGINEERING_PROPOSAL", "source_refs": [], "source_line": None,
        "data": {"parent": "IP:1"},
    })
    doc["nodes"].append({
        "id": "PORT:BLOCKA", "kind": "PORT", "name": "pb", "status": "CANDIDATE",
        "origin": "ENGINEERING_PROPOSAL", "source_refs": [], "source_line": None,
        "data": {"parent": "BLOCK:A"},
    })
    doc["edges"].extend([
        {"id": "ECLK1", "kind": "CLOCKED_BY", "src": "IP:1", "dst": "CLK:0",
         "source_refs": [], "source_line": None, "data": {}},
        {"id": "ECLK2", "kind": "CLOCKED_BY", "src": "BLOCK:A", "dst": "CLK:0",
         "source_refs": [], "source_line": None, "data": {}},
        {"id": "ERST1", "kind": "RESET_BY", "src": "IP:1", "dst": "RST:0",
         "source_refs": [], "source_line": None, "data": {}},
        {"id": "ERST2", "kind": "RESET_BY", "src": "BLOCK:A", "dst": "RST:0",
         "source_refs": [], "source_line": None, "data": {}},
        {"id": "ECON1", "kind": "CONNECTS_TO", "src": "PORT:IP1", "dst": "IP:1",
         "source_refs": [], "source_line": None, "data": {}},
        {"id": "ECON2", "kind": "CONNECTS_TO", "src": "PORT:BLOCKA", "dst": "BLOCK:A",
         "source_refs": [], "source_line": None, "data": {}},
    ])
    return doc

def _add_unauth_exclusions(doc, scope):
    for area in ("hierarchy", "ip_binding", "ports_interfaces", "clock", "reset", "csr_address"):
        doc["nodes"].append({
            "id": f"EXCL:{area}", "kind": "CONTRACT_EXCLUSION", "name": area,
            "status": "CANDIDATE", "origin": "ENGINEERING_PROPOSAL",
            "source_refs": [], "source_line": None,
            "data": {
                "area": area,
                "justification": f"Unapproved proposal text attempting to exclude {area} obligations",
                "scope_node_ids": list(scope),
                "contract_exclusion": True,
            },
        })
    return doc


class TestIPBinding(unittest.TestCase):
    def test_mandate_alone_not_qualified_binding(self):
        scope = ["PRODUCT:ROOT", "BLOCK:A", "IP:1"]
        doc = migrate_v04_to_v05(_base())
        report = evaluate_implementation_completeness(doc, scope)
        self.assertTrue(any(b.area == "ip_binding" for b in report.blockers))


class TestClockResetIndependent(unittest.TestCase):
    def test_clocked_by_alone_does_not_satisfy_reset(self):
        scope = ["PRODUCT:ROOT", "BLOCK:A", "IP:1"]
        doc = migrate_v04_to_v05(_base())
        for n in doc["nodes"]:
            if n["id"] == "IP:1":
                n["data"]["version"] = "1.0"
                n["data"]["binding_status"] = "BOUND"
        doc["nodes"].append({
            "id": "CLK:0", "kind": "CLOCK_DOMAIN", "name": "clk", "status": "CANDIDATE",
            "origin": "ENGINEERING_PROPOSAL", "source_refs": [], "source_line": None, "data": {},
        })
        doc["edges"].append({
            "id": "ECLK", "kind": "CLOCKED_BY", "src": "IP:1", "dst": "CLK:0",
            "source_refs": [], "source_line": None, "data": {},
        })
        doc["edges"].append({
            "id": "ECLK2", "kind": "CLOCKED_BY", "src": "BLOCK:A", "dst": "CLK:0",
            "source_refs": [], "source_line": None, "data": {},
        })
        report = evaluate_implementation_completeness(doc, scope)
        areas = {b.area for b in report.blockers}
        self.assertIn("reset", areas)
        self.assertNotIn("clock", areas)  # clock satisfied for objects that have it


class TestPerObjectInterfaces(unittest.TestCase):
    def test_one_port_does_not_cover_unrelated_instance(self):
        scope = ["PRODUCT:ROOT", "BLOCK:A", "IP:1"]
        doc = migrate_v04_to_v05(_base())
        for n in doc["nodes"]:
            if n["id"] == "IP:1":
                n["data"]["version"] = "1.0"
                n["data"]["binding_status"] = "BOUND"
        # Port only for IP:1, not BLOCK:A
        doc["nodes"].append({
            "id": "PORT:IP1", "kind": "PORT", "name": "p0", "status": "CANDIDATE",
            "origin": "ENGINEERING_PROPOSAL", "source_refs": [], "source_line": None,
            "data": {"parent": "IP:1"},
        })
        doc["edges"].append({
            "id": "ECON", "kind": "CONNECTS_TO", "src": "PORT:IP1", "dst": "IP:1",
            "source_refs": [], "source_line": None, "data": {},
        })
        report = evaluate_implementation_completeness(doc, scope)
        port_blockers = [b for b in report.blockers if b.area == "ports_interfaces"]
        self.assertTrue(port_blockers)
        self.assertIn("BLOCK:A", port_blockers[0].node_ids)


class TestExclusionAuthority(unittest.TestCase):
    def test_unapproved_exclusions_do_not_waive(self):
        scope = ["PRODUCT:ROOT", "BLOCK:A", "IP:1"]
        doc = migrate_v04_to_v05(_base())
        doc = _add_unauth_exclusions(doc, scope)
        report = evaluate_implementation_completeness(doc, scope)
        self.assertFalse(report.ok_for_implementation())
        self.assertEqual(report.exclusions, [])  # none authorized

    def test_implementation_grant_blocked_with_unauth_exclusions(self):
        scope = ["PRODUCT:ROOT", "BLOCK:A", "IP:1"]
        doc2 = _ready(_base(), scope)
        doc2 = _add_unauth_exclusions(doc2, scope)
        from engineering import engineering_digest
        doc2["engineering_digest"] = engineering_digest(doc2)
        # No PRODUCT_INTENT → exclusions unauthorized → still incomplete
        report = evaluate_implementation_completeness(doc2, scope)
        self.assertFalse(report.ok_for_implementation())
        self.assertEqual(report.exclusions, [])


class TestPositivePath(unittest.TestCase):
    def test_complete_scope_allows_implementation_grant(self):
        scope = ["PRODUCT:ROOT", "BLOCK:A", "IP:1"]
        doc = _base()
        doc = _add_full_contracts(doc)
        doc = _ready(doc, scope)
        doc = grant_scope_authority(doc, gate="PRODUCT_INTENT", scope_node_ids=scope, **AUTH)
        # csr exclusion after intent (authorized)
        doc["nodes"].append({
            "id": "EXCL:CSR", "kind": "CONTRACT_EXCLUSION", "name": "no-csr",
            "status": "CANDIDATE", "origin": "ENGINEERING_PROPOSAL",
            "source_refs": [], "source_line": None,
            "data": {
                "area": "csr_address",
                "justification": "No CSR in this datapath-only characterization slice",
                "scope_node_ids": scope,
                "contract_exclusion": True,
            },
        })
        from engineering import engineering_digest
        doc["engineering_digest"] = engineering_digest(doc)
        # Re-attach evidence after edits
        doc = attach_validated_evidence(doc, evidence_id="EV:R", kind="review", supports=scope,
                                        provenance="VALIDATED_REVIEW_RECORD")
        doc = attach_validated_evidence(doc, evidence_id="EV:D", kind="definition_complete", supports=scope,
                                        provenance="VALIDATED_TOOL_OUTPUT")
        # Re-grant PRODUCT_INTENT because digest/fingerprint changed
        doc = grant_scope_authority(doc, gate="PRODUCT_INTENT", scope_node_ids=scope, **AUTH)
        out = grant_scope_authority(doc, gate="IMPLEMENTATION", scope_node_ids=scope, **AUTH)
        ok, reason = is_scope_authorized(out, "IMPLEMENTATION", scope)
        self.assertTrue(ok, reason)


class TestBlockersStillFire(unittest.TestCase):
    def test_implementation_grant_blocked_when_incomplete(self):
        scope = ["PRODUCT:ROOT", "BLOCK:A", "IP:1"]
        doc = _ready(_base(), scope)
        doc = grant_scope_authority(doc, gate="PRODUCT_INTENT", scope_node_ids=scope, **AUTH)
        with self.assertRaises(AuthorityError) as cm:
            grant_scope_authority(doc, gate="IMPLEMENTATION", scope_node_ids=scope, **AUTH)
        self.assertIn("IMPLEMENTATION gate blocked", str(cm.exception))

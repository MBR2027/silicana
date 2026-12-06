#!/usr/bin/env python3
"""I1.2 adversarial tests for five residual defects."""
from __future__ import annotations
import copy, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import unified_sds as u
from engineering import engineering_digest, scoped_dependency_fingerprint, DependencyClosureError
from authority import (
    AuthorityError, grant_scope_authority, is_scope_authorized,
    attach_validated_evidence,
)
from migrate import migrate_v04_to_v05

def _minimal():
    return {
        "schema_version": "silicana-sds-v0.4-unified-candidate",
        "project_id": "ADV12", "revision": 0, "maturity": "SOURCE_INTAKE",
        "intake": {"legacy_schema": "t", "original_file_sha256": "a", "record_set_revision": 0,
                   "records_sha256": u.sha([]), "records": [], "approved": False},
        "source_catalog": [], "fixture_identity": {"provenance": "TEST"},
        "nodes": [
            {"id": "PRODUCT:ROOT", "kind": "PRODUCT", "name": "P", "status": "CANDIDATE", "source_refs": [], "data": {}},
            {"id": "BLOCK:A", "kind": "BLOCK", "name": "A", "status": "CANDIDATE", "source_refs": [], "data": {}},
            {"id": "BLOCK:B", "kind": "BLOCK", "name": "B", "status": "CANDIDATE", "source_refs": [], "data": {}},
        ],
        "edges": [
            {"id": "E1", "kind": "CONTAINS", "from": "PRODUCT:ROOT", "to": "BLOCK:A", "source_refs": [], "data": {}},
            {"id": "E2", "kind": "CONTAINS", "from": "PRODUCT:ROOT", "to": "BLOCK:B", "source_refs": [], "data": {}},
        ],
        "coverage": {"scope": "BOUNDED_RESEARCH", "topology_complete": False, "pins_complete": False,
                     "address_map_complete": False, "csr_complete": False, "clock_reset_complete": False,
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


def _with_evidence(doc, scope):
    d = migrate_v04_to_v05(doc)
    d = _exclude_all_contracts(d, scope)
    d = attach_validated_evidence(d, evidence_id="EV:R", kind="review", supports=scope,
                                  provenance="VALIDATED_REVIEW_RECORD")
    d = attach_validated_evidence(d, evidence_id="EV:D", kind="definition_complete", supports=scope,
                                  provenance="VALIDATED_TOOL_OUTPUT")
    return d


class TestDefect1_IndependentScopeJustification(unittest.TestCase):
    def test_bypass_without_justification_rejected(self):
        scope = ["BLOCK:A"]
        doc = _with_evidence(_minimal(), scope)
        with self.assertRaises(AuthorityError) as cm:
            grant_scope_authority(
                doc, gate="IMPLEMENTATION", scope_node_ids=scope, **AUTH,
                independently_authorized_engineering_scope=True,
                # no justification
            )
        self.assertIn("justification", str(cm.exception).lower())

    def test_short_justification_rejected(self):
        scope = ["BLOCK:A"]
        doc = _with_evidence(_minimal(), scope)
        with self.assertRaises(AuthorityError):
            grant_scope_authority(
                doc, gate="IMPLEMENTATION", scope_node_ids=scope, **AUTH,
                independently_authorized_engineering_scope=True,
                independent_scope_justification="too short",
            )

    def test_valid_justification_allows_independent_scope(self):
        scope = ["BLOCK:A"]
        doc = _with_evidence(_minimal(), scope)
        # I2.2.1: independent IMPLEMENTATION still requires contracts (exclusions need PRODUCT_INTENT)
        doc["nodes"].extend([
            {"id": "CLK:A", "kind": "CLOCK_DOMAIN", "name": "clk", "status": "CANDIDATE",
             "origin": "ENGINEERING_PROPOSAL", "source_refs": [], "source_line": None, "data": {}},
            {"id": "RST:A", "kind": "RESET_DOMAIN", "name": "rst", "status": "CANDIDATE",
             "origin": "ENGINEERING_PROPOSAL", "source_refs": [], "source_line": None, "data": {}},
            {"id": "PORT:A", "kind": "PORT", "name": "pa", "status": "CANDIDATE",
             "origin": "ENGINEERING_PROPOSAL", "source_refs": [], "source_line": None,
             "data": {"parent": "BLOCK:A"}},
        ])
        doc["edges"].extend([
            {"id": "EC", "kind": "CLOCKED_BY", "src": "BLOCK:A", "dst": "CLK:A",
             "source_refs": [], "source_line": None, "data": {}},
            {"id": "ER", "kind": "RESET_BY", "src": "BLOCK:A", "dst": "RST:A",
             "source_refs": [], "source_line": None, "data": {}},
            {"id": "EP", "kind": "CONNECTS_TO", "src": "PORT:A", "dst": "BLOCK:A",
             "source_refs": [], "source_line": None, "data": {}},
        ])
        from engineering import engineering_digest
        doc["engineering_digest"] = engineering_digest(doc)
        from authority import attach_validated_evidence
        doc = attach_validated_evidence(doc, evidence_id="EV:R", kind="review", supports=scope,
                                        provenance="VALIDATED_REVIEW_RECORD")
        doc = attach_validated_evidence(doc, evidence_id="EV:D", kind="definition_complete", supports=scope,
                                        provenance="VALIDATED_TOOL_OUTPUT")
        out = grant_scope_authority(
            doc, gate="IMPLEMENTATION", scope_node_ids=scope, **AUTH,
            independently_authorized_engineering_scope=True,
            independent_scope_justification="Independent IP block pre-qualified under contract X-12345",
        )
        ok, _ = is_scope_authorized(out, "IMPLEMENTATION", scope)
        self.assertTrue(ok)


class TestDefect2_EvidenceProvenance(unittest.TestCase):
    def test_caller_created_evidence_without_provenance_rejected(self):
        doc = migrate_v04_to_v05(_minimal())
        # Caller fabricates evidence node with kind+supports but no validated provenance
        doc["nodes"].append({
            "id": "EV:FAKE", "kind": "EVIDENCE", "name": "fake", "status": "CANDIDATE",
            "source_refs": [], "data": {"kind": "review", "supports": ["BLOCK:A"], "tool": "me"},
        })
        doc["engineering_digest"] = engineering_digest(doc)
        with self.assertRaises(AuthorityError):
            grant_scope_authority(doc, gate="PRODUCT_INTENT", scope_node_ids=["BLOCK:A"], **AUTH)


class TestDefect3_StaleEvidence(unittest.TestCase):
    def test_evidence_stale_after_content_change(self):
        scope = ["BLOCK:A"]
        doc = _with_evidence(_minimal(), scope)
        # Evidence is valid now
        doc = grant_scope_authority(doc, gate="PRODUCT_INTENT", scope_node_ids=scope, **AUTH)
        # Change engineering content of BLOCK:A
        for n in doc["nodes"]:
            if n["id"] == "BLOCK:A":
                n["data"] = {"changed": True}
        doc["engineering_digest"] = engineering_digest(doc)
        # Re-grant should fail because evidence applicable_scope_fingerprint is stale
        with self.assertRaises(AuthorityError) as cm:
            grant_scope_authority(doc, gate="PRODUCT_INTENT", scope_node_ids=scope, **AUTH)
        self.assertIn("evidence", str(cm.exception).lower())


class TestDefect4_TransactionLineage(unittest.TestCase):
    def test_forged_projection_without_tx_rejected(self):
        scope = ["BLOCK:A"]
        doc = _with_evidence(_minimal(), scope)
        doc = grant_scope_authority(doc, gate="PRODUCT_INTENT", scope_node_ids=scope, **AUTH)
        # Forge: wipe authorization_log but keep scope_authorizations
        doc["authorization_log"] = []
        ok, reason = is_scope_authorized(doc, "PRODUCT_INTENT", scope)
        self.assertFalse(ok)
        self.assertIn("transaction", reason.lower())


class TestDefect5_ReachableUnknownEdges(unittest.TestCase):
    def test_unknown_edge_on_expanded_parent_fails_closed(self):
        doc = migrate_v04_to_v05(_minimal())
        # Unknown edge between parent and something — after CONTAINS expansion
        # of BLOCK:A, PRODUCT:ROOT is in reachable set; edge on parent must fail
        doc["edges"].append({
            "id": "E-UNK", "kind": "WEIRD_DEP", "from": "PRODUCT:ROOT", "to": "BLOCK:B",
            "source_refs": [], "data": {},
        })
        with self.assertRaises(DependencyClosureError):
            scoped_dependency_fingerprint(doc, ["BLOCK:A"])


if __name__ == "__main__":
    unittest.main()

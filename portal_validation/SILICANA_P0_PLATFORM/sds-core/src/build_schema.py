"""Generate unified_sds.schema.json — dual v0.4 / v0.5 (I2.1.1).

Regeneration must preserve:
- v0.4 compatibility (3 maturity states; authorizations const false)
- v0.5 additive maturity states and optional identity/authority fields
- Conditional maturity enum and authorizations via schema if/then
"""
import json
from pathlib import Path

node_kinds = (
    "PRODUCT PACKAGE DIE CHIPLET SUBSYSTEM BLOCK IP_INSTANCE PORT INTERFACE "
    "FABRIC FABRIC_ENDPOINT CLOCK_SOURCE CLOCK_DOMAIN RESET_DOMAIN POWER_DOMAIN "
    "ADDRESS_SPACE ADDRESS_ANCHOR ADDRESS_REGION CSR_BLOCK REGISTER FIELD "
    "DFT_RESOURCE REQUIREMENT CONSTRAINT DECISION OPEN_QUESTION EVIDENCE "
    "TECHNOLOGY IP_CONTRACT CONTRACT_EXCLUSION"
).split()
edge_kinds = (
    "CONTAINS FABRIC_ENDPOINT_OF ROUTE_TO INTENDED_FLOW CONNECTS_TO IMPLEMENTS "
    "CONSTRAINS DEPENDS_ON CLOCKED_BY RESET_BY POWERED_BY MAPS_TO VERIFIED_BY RELATED_TO"
).split()
coverage_fields = (
    "topology_complete pins_complete address_map_complete csr_complete "
    "clock_reset_complete ip_qualification_complete"
).split()
authority_fields = (
    "customer_approved engineering_implementation dmc_dispatch release_approved"
).split()

str_nonempty = {"type": "string", "minLength": 1}
node = {
    "type": "object",
    "additionalProperties": False,
    "required": ["id", "kind", "name", "status", "origin", "source_refs", "source_line", "data"],
    "properties": {
        "id": str_nonempty,
        "kind": {"enum": node_kinds},
        "name": str_nonempty,
        "status": {"enum": ["CANDIDATE", "UNRESOLVED", "REJECTED"]},
        "origin": {
            "enum": [
                "CUSTOMER_SOURCE",
                "SUPPLIER_SOURCE",
                "ENGINEERING_PROPOSAL",
                "EXTRACTED_CANDIDATE",
            ]
        },
        "source_refs": {"type": "array", "items": str_nonempty},
        "source_line": {"type": ["null", "integer"], "minimum": 0},
        "data": {"type": "object"},
    },
}
edge = {
    "type": "object",
    "additionalProperties": False,
    "required": ["id", "kind", "src", "dst", "source_refs", "source_line", "data"],
    "properties": {
        "id": str_nonempty,
        "kind": {"enum": edge_kinds},
        "src": str_nonempty,
        "dst": str_nonempty,
        "source_refs": {"type": "array", "items": str_nonempty},
        "source_line": {"type": ["null", "integer"], "minimum": 0},
        "data": {"type": "object"},
    },
}
intake = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "legacy_schema",
        "original_file_sha256",
        "record_set_revision",
        "records_sha256",
        "records",
        "approved",
    ],
    "properties": {
        "legacy_schema": str_nonempty,
        "original_file_sha256": str_nonempty,
        "record_set_revision": {"type": "integer", "minimum": 0},
        "records_sha256": str_nonempty,
        "records": {"type": "array", "items": {"type": "object"}},
        "approved": {"const": False},
    },
}
source = {
    "type": "object",
    "additionalProperties": False,
    "required": ["id", "locator", "revision", "source_sha256", "verification"],
    "properties": {
        "id": str_nonempty,
        "locator": str_nonempty,
        "revision": {"type": ["string", "null"]},
        "source_sha256": {"type": ["string", "null"]},
        "verification": {"enum": ["CURATED_EXCERPT_ONLY", "FULL_FILE_VERIFIED"]},
    },
}
coverage = {
    "type": "object",
    "additionalProperties": False,
    "required": ["scope"] + coverage_fields,
    "properties": {
        "scope": {"enum": ["PARTIAL_EXCERPT", "INTAKE_ONLY", "BOUNDED_RESEARCH"]},
        **{k: {"type": "boolean"} for k in coverage_fields},
    },
}
# Base authorizations (boolean); v0.4 tightens via if/then
authorities = {
    "type": "object",
    "additionalProperties": False,
    "required": authority_fields,
    "properties": {k: {"type": "boolean"} for k in authority_fields},
}
fixture = {
    "type": "object",
    "additionalProperties": False,
    "required": ["provenance", "facts_sha256", "source_snapshot_pinned"],
    "properties": {
        "provenance": str_nonempty,
        "facts_sha256": {"type": ["string", "null"]},
        "source_snapshot_pinned": {"const": False},
    },
}

# Shared core properties; maturity is constrained per version via allOf if/then
props = {
    "schema_version": {
        "enum": [
            "silicana-sds-v0.4-unified-candidate",
            "silicana-sds-v0.5",
        ]
    },
    "project_id": str_nonempty,
    "revision": {"type": "integer", "minimum": 0},
    # Broad enum for property presence; version-specific restriction in allOf
    "maturity": {
        "enum": [
            "SOURCE_INTAKE",
            "EXPLORATION",
            "INTEGRATION_CANDIDATE",
            "PRODUCT_INTENT_BASELINE",
            "IMPLEMENTATION_READY",
            "RELEASE_CANDIDATE",
        ]
    },
    "intake": {"anyOf": [{"type": "null"}, intake]},
    "source_catalog": {"type": "array", "items": source},
    "fixture_identity": fixture,
    "nodes": {"type": "array", "items": {"$ref": "#/$defs/node"}},
    "edges": {"type": "array", "items": {"$ref": "#/$defs/edge"}},
    "coverage": coverage,
    "authorizations": authorities,
    # v0.5 optional identity / authority fields (ignored by v0.4 docs)
    "parent_revision": {"type": ["integer", "null"]},
    "engineering_digest": {"type": "string"},
    "scope_boundary": {"type": "array", "items": {"type": "string"}},
    "authorization_log": {"type": "array", "items": {"type": "object"}},
    "scope_authorizations": {"type": "object"},
    "evidence_registry": {"type": "object"},
    "work_package_definitions": {"type": "array", "items": {"type": "object"}},
    "migration_note": {"type": "object"},
    "stage_contracts": {"type": "array", "items": {
        "type": "object", "properties": {
            "entry_obligations": {"type": "array", "items": {"$ref": "#/$defs/stage_obligation"}},
            "exit_obligations": {"type": "array", "items": {"$ref": "#/$defs/stage_obligation"}},
        }
    }},
}

v04_maturity = {
    "enum": ["SOURCE_INTAKE", "EXPLORATION", "INTEGRATION_CANDIDATE"]
}
v04_authorities = {
    "type": "object",
    "additionalProperties": False,
    "required": authority_fields,
    "properties": {k: {"const": False} for k in authority_fields},
}

schema = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": "urn:silicana:sds:v0.4-v0.5-unified",
    "title": "SILICANA SDS v0.4 / v0.5 unified schema (additive)",
    "description": (
        "Additive dual-version schema. v0.4 documents remain valid with original "
        "three maturity states and const-false authorizations. v0.5 adds maturity "
        "states and optional engineering/authority identity fields. High maturity "
        "labels require validated scoped authority in validate(), not mere presence."
    ),
    "type": "object",
    "additionalProperties": False,
    "required": [
        "schema_version",
        "project_id",
        "revision",
        "maturity",
        "intake",
        "source_catalog",
        "fixture_identity",
        "nodes",
        "edges",
        "coverage",
        "authorizations",
    ],
    "properties": props,
    "$defs": {"node": node, "edge": edge, "stage_obligation": {
        "type": "object", "additionalProperties": False,
        "required": ["id", "evidence_kind", "acceptance_rule"],
        "properties": {
            "id": str_nonempty, "evidence_kind": str_nonempty,
            "acceptance_rule": {"oneOf": [
                {"const": "PASS"},
                {"type": "object", "additionalProperties": False,
                 "required": ["type", "metric", "comparison", "threshold", "unit"],
                 "properties": {
                     "type": {"const": "METRIC"},
                     "metric": str_nonempty,
                     "comparison": {"enum": [">=", ">", "<=", "<", "=="]},
                     "threshold": {"type": "number"}, "unit": str_nonempty,
                 }},
                {"type": "object", "additionalProperties": False,
                 "required": ["type", "conditions"],
                 "properties": {"type": {"const": "CONDITION_MATRIX"},
                    "conditions": {"type": "array", "minItems": 1,
                        "items": {"type": "object", "additionalProperties": False,
                            "required": ["id", "selectors", "metric", "comparison", "threshold", "unit"],
                            "properties": {"id": str_nonempty,
                                "selectors": {"type": "object", "minProperties": 1,
                                              "additionalProperties": str_nonempty},
                                "metric": str_nonempty,
                                "comparison": {"enum": [">=", ">", "<=", "<", "=="]},
                                "threshold": {"type": "number"}, "unit": str_nonempty}}}}}
            ]},
        }
    }},
    "allOf": [
        {
            "if": {
                "properties": {
                    "schema_version": {"const": "silicana-sds-v0.4-unified-candidate"}
                }
            },
            "then": {
                "properties": {
                    "maturity": v04_maturity,
                    "authorizations": v04_authorities,
                    "stage_contracts": {"maxItems": 0},
                }
            },
        }
    ],
}

# SLC-003.1: preserve canonical EU/CU types during deterministic regeneration.
from engineering_units import extend_unit_schema
extend_unit_schema(schema)

path = Path(__file__).parent / "unified_sds.schema.json"
path.write_text(json.dumps(schema, indent=2) + "\n")
print(path)

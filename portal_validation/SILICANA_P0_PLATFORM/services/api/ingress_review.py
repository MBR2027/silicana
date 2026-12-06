"""Bounded ingress requirement checklist: observations, never SDS qualification.

This module does not validate, approve, or transform canonical SDS contracts.
It records literal source observations and questions for a human reviewer.
"""

from __future__ import annotations


def build_ingress_advisory(note: dict, parent: dict) -> dict:
    """Prepare a conservative, evidence-linked review of one ingress note."""
    text = note["proposed_value"]
    lower = text.lower()
    scope = next(n for n in parent["nodes"] if n["id"] == "SUBSYS:INGRESS")
    control = next((n for n in parent["nodes"] if n["id"] == "REQ:CONTROL"), None)

    # Literal substring matches are source observations, NOT semantic proof.
    literal_terms = {
        term: any(token in lower for token in tokens)
        for term, tokens in {
            "accepted": ("accept",),
            "ordering": ("order",),
            "backpressure": ("backpressure",),
            "loss": ("loss", "lost"),
            "duplication": ("duplicat",),
            "reset": ("reset",),
            "flush": ("flush",),
            "handshake": ("handshake", "ready", "valid"),
        }.items()
    }

    questions = [
        ("acceptance_boundary", "REQUIRES_CUSTOMER_CLARIFICATION",
         "Which interface and handshake event make a transaction accepted?"),
        ("ordering_granularity", "REQUIRES_CUSTOMER_CLARIFICATION",
         "Is ordering global, per flow, per packet, or per beat? Where is it observed?"),
        ("reset_and_flush", "REQUIRES_CUSTOMER_CLARIFICATION",
         "What happens to accepted in-flight transactions during reset and flush?"),
        ("loss_duplication_observation", "REQUIRES_CUSTOMER_CLARIFICATION",
         "At which ingress and egress observation points are loss and duplication counted?"),
        ("backpressure_invariant", "REQUIRES_CUSTOMER_CLARIFICATION",
         "Which ready/valid or credit invariants must hold across backpressure cycles?"),
        ("applicable_interfaces", "REQUIRES_CUSTOMER_CLARIFICATION",
         "Which named ports, protocols, and clock domains are within scope?"),
        ("verification_acceptance", "UNRESOLVED",
         "What measurable assertions, test scenarios, and acceptance evidence establish compliance?"),
        ("sds_consistency", "UNRESOLVED",
         "How does the requirement reconcile with pinned control/backpressure and integration contracts?"),
    ]
    findings = [{
        "key": "canonical_scope_anchor", "state": "ESTABLISHED",
        "basis": "Pinned SDS contains the named subsystem; this is not semantic approval.",
        "evidence": {"kind": "CANONICAL_SDS_NODE", "id": scope["id"], "name": scope["name"]},
        "question": None,
    }]
    findings.extend({
        "key": key, "state": state,
        "basis": "Source wording and pinned SDS have not independently established this contract detail.",
        "evidence": {"kind": "SOURCE_NOTE_PLUS_SDS_PIN", "literal_term_presence_only": True},
        "question": question,
    } for key, state, question in questions)

    return {
        "method": "BOUNDED_INGRESS_CHECKLIST_V1",
        "qualification_outcome": "NOT_SEMANTICALLY_QUALIFIED",
        "reviewer_identity": "UNREVIEWED",
        "allowed_finding_states": ["ESTABLISHED", "UNRESOLVED", "CONFLICTING", "REQUIRES_CUSTOMER_CLARIFICATION"],
        "automatic_observations": {
            "literal_term_presence_only": literal_terms,
            "not_a_language_understanding_or_consistency_proof": True,
        },
        "sds_references": [{"id": scope["id"], "status": scope.get("status")}]
        + ([{"id": control["id"], "status": control.get("status"),
             "detailed_protocols": control.get("data", {}).get("detailed_protocols", "UNSPECIFIED")}] if control else []),
        "findings": findings,
        "independent_reviewer_conclusions": "NOT_PERFORMED",
        "authority": "NONE",
        "requires_human_clarification": True,
    }


"""
SDS v0.5 I2.2.1 — Implementation contract completeness

I2.2.1 corrections:
1. Customer mandate (MANDATED) is not a qualified IP binding; require vendor+version
   or binding_status BOUND/WAIVED, else blocker (or authorized exclusion).
2. Clock and reset are independent obligations.
3. Ports/interfaces evaluated per engineering object in scope.
4. CONTRACT_EXCLUSION requires validated PRODUCT_INTENT (or higher) authorization
   on the exclusion's scope; unapproved ENGINEERING_PROPOSAL text is not sufficient.
"""

from __future__ import annotations
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional, Set
from engineering_units import check_eu_elaboration_surface

IMPLEMENTATION_CONTRACT_AREAS = (
    "hierarchy",
    "ip_binding",
    "ports_interfaces",
    "clock",
    "reset",
    "csr_address",
)

EXCLUSION_KIND = "CONTRACT_EXCLUSION"


@dataclass
class ContractFinding:
    area: str
    severity: str  # BLOCKER | EXCLUDED | SATISFIED | INFO
    message: str
    node_ids: List[str] = field(default_factory=list)
    exclusion_id: Optional[str] = None


@dataclass
class CompletenessReport:
    scope_node_ids: List[str]
    findings: List[ContractFinding]
    blockers: List[ContractFinding]
    exclusions: List[ContractFinding]
    satisfied: List[ContractFinding]

    def ok_for_implementation(self) -> bool:
        return len(self.blockers) == 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "scope_node_ids": self.scope_node_ids,
            "ok_for_implementation": self.ok_for_implementation(),
            "blockers": [asdict(f) for f in self.blockers],
            "exclusions": [asdict(f) for f in self.exclusions],
            "satisfied": [asdict(f) for f in self.satisfied],
            "findings": [asdict(f) for f in self.findings],
        }


class ContractCompletenessError(Exception):
    def __init__(self, message: str, report: CompletenessReport):
        super().__init__(message)
        self.report = report


def _nodes_by_id(sds: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    return {n["id"]: n for n in sds.get("nodes", [])}


def _edges(sds: Dict[str, Any]) -> List[Dict[str, Any]]:
    return list(sds.get("edges", []))


def _exclusion_authorized(sds: Dict[str, Any], excl_scope: List[str]) -> bool:
    """
    I2.2.1 #4: exclusion is only effective if PRODUCT_INTENT (or higher) is
    validated on the exclusion scope via existing authority machinery.
    """
    try:
        from authority import is_scope_authorized
    except Exception:
        return False
    if not excl_scope:
        return False
    for gate in ("PRODUCT_INTENT", "IMPLEMENTATION", "INTEGRATION", "PHYSICAL_RELEASE"):
        ok, _ = is_scope_authorized(sds, gate, excl_scope)
        if ok:
            return True
    return False


def _authorized_exclusions(
    sds: Dict[str, Any], scope: Set[str]
) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for n in sds.get("nodes", []):
        data = n.get("data") or {}
        is_excl = n.get("kind") == EXCLUSION_KIND or data.get("contract_exclusion")
        if not is_excl:
            continue
        area = data.get("area")
        just = (data.get("justification") or "").strip()
        excl_scope = list(data.get("scope_node_ids") or [])
        if not area or len(just) < 20:
            continue
        if excl_scope and not (set(excl_scope) & scope):
            continue
        # Must be authorized on the exclusion scope (or full evaluation scope if omitted)
        auth_scope = excl_scope if excl_scope else list(scope)
        if not _exclusion_authorized(sds, auth_scope):
            continue
        out[area] = {
            "id": n["id"],
            "justification": just,
            "scope_node_ids": auth_scope,
        }
    return out


def _scope_engineering_nodes(sds: Dict[str, Any], scope_ids: List[str]) -> List[Dict[str, Any]]:
    by = _nodes_by_id(sds)
    skip = {"EVIDENCE", EXCLUSION_KIND}
    return [by[i] for i in scope_ids if i in by and by[i].get("kind") not in skip]


def _ip_qualified(ip: Dict[str, Any], authorized_ip_waiver: bool = False) -> bool:
    """A free-form WAIVED status is not authorization to omit an IP contract.

    The existing bounded prototype accepts pinned vendor/version or a BOUND
    binding state. WAIVED requires an independently checked, applicable
    CONTRACT_EXCLUSION; it is not a self-authorizing IP property.
    """
    data = ip.get("data") or {}
    binding = data.get("binding_status")
    if binding == "WAIVED":
        return authorized_ip_waiver
    if binding == "BOUND":
        return True  # Existing I2.2.1 binding-state semantics, intentionally preserved.
    return bool(data.get("vendor") and data.get("version"))


def _has_applicable_interface_contract(
    node_id: str, nodes: Dict[str, Dict[str, Any]],
    edges: List[Dict[str, Any]],
) -> bool:
    """Check a typed, object-local interface declaration, not arbitrary graph edges.

    A declared PORT/INTERFACE may have an explicit owner/parent or be attached
    to the object through a typed link. A conflicting owner/parent makes the
    port inapplicable even if another edge points at this object.
    """
    for port in nodes.values():
        if port.get("kind") not in ("PORT", "INTERFACE"):
            continue
        pid = port.get("id")
        data = port.get("data") or {}
        declared_owners = [data[k] for k in ("parent", "owner") if data.get(k)]
        if declared_owners and any(owner != node_id for owner in declared_owners):
            continue
        explicitly_owned = bool(declared_owners) or (
            isinstance(pid, str) and pid.startswith(f"PORT:{node_id}")
        )
        attached = any(
            e.get("kind") in ("CONNECTS_TO", "IMPLEMENTS", "CONTAINS")
            and ((e.get("src") == node_id and e.get("dst") == pid)
                 or (e.get("dst") == node_id and e.get("src") == pid))
            for e in edges
        )
        if explicitly_owned or attached:
            return True
    return False


def evaluate_implementation_completeness(
    sds: Dict[str, Any], scope_node_ids: List[str]
) -> CompletenessReport:
    scope = set(scope_node_ids)
    by = _nodes_by_id(sds)
    edges = _edges(sds)
    exclusions = _authorized_exclusions(sds, scope)
    eng_nodes = _scope_engineering_nodes(sds, scope_node_ids)
    findings: List[ContractFinding] = []

    # --- hierarchy ---
    if "hierarchy" in exclusions:
        findings.append(ContractFinding(
            "hierarchy", "EXCLUDED",
            f"Hierarchy obligations excluded under authorized exclusion: {exclusions['hierarchy']['justification']}",
            exclusion_id=exclusions["hierarchy"]["id"],
        ))
    else:
        has_struct = any(
            n.get("kind") in ("PRODUCT", "SUBSYSTEM", "DIE", "BLOCK") for n in eng_nodes
        )
        contains = [
            e for e in edges
            if e.get("kind") == "CONTAINS" and (e.get("src") in scope or e.get("dst") in scope)
        ]
        if eng_nodes and not (has_struct or contains):
            findings.append(ContractFinding(
                "hierarchy", "BLOCKER",
                "Scope has engineering nodes but no PRODUCT/SUBSYSTEM/BLOCK hierarchy or CONTAINS edges",
                node_ids=[n["id"] for n in eng_nodes],
            ))
        else:
            findings.append(ContractFinding("hierarchy", "SATISFIED", "Hierarchy structure present"))

    # --- ip_binding (I2.2.1 #1) ---
    if "ip_binding" in exclusions:
        findings.append(ContractFinding(
            "ip_binding", "EXCLUDED",
            f"IP binding excluded under authorized exclusion: {exclusions['ip_binding']['justification']}",
            exclusion_id=exclusions["ip_binding"]["id"],
        ))
    else:
        ips = [n for n in eng_nodes if n.get("kind") == "IP_INSTANCE"]
        unbound = [
            ip["id"] for ip in ips
            if not _ip_qualified(
                ip,
                authorized_ip_waiver=(
                    "ip_binding" in _authorized_exclusions(sds, {ip["id"]})
                ),
            )
        ]
        if unbound:
            findings.append(ContractFinding(
                "ip_binding", "BLOCKER",
                "IP_INSTANCE nodes lack qualified binding (vendor+version or BOUND); "
                "WAIVED requires a validated applicable CONTRACT_EXCLUSION; "
                "customer mandate alone is not sufficient",
                node_ids=unbound,
            ))
        elif not ips:
            findings.append(ContractFinding(
                "ip_binding", "SATISFIED", "No IP_INSTANCE in scope (vacuous completeness)"
            ))
        else:
            findings.append(ContractFinding(
                "ip_binding", "SATISFIED",
                "IP instances carry qualified binding information",
                node_ids=[ip["id"] for ip in ips],
            ))

    # --- ports_interfaces per object (I2.2.1 #3) ---
    if "ports_interfaces" in exclusions:
        findings.append(ContractFinding(
            "ports_interfaces", "EXCLUDED",
            f"Ports/interfaces excluded under authorized exclusion: {exclusions['ports_interfaces']['justification']}",
            exclusion_id=exclusions["ports_interfaces"]["id"],
        ))
    else:
        needs = [n for n in eng_nodes if n.get("kind") in ("BLOCK", "IP_INSTANCE", "SUBSYSTEM")]
        missing = []
        for n in needs:
            nid = n["id"]
            if not _has_applicable_interface_contract(nid, by, edges):
                missing.append(nid)
        if missing:
            findings.append(ContractFinding(
                "ports_interfaces", "BLOCKER",
                "Engineering objects lack applicable typed, object-local PORT/INTERFACE contracts",
                node_ids=missing,
            ))
        else:
            findings.append(ContractFinding(
                "ports_interfaces", "SATISFIED",
                "Ports/interfaces obligations met per object (or no objects requiring them)",
            ))

    # --- clock (I2.2.1 #2) ---
    if "clock" in exclusions:
        findings.append(ContractFinding(
            "clock", "EXCLUDED",
            f"Clock obligations excluded under authorized exclusion: {exclusions['clock']['justification']}",
            exclusion_id=exclusions["clock"]["id"],
        ))
    else:
        needs = [n for n in eng_nodes if n.get("kind") in ("BLOCK", "IP_INSTANCE", "SUBSYSTEM")]
        missing = []
        for n in needs:
            nid = n["id"]
            has_clk = any(
                e.get("kind") == "CLOCKED_BY" and (e.get("src") == nid or e.get("dst") == nid)
                for e in edges
            )
            if not has_clk:
                missing.append(nid)
        if missing:
            findings.append(ContractFinding(
                "clock", "BLOCKER",
                "Objects lack independent CLOCKED_BY relationships",
                node_ids=missing,
            ))
        else:
            findings.append(ContractFinding(
                "clock", "SATISFIED", "Clock relationships present per object (or none required)"
            ))

    # --- reset (I2.2.1 #2) ---
    if "reset" in exclusions:
        findings.append(ContractFinding(
            "reset", "EXCLUDED",
            f"Reset obligations excluded under authorized exclusion: {exclusions['reset']['justification']}",
            exclusion_id=exclusions["reset"]["id"],
        ))
    else:
        needs = [n for n in eng_nodes if n.get("kind") in ("BLOCK", "IP_INSTANCE", "SUBSYSTEM")]
        missing = []
        for n in needs:
            nid = n["id"]
            has_rst = any(
                e.get("kind") == "RESET_BY" and (e.get("src") == nid or e.get("dst") == nid)
                for e in edges
            )
            if not has_rst:
                missing.append(nid)
        if missing:
            findings.append(ContractFinding(
                "reset", "BLOCKER",
                "Objects lack independent RESET_BY relationships",
                node_ids=missing,
            ))
        else:
            findings.append(ContractFinding(
                "reset", "SATISFIED", "Reset relationships present per object (or none required)"
            ))

    # --- csr_address ---
    if "csr_address" in exclusions:
        findings.append(ContractFinding(
            "csr_address", "EXCLUDED",
            f"CSR/address excluded under authorized exclusion: {exclusions['csr_address']['justification']}",
            exclusion_id=exclusions["csr_address"]["id"],
        ))
    else:
        csr = [
            n for n in eng_nodes
            if n.get("kind") in ("CSR_BLOCK", "REGISTER", "ADDRESS_SPACE", "ADDRESS_REGION", "ADDRESS_ANCHOR")
        ]
        controlish = [
            n for n in eng_nodes
            if n.get("kind") in ("IP_INSTANCE", "BLOCK", "SUBSYSTEM")
            and (
                (n.get("data") or {}).get("architectural_role") == "CONTROL"
                or (n.get("data") or {}).get("plane_ref") == "PLANE:CONTROL"
            )
        ]
        if controlish and not csr:
            findings.append(ContractFinding(
                "csr_address", "BLOCKER",
                "Control-plane elements in scope lack CSR_BLOCK/REGISTER/ADDRESS_* nodes",
                node_ids=[n["id"] for n in controlish],
            ))
        else:
            findings.append(ContractFinding(
                "csr_address", "SATISFIED",
                "CSR/address obligations present or not applicable to this scope",
            ))

    # SLC-003.1 post-audit: EU is a canonical engineering unit, not an
    # implicit BLOCK. Keep the six existing physical/IP predicates unchanged.
    # This additional *contract surface* preflight is active only for scopes
    # containing an EU (directly or under a CU/PRODUCT CONTAINS subtree).
    # It is non-waivable via textual CONTRACT_EXCLUSION and grants no authority.
    for issue in check_eu_elaboration_surface(sds, scope_node_ids):
        findings.append(ContractFinding(
            "eu_contract_surface", "BLOCKER",
            f"{issue['code']} ({issue['where']}): {issue['detail']}",
            node_ids=[issue['where']],
        ))

    # I2.5: opt-in contract profiles augment the established bounded checker.
    # SPECIFIED means structurally described, NOT physically qualified.
    from contract_profiles import evaluate_contract_profiles
    for pf in evaluate_contract_profiles(sds, scope_node_ids):
        findings.append(ContractFinding(
            area=f"profile_{pf.area}", severity=pf.severity,
            message=f"{pf.node_id}: {pf.message}", node_ids=[pf.node_id],
        ))

    # I2.6: strict opt-in actual object-local integration checks. Legacy
    # graphs remain compatible but are not thereby fully qualified.
    from exact_integration import evaluate_exact_integration
    for finding in evaluate_exact_integration(sds, scope_node_ids):
        findings.append(ContractFinding(
            area=f"exact_{finding.area}", severity=finding.severity,
            message=f"{finding.node_id}: {finding.message}", node_ids=[finding.node_id],
        ))

    blockers = [f for f in findings if f.severity == "BLOCKER"]
    exclusions_f = [f for f in findings if f.severity == "EXCLUDED"]
    satisfied = [f for f in findings if f.severity == "SATISFIED"]
    return CompletenessReport(
        scope_node_ids=list(scope_node_ids),
        findings=findings,
        blockers=blockers,
        exclusions=exclusions_f,
        satisfied=satisfied,
    )


def require_implementation_completeness(
    sds: Dict[str, Any], scope_node_ids: List[str]
) -> CompletenessReport:
    report = evaluate_implementation_completeness(sds, scope_node_ids)
    if not report.ok_for_implementation():
        msgs = [f"[{b.area}] {b.message}" for b in report.blockers]
        raise ContractCompletenessError(
            "IMPLEMENTATION gate blocked by incomplete contracts: " + "; ".join(msgs),
            report,
        )
    return report

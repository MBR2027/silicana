"""SLC-003.1: canonical SDS Engineering Unit / Composition Unit checks.

Only declarative intent lives on the SDS nodes. CONTAINS is the sole
authoritative membership relation (CU -> EU/CU, optionally PRODUCT -> root
CU); DEPENDS_ON records cross-unit dependency direction (consumer -> supplier).

This validator proves structure and reference integrity only. It does not
approve any decision, authorize execution, qualify microarchitecture, or
interpret runtime/evidence state. Later SLC-003 stages own those controls.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any


UNIT_KINDS = frozenset({'ENGINEERING_UNIT', 'COMPOSITION_UNIT'})
REFERENCE_KINDS = {
    'requirement_refs': frozenset({'REQUIREMENT'}),
    'interface_refs': frozenset({'INTERFACE', 'PORT'}),
    'constraint_refs': frozenset({'CONSTRAINT'}),
    # The old name is a compatibility alias, NOT a declaration of approval.
    'decision_refs': frozenset({'DECISION'}),
    'approved_decision_refs': frozenset({'DECISION'}),
}

# Requirements, decisions and evidence are referenced by a unit, not exclusively
# owned as an engineering implementation object. A CU owns integration policy;
# an EU's owns_refs records exclusive responsibility for concrete objects.
NON_OWNABLE_KINDS = frozenset({
    'PRODUCT', 'ENGINEERING_UNIT', 'COMPOSITION_UNIT', 'REQUIREMENT',
    'CONSTRAINT', 'DECISION', 'OPEN_QUESTION', 'EVIDENCE',
    'CONTRACT_EXCLUSION', 'TECHNOLOGY',
})


def extend_unit_schema(schema: dict[str, Any]) -> None:
    """Add the EU/CU vocabulary to build_schema.py's generated SDS schema.

    This is idempotent and preserves existing, unrelated node-condition rules.
    The generator, not an edited generated JSON file, is authoritative.
    """
    defs = schema['$defs']
    node = defs['node']
    kinds = node['properties']['kind']['enum']
    for kind in ('ENGINEERING_UNIT', 'COMPOSITION_UNIT'):
        if kind not in kinds:
            kinds.append(kind)

    for kind in ('ENGINEERING_UNIT', 'COMPOSITION_UNIT'):
        rule = {
            'if': {'properties': {'kind': {'const': kind}}, 'required': ['kind']},
            'then': {'properties': {'data': {'$ref': '#/$defs/unit_definition_data'}}},
        }
        existing_rules = node.setdefault('allOf', [])
        if rule not in existing_rules:
            existing_rules.append(rule)

    string_ref_array = {
        'type': 'array', 'uniqueItems': True,
        'items': {'type': 'string', 'minLength': 1, 'pattern': r'\S'},
    }
    defs['string_ref_array'] = string_ref_array
    defs['nonempty_string_array'] = {
        'type': 'array', 'minItems': 1, 'uniqueItems': True,
        'items': {'type': 'string', 'minLength': 1, 'pattern': r'\S'},
    }
    defs['unit_definition_data'] = {
        'description': (
            'SLC-003.1: declarative unit intent only. Hierarchy is represented '
            'exclusively by canonical CONTAINS edges, and cross-unit dependencies '
            'by DEPENDS_ON edges. No mutable execution, evidence, deliverable, '
            'or approval state is allowed here.'
        ),
        'type': 'object',
        'additionalProperties': False,
        'required': [
            'scope', 'concerns', 'requirement_refs', 'interface_refs',
            'constraint_refs',
        ],
        # Preserve existing SLC-003.1 documents while encouraging an accurate
        # new name. Neither form conveys authorization or approval.
        'oneOf': [
            {'required': ['decision_refs']},
            {'required': ['approved_decision_refs']},
        ],
        'properties': {
            'scope': {
                'type': 'object', 'additionalProperties': False,
                'required': ['owns', 'excludes'],
                'properties': {
                    'owns': {'$ref': '#/$defs/nonempty_string_array'},
                    'excludes': {'$ref': '#/$defs/string_ref_array'},
                    'owns_refs': {
                        **string_ref_array,
                        'description': 'Canonical IDs of exclusively owned engineering objects; required for EU elaboration, optional in draft SDS.',
                    },
                    'excludes_refs': {
                        **string_ref_array,
                        'description': 'Canonical IDs explicitly outside the unit boundary.',
                    },
                },
            },
            'concerns': {
                'type': 'array', 'minItems': 1, 'uniqueItems': True,
                'items': {'enum': [
                    'control', 'data', 'clock_reset', 'power', 'security',
                    'dft', 'physical', 'analog',
                ]},
            },
            'requirement_refs': {'$ref': '#/$defs/string_ref_array'},
            'interface_refs': {'$ref': '#/$defs/string_ref_array'},
            'constraint_refs': {'$ref': '#/$defs/string_ref_array'},
            'decision_refs': {
                **string_ref_array,
                'description': 'Non-authoritative DECISION references; approval belongs exclusively to the authority plane.',
            },
            'approved_decision_refs': {
                **string_ref_array,
                'deprecated': True,
                'description': 'Legacy non-authoritative alias. This field NEVER grants decision approval; use decision_refs for new SDS records.',
            },
        },
    }


def _scoped_eus(sds: dict[str, Any], scope_node_ids: list[str]) -> list[dict[str, Any]]:
    """Walk CONTAINS downward, so CU/PRODUCT scope cannot hide child EUs.

    An EU-only slice does not expand to peers through its parent; ownership
    conflicts with peers are separately detected by canonical object ID.
    """
    by = {n['id']: n for n in sds.get('nodes', []) if isinstance(n, dict) and 'id' in n}
    children: dict[str, set[str]] = defaultdict(set)
    for edge in sds.get('edges', []):
        if edge.get('kind') == 'CONTAINS':
            children[edge.get('src')].add(edge.get('dst'))
    visited: set[str] = set()
    pending = list(scope_node_ids)
    eus: list[dict[str, Any]] = []
    while pending:
        nid = pending.pop()
        if nid in visited:
            continue
        visited.add(nid)
        node = by.get(nid)
        if node and node.get('kind') == 'ENGINEERING_UNIT':
            eus.append(node)
        pending.extend(children.get(nid, ()))
    return sorted(eus, key=lambda n: n['id'])


def _ownership_conflicts(sds: dict[str, Any]) -> list[tuple[str, list[str]]]:
    """Find incompatible exclusive EU claims, irrespective of CU depth.

    Shared ownership cannot be self-declared by two EUs. Its resolution is an
    explicit future CU integration decision, not an implicit SDS exception.
    """
    claims: dict[str, set[str]] = defaultdict(set)
    for unit in sds.get('nodes', []):
        if unit.get('kind') != 'ENGINEERING_UNIT':
            continue
        for object_id in (unit.get('data') or {}).get('scope', {}).get('owns_refs', []):
            if isinstance(object_id, str):
                claims[object_id].add(unit['id'])
    return [(obj, sorted(owners)) for obj, owners in sorted(claims.items()) if len(owners) > 1]


def _substantive(value: Any) -> bool:
    """Minimal declared contract presence; NOT semantic engineering proof."""
    if isinstance(value, str):
        return bool(value.strip()) and value.strip().upper() not in ('TBD', 'UNKNOWN', 'UNRESOLVED')
    if isinstance(value, (dict, list)):
        return bool(value)
    return value is not None and not isinstance(value, bool)


def check_eu_elaboration_surface(sds: dict[str, Any], scope_node_ids: list[str]) -> list[dict[str, str]]:
    """Fail-closed EU contract *preflight*, not engineering qualification.

    Called by the existing implementation completeness/authority/work-package
    path and by MICROARCHITECTURE stage projection. Draft SDS validity remains
    independent of readiness. Evidence and independent review remain mandatory.
    """
    issues: list[dict[str, str]] = []
    by = {n['id']: n for n in sds.get('nodes', []) if isinstance(n, dict) and 'id' in n}
    eus = _scoped_eus(sds, scope_node_ids)
    scoped_ids = {n['id'] for n in eus}

    def block(code: str, where: str, detail: str) -> None:
        issues.append({'severity': 'BLOCKER', 'code': code, 'where': where, 'detail': detail})

    for eu in eus:
        eid = eu['id']
        data = eu.get('data') or {}
        boundary = data.get('scope') or {}
        owned = boundary.get('owns_refs') or []
        if not owned:
            block('EU_OWNERSHIP_UNTYPED', eid, 'EU requires canonical scope.owns_refs before elaboration; free-text owns is not sufficient')
        for object_id in owned:
            target = by.get(object_id)
            if not target or target.get('kind') in NON_OWNABLE_KINDS or target.get('status') != 'CANDIDATE':
                block('EU_OWNERSHIP_UNRESOLVED', eid, f'Owned object {object_id} lacks a resolved, ownable canonical definition')

        requirements = data.get('requirement_refs') or []
        if not requirements:
            block('EU_REQUIREMENTS_MISSING', eid, 'EU has no canonical functional requirement references')
        for ref in requirements:
            req = by.get(ref)
            if not req or req.get('kind') != 'REQUIREMENT' or req.get('status') != 'CANDIDATE':
                block('EU_REQUIREMENT_UNRESOLVED', eid, f'Requirement {ref} is missing, wrong-kind or unresolved')
                continue
            rd = req.get('data') or {}
            if not (any(_substantive(rd.get(k)) for k in ('statement', 'text', 'description', 'expression'))
                    and any(_substantive(rd.get(k)) for k in ('acceptance_criteria', 'verification', 'qa'))):
                block('EU_REQUIREMENT_UNVERIFIABLE', eid, f'Requirement {ref} needs a substantive statement and declared verification/acceptance obligation')

        concerns = set(data.get('concerns') or [])
        interfaces = data.get('interface_refs') or []
        constraints = data.get('constraint_refs') or []
        if concerns & {'control', 'data'} and not interfaces:
            block('EU_INTERFACES_MISSING', eid, 'Control/data EU needs typed interface references for its elaboration boundary')
        if not interfaces and not constraints:
            block('EU_BOUNDARY_CONTRACT_MISSING', eid, 'EU needs interface references or applicable typed constraints for its boundary')
        for ref in interfaces:
            port = by.get(ref)
            if not port or port.get('kind') not in ('PORT', 'INTERFACE') or port.get('status') != 'CANDIDATE':
                block('EU_INTERFACE_UNRESOLVED', eid, f'Interface {ref} is missing, wrong-kind or unresolved')
                continue
            pd = port.get('data') or {}
            if not any(_substantive(pd.get(k)) for k in ('contract', 'protocol', 'signals', 'behavior', 'interface_type', 'direction')):
                block('EU_INTERFACE_UNSPECIFIED', eid, f'Interface {ref} has no declared boundary behavior/contract')

        if concerns & {'clock_reset', 'power', 'security', 'physical', 'dft', 'analog'} and not constraints:
            block('EU_CONSTRAINTS_MISSING', eid, 'EU concerns require at least one typed constraint reference')
        for ref in constraints:
            constraint = by.get(ref)
            if not constraint or constraint.get('kind') != 'CONSTRAINT' or constraint.get('status') != 'CANDIDATE':
                block('EU_CONSTRAINT_UNRESOLVED', eid, f'Constraint {ref} is missing, wrong-kind or unresolved')
            elif not (constraint.get('data') or {}):
                block('EU_CONSTRAINT_UNSPECIFIED', eid, f'Constraint {ref} has no declared engineering content')

    for object_id, owners in _ownership_conflicts(sds):
        if scoped_ids.intersection(owners):
            block('EU_EXCLUSIVE_OWNERSHIP_CONFLICT', ','.join(owners),
                  f'Canonical object {object_id} has incompatible exclusive EU owners: {owners}')
    return issues


def check_canonical_units(sds: dict[str, Any]) -> list[dict[str, str]]:
    """Return stable fail-closed issue records for EU/CU graph semantics.

    Call only after the top-level JSON schema succeeds; all unit data shapes
    are already checked there. Other SDS node and edge kinds are left intact.
    """
    nodes = sds['nodes']
    edges = sds['edges']
    units = [n for n in nodes if n['kind'] in UNIT_KINDS]
    if not units:
        return []

    issues: list[dict[str, str]] = []

    def flag(severity: str, code: str, where: str, detail: str) -> None:
        issues.append({'severity': severity, 'code': code, 'where': where, 'detail': detail})

    if sds['schema_version'] != 'silicana-sds-v0.5':
        flag('ERROR', 'EU_CU_REQUIRES_V05', 'schema_version',
             'Canonical Engineering/Composition Units require SDS v0.5')

    by = {node['id']: node for node in nodes}
    parents: dict[str, list[str]] = defaultdict(list)
    children: dict[str, list[str]] = defaultdict(list)
    membership_pairs: set[tuple[str, str]] = set()

    for node in units:
        for field, allowed in REFERENCE_KINDS.items():
            for ref in node['data'].get(field, []):
                target = by.get(ref)
                if target is None:
                    flag('ERROR', 'EU_CU_DANGLING_REFERENCE', node['id'],
                         f'{field} references missing node {ref}')
                elif target['kind'] not in allowed:
                    flag('ERROR', 'EU_CU_REFERENCE_KIND', node['id'],
                         f'{field} references {ref} ({target["kind"]}), expected {sorted(allowed)}')

        boundary = node['data']['scope']
        for field in ('owns_refs', 'excludes_refs'):
            for ref in boundary.get(field, []):
                target = by.get(ref)
                if not target:
                    flag('ERROR', 'EU_CU_DANGLING_OWNERSHIP_REF', node['id'],
                         f'{field} references missing canonical object {ref}')
                elif target['kind'] in NON_OWNABLE_KINDS:
                    flag('ERROR', 'EU_CU_INVALID_OWNERSHIP_KIND', node['id'],
                         f'{field} references non-ownable {ref} ({target["kind"]})')
        overlap = set(boundary.get('owns_refs', [])) & set(boundary.get('excludes_refs', []))
        for object_id in sorted(overlap):
            flag('ERROR', 'EU_CU_SCOPE_CONTRADICTION', node['id'],
                 f'{object_id} is simultaneously owned and excluded')

    for edge in edges:
        src = by.get(edge['src'])
        dst = by.get(edge['dst'])
        if not src or not dst:
            continue  # The parent SDS validator reports dangling graph endpoints.
        src_kind, dst_kind = src['kind'], dst['kind']

        if edge['kind'] == 'CONTAINS' and (src_kind in UNIT_KINDS or dst_kind in UNIT_KINDS):
            valid = (src_kind == 'COMPOSITION_UNIT' and dst_kind in UNIT_KINDS or
                     src_kind == 'PRODUCT' and dst_kind == 'COMPOSITION_UNIT')
            if not valid:
                flag('ERROR', 'EU_CU_CONTAINMENT_KIND', edge['id'],
                     f'Illegal unit containment: {src_kind} -> {dst_kind}')
                continue
            pair = (edge['src'], edge['dst'])
            if pair in membership_pairs:
                flag('ERROR', 'EU_CU_DUPLICATE_MEMBERSHIP', edge['id'],
                     f'Already linked {edge["src"]} -> {edge["dst"]}')
            membership_pairs.add(pair)
            parents[edge['dst']].append(edge['src'])
            children[edge['src']].append(edge['dst'])

        if edge['kind'] == 'DEPENDS_ON' and src_kind in UNIT_KINDS and dst_kind in UNIT_KINDS:
            if edge['src'] == edge['dst']:
                flag('ERROR', 'EU_CU_SELF_DEPENDENCY', edge['id'],
                     'A unit cannot depend on itself')

    for node in units:
        nid, kind = node['id'], node['kind']
        direct_parents = parents[nid]
        if kind == 'ENGINEERING_UNIT' and len(direct_parents) != 1:
            flag('ERROR', 'EU_PARENT_CU_REQUIRED', nid,
                 'Each EU must have exactly one CONTAINS parent CU')
        elif kind == 'COMPOSITION_UNIT' and len(direct_parents) > 1:
            flag('ERROR', 'CU_MULTIPLE_PARENTS', nid,
                 'A CU may have at most one parent CU/PRODUCT')
        if kind == 'COMPOSITION_UNIT' and not children[nid]:
            flag('BLOCKER', 'CU_EMPTY', nid,
                 'Composition unit has no member EU or child CU to integrate')

    # Strict type/parent checks above complement the SDS's existing general
    # CONTAINS cycle detector. Dependency cycles are unresolved engineering
    # obligations, not automatic authorization to collapse unit boundaries.
    dependency_children: dict[str, set[str]] = defaultdict(set)
    for edge in edges:
        if edge['kind'] == 'DEPENDS_ON' and edge['src'] in by and edge['dst'] in by:
            if by[edge['src']]['kind'] in UNIT_KINDS and by[edge['dst']]['kind'] in UNIT_KINDS:
                dependency_children[edge['src']].add(edge['dst'])

    visiting: set[str] = set()
    visited: set[str] = set()
    reported: set[str] = set()

    def walk_dependency(node_id: str) -> None:
        if node_id in visited:
            return
        if node_id in visiting:
            if node_id not in reported:
                flag('BLOCKER', 'EU_CU_DEPENDENCY_CYCLE', node_id,
                     'Cross-unit dependency cycle needs explicit CU contract resolution')
                reported.add(node_id)
            return
        visiting.add(node_id)
        for dep in sorted(dependency_children.get(node_id, ())):
            walk_dependency(dep)
        visiting.remove(node_id)
        visited.add(node_id)

    for unit in sorted(units, key=lambda n: n['id']):
        walk_dependency(unit['id'])

    for object_id, owners in _ownership_conflicts(sds):
        flag('BLOCKER', 'EU_EXCLUSIVE_OWNERSHIP_CONFLICT', ','.join(owners),
             f'Canonical object {object_id} has incompatible exclusive EU owners: {owners}')

    return issues

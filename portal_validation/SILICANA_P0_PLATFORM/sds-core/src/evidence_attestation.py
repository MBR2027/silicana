"""G1.3 research verification of signer-controlled tool attestations.

Public keys are injected by the host (outside SDS/reports). This verifies signed
claims, not physical tool qualification, secure execution, timestamps, or custody.
"""
from __future__ import annotations
import base64
import binascii
import json
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature

class AttestationError(ValueError):pass

BINDING_FIELDS=('artifact_digest','evidence_kind','evidence_ref','tool_version',
                'execution_context','sds_revision','sds_engineering_digest',
                'scope_fingerprint','stage_contract_digest')

def verify_report_attestation(record, trust_store):
    att=record.get('tool_attestation')
    if not isinstance(att,dict) or set(att)!={'signer_id','tool_id','run_id','claims','signature'}:
        raise AttestationError('Missing tool attestation')
    signer=att['signer_id']
    if not isinstance(signer,str) or signer not in trust_store:
        raise AttestationError('Untrusted signer')
    anchor=trust_store[signer]
    if not isinstance(anchor,dict) or not {'public_key','allowed_tools'}.issubset(anchor):
        raise AttestationError('Malformed independently configured trust anchor')
    if not isinstance(att['tool_id'],str) or att['tool_id'] not in anchor['allowed_tools']:
        raise AttestationError('Tool not allowed by signer policy')
    if not isinstance(att['run_id'],str) or not att['run_id'].strip():
        raise AttestationError('Missing unique execution ID')
    claims=att['claims']
    if not isinstance(claims,dict) or set(claims)!=set(BINDING_FIELDS) or any(claims[k]!=record.get(k) for k in BINDING_FIELDS):
        raise AttestationError('Signed claims do not bind complete stage evidence')
    payload={k:att[k] for k in ('signer_id','tool_id','run_id','claims')}
    message=json.dumps(payload,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode('utf-8')
    try:
        signature=base64.b64decode(att['signature'],validate=True)
        Ed25519PublicKey.from_public_bytes(anchor['public_key']).verify(signature,message)
    except (ValueError,TypeError,binascii.Error,InvalidSignature) as exc:
        raise AttestationError('Invalid attestation signature') from exc
    return {'signer_id':signer,'tool_id':att['tool_id'],'run_id':att['run_id']}

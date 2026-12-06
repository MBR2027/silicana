"""Opt-in local inference. No external providers, paid calls or silent fallback.

Interface accepts a JSON task packet and returns raw model text for review.
Execution is excluded from normal unit tests and disabled unless explicitly
configured by a local operator. This is NOT a qualified engineering agent.
"""
from __future__ import annotations
import json
import os
from urllib.parse import urlparse
from urllib.request import Request, urlopen


def local_generate(packet: dict) -> dict:
    if os.environ.get('SILICANA_LOCAL_AI_ENABLED') != '1':
        raise RuntimeError('LOCAL_AI_DISABLED')
    url = os.environ.get('SILICANA_OLLAMA_URL', 'http://127.0.0.1:11434/api/generate')
    parsed = urlparse(url)
    if parsed.scheme != 'http' or parsed.hostname not in ('127.0.0.1', 'localhost') or parsed.port != 11434 or parsed.path != '/api/generate':
        raise RuntimeError('NON_LOCAL_AI_ENDPOINT_FORBIDDEN')
    model = os.environ.get('SILICANA_OLLAMA_MODEL', '').strip()
    if not model: raise RuntimeError('LOCAL_MODEL_NOT_CONFIGURED')
    prompt = ('You are a semiconductor research engineer. Do not invent product requirements. '
              'Return only a JSON object matching json_fields. No approvals.\n'
              + json.dumps(packet, sort_keys=True))
    body = json.dumps({'model': model, 'prompt': prompt, 'stream': False, 'format': 'json',
                       'options': {'num_predict': 2048}}).encode()
    request = Request(url, data=body, headers={'Content-Type': 'application/json'}, method='POST')
    with urlopen(request, timeout=90) as resp:
        response = json.load(resp)
    raw = response.get('response')
    if not isinstance(raw, str) or len(raw) > 30000:raise RuntimeError('INVALID_MODEL_RESPONSE')
    return {'provider': 'ollama_local', 'model': model, 'generated_text': raw,
            'provenance': 'ACTUAL_LOCAL_MODEL_OUTPUT_UNREVIEWED',
            'qualified': False, 'no_authority_granted': True}

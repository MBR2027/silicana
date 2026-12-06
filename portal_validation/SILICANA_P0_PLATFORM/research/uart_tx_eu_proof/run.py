"""One-attempt UART TX EU elaboration experiment using SDS rev0 only.

Research-only. Does not modify an SDS, invoke RTL tools, qualify engineering,
grant authority, retry API calls, or parse model prose as an accepted decision.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


HERE = Path(__file__).resolve().parent
SDS = HERE / 'uart_tx_sds_rev0.json'
RUBRIC = HERE / 'SCORING_RUBRIC_FROZEN.md'
DEST = HERE / 'evidence' / 'attempt_001'
SOURCE_SHA256 = 'b4ad3e2deeaaf8f2fb303372323f896c75fb3a7c0be3ba7d638c5e6b8f9d7d33'
MODEL = 'nvidia/nemotron-3.5-lightning-30b-a3b'
ENDPOINT = 'https://integrate.api.nvidia.com/v1/chat/completions'
EXPECTED_REQUIREMENTS = (
    'REQ:TX_FRAME', 'REQ:TX_PARITY', 'REQ:TX_FIFO',
    'REQ:TX_DISABLE', 'REQ:TX_DONE', 'REQ:TX_STATUS',
)


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def fixed_prompt(sds: dict) -> str:
    return (
        'SILICANA RESEARCH EU ELABORATION — PROPOSAL ONLY.\n'
        'Elaborate the engineering responsibility EU:UART_TX from this exact '
        'product-level SDS revision 0. Do not edit, complete, or improve the SDS.\n'
        'Act as an engineering architect: propose an independently implementable '
        'bounded microarchitecture, not just rewrite the requirements.\n'
        'Respond in concise Markdown (at most 2,000 words; no JSON, no RTL). '
        'Include these six named sections:\n'
        '1. EU scope and SDS requirement-to-design allocation (name every REQ ID).\n'
        '2. Proposed architecture: block responsibilities, datapaths, controls, '
        'and concrete behavior needed to satisfy the stated requirements.\n'
        '3. Proposed internal interfaces: direction, semantics, transfer timing, '
        'reset/enable behavior; distinguish mandated external contracts from '
        'your own internal choices.\n'
        '4. Architectural decision register: each choice, justification, '
        'alternative and source constraint; label ENGINEERING_PROPOSAL.\n'
        '5. Open questions and assumptions: label UNRESOLVED, list consequences '
        'for dependent behavior. Do not invent policies for excluded cases.\n'
        '6. Verification obligations: each requirement should have stimuli, '
        'expected observations, and negative tests, including FIFO ordering and '
        '32-byte capacity, parity disabled/odd/even, TX disabled/re-enabled, '
        'tx_done versus tx_empty and final stop-bit, and baud pacing.\n'
        'Do not claim qualification, authority, or OpenTitan RTL equivalence. '
        'Never present an internal handshake, reset polarity, or same-cycle '
        'enqueue/dequeue choice as a customer fact unless the input SDS actually '
        'requires it. If a design choice is needed, propose it explicitly. '
        'Do not use or assume reference RTL. Be concise enough to finish.\n'
        'Canonical input SDS revision 0 follows, unchanged:\n'
        + json.dumps(sds, sort_keys=True, separators=(',', ':'))
    )


def preflight() -> tuple[dict, bytes]:
    raw = SDS.read_bytes()
    if sha256(raw) != SOURCE_SHA256:
        raise ValueError('SDS_REV0_HASH_MISMATCH — refusing alternate or modified input')
    sds = json.loads(raw)
    if sds.get('revision') != 0 or sds.get('project_id') != 'PUBLIC-OPENTITAN-UART-TX-RESEARCH':
        raise ValueError('WRONG_SDS_SOURCE')
    if any(sds.get('authorizations', {}).values()):
        raise ValueError('UNEXPECTED_SDS_AUTHORITY')
    by = {n['id']: n for n in sds['nodes']}
    if by.get('EU:UART_TX', {}).get('kind') != 'ENGINEERING_UNIT':
        raise ValueError('EU_NOT_FOUND')
    if any(by.get(k, {}).get('kind') != 'REQUIREMENT' for k in EXPECTED_REQUIREMENTS):
        raise ValueError('REQUIRED_SDS_REQUIREMENTS_MISSING')
    rubric = RUBRIC.read_bytes()
    if b'FIFO ordering and depth' not in rubric or b'Economics:' not in rubric:
        raise ValueError('FROZEN_RUBRIC_MISSING')
    return sds, rubric


def write_json(path: Path, obj: object) -> None:
    path.write_text(json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + '\n')


def run() -> int:
    sds, rubric = preflight()
    if os.environ.get('SILICANA_NVIDIA_RESEARCH_ENABLED') != '1':
        print('BLOCKED: research mode must be explicitly enabled')
        return 2
    key = os.environ.get('NVIDIA_API_KEY', '')
    if not key.startswith('nvapi-') or any(ch.isspace() for ch in key):
        print('BLOCKED: NVIDIA_API_KEY unavailable or malformed (never printed)')
        return 2
    if DEST.exists():
        print('BLOCKED: first-attempt evidence exists; no overwrite or silent retry')
        return 2

    # Freeze the rubric, input, and request before making exactly one API call.
    DEST.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(SDS, DEST / 'sds_rev0_input.json')
    (DEST / 'scoring_rubric_frozen.md').write_bytes(rubric)
    payload = {
        'model': MODEL,
        'messages': [
            {'role': 'system', 'content': 'You are a semiconductor microarchitecture engineer. Respond only with a research proposal, not approval. No RTL.'},
            {'role': 'user', 'content': fixed_prompt(sds)},
        ],
        'temperature': 0.2,
        'stream': False,
        'max_tokens': 6000,
        'chat_template_kwargs': {'enable_thinking': False},
    }
    write_json(DEST / 'request_without_secrets.json', payload)
    started = time.monotonic()
    status: int | None = None
    body = b''
    error: str | None = None
    try:
        request = Request(
            ENDPOINT,
            data=json.dumps(payload).encode('utf-8'),
            headers={
                'Authorization': 'Bearer ' + key,
                'Content-Type': 'application/json',
                'Accept': 'application/json',
            },
            method='POST',
        )
        with urlopen(request, timeout=180) as response:
            status = response.status
            body = response.read()
    except HTTPError as exc:
        status = exc.code
        body = exc.read()
        error = 'HTTP_ERROR'
    except (URLError, TimeoutError, OSError) as exc:
        # Do not persist exception content: transport errors sometimes contain sensitive URLs.
        error = type(exc).__name__

    elapsed_s = round(time.monotonic() - started, 3)
    (DEST / 'raw_http_body.txt').write_bytes(body)
    model_text: str | None = None
    finish_reason = None
    if status == 200:
        try:
            response_json = json.loads(body)
            msg = response_json['choices'][0]['message']
            model_text = msg.get('content')
            finish_reason = response_json['choices'][0].get('finish_reason')
            if not isinstance(model_text, str) or not model_text.strip():
                error = 'EMPTY_OR_NON_TEXT_OUTPUT'
                model_text = None
        except (ValueError, KeyError, IndexError, TypeError):
            error = 'INVALID_HTTP_JSON_OR_RESPONSE_SHAPE'
    if model_text is not None:
        (DEST / 'proposal_unreviewed.md').write_text(model_text)

    coverage_mentions = {
        rid: bool(model_text and rid in model_text)
        for rid in EXPECTED_REQUIREMENTS
    }
    summary = {
        'research_only': True,
        'sds_revision': 0,
        'sds_sha256': SOURCE_SHA256,
        'rubric_sha256': sha256(rubric),
        'provider': 'nvidia',
        'model': MODEL,
        'api_attempt_count': 1,
        'http_status': status,
        'request_elapsed_seconds': elapsed_s,
        'api_error_type': error,
        'finish_reason': finish_reason,
        'truncated_by_model_token_limit': finish_reason == 'length',
        'raw_model_text_present': model_text is not None,
        'requirement_id_mentions_only_not_quality': coverage_mentions,
        'semantic_engineering_review': 'NOT_PERFORMED',
        'rtl_or_behavioral_verification': 'NOT_PERFORMED',
        'economic_go_no_go': 'NOT_ASSESSED',
        'human_preparation_minutes': None,
        'human_review_minutes': None,
        'human_rework_minutes': None,
        'conventional_baseline_minutes': None,
        'canonical_sds_changed': False,
        'implementation_authorized': False,
    }
    write_json(DEST / 'attempt_summary.json', summary)
    print('NVIDIA HTTP:', status if status is not None else 'TRANSPORT_ERROR')
    print('Proposal saved:', bool(model_text))
    print('Finish reason:', finish_reason)
    print('SDS changed: NO; retry: NONE; engineering signoff: NOT PERFORMED')
    print('Evidence:', DEST)
    return 0 if model_text is not None else 2


def main() -> int:
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--self-test', action='store_true')
    group.add_argument('--run', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        sds, rubric = preflight()
        prompt = fixed_prompt(sds)
        assert 'REQ:TX_FIFO' in prompt and '6. Verification obligations:' in prompt
        assert 'ADR:UART_TX_HANDOFF_001' not in prompt
        assert b'Score only' in rubric
        print('OFFLINE PRECHECK PASS — no API call')
        return 0
    return run()


if __name__ == '__main__':
    sys.exit(main())

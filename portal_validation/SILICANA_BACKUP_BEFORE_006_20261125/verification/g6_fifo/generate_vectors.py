"""Create deterministic, pre-edge truth vectors for later RTL comparison.

Only record expected outputs; these vectors are reference-model evidence,
NOT a DUT execution result.
"""
import hashlib
import json
import random
from pathlib import Path
from fifo_oracle import FIFOOracle

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = ROOT / 'research/e1_ab/contract/slice_contract.json'
OUT = ROOT / 'evidence/g6_fifo'

def generate():
    source = CONTRACT.read_bytes()
    c = json.loads(source)
    assert c['authority'] == 'CANDIDATE_RESEARCH'
    assert c['NO_AUTHORITY_GRANTED'] is True
    assert c['fifo']['depth_beats'] == 32
    assert c['fifo']['bypass'] is False
    rng = random.Random(6122026)
    f = FIFOOracle()
    rows = []
    # Directed fullness, simultaneous drain, plus reproducible mixed traffic.
    for i in range(1400):
        if i < 34:
            inputs = dict(rst_n=True, enable=True, s_valid=True,
                          s_data=i, s_keep=255, s_last=True, m_ready=False)
        elif i < 100:
            inputs = dict(rst_n=True, enable=True, s_valid=True,
                          s_data=i, s_keep=255, s_last=True, m_ready=True)
        else:
            inputs = dict(rst_n=(i % 337 != 0), enable=(rng.random()<0.8),
                          s_valid=(rng.random()<0.84), s_data=i+1000,
                          s_keep=255, s_last=True, m_ready=(rng.random()<0.61))
        outputs = f.step(**inputs)
        rows.append({'input': inputs, 'expected_preedge': outputs})
    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / 'fifo_vectors.jsonl'
    dest.write_text(''.join(json.dumps(x, sort_keys=True)+'\n' for x in rows))
    manifest = {
        'kind': 'REFERENCE_VECTORS_NOT_DUT_EVIDENCE', 'rows': len(rows),
        'contract_relpath': str(CONTRACT.relative_to(ROOT)),
        'contract_sha256': hashlib.sha256(source).hexdigest(),
        'vectors_sha256': hashlib.sha256(dest.read_bytes()).hexdigest(),
        'authority': 'NO_AUTHORITY_GRANTED',
        'qualifier': 'research candidate only; full slice includes CSR and packet semantics not covered here',
    }
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print(json.dumps(manifest, indent=2))

if __name__ == '__main__':
    generate()

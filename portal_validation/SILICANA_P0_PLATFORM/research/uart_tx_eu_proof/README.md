# One-shot UART TX EU elaboration proof

This package contains the **unchanged UART TX SDS revision 0**, a **frozen scoring rubric**, and a Python standard-library runner. No external Python packages are required. The runner never modifies SDS or production state.

The local work environment preparing this package did not have your NVIDIA key, so **no NVIDIA request was made here**.

In your existing SILICANA project root, put the ZIP there and extract once:

```bash
python -m zipfile -e UART_TX_EU_REV0_ONE_SHOT.zip .
```

Then, with your existing `NVIDIA_API_KEY` environment variable set in WSL:

```bash
SILICANA_NVIDIA_RESEARCH_ENABLED=1 python research/uart_tx_eu_proof/run.py --run
```

This runs **at most one NVIDIA API call**. It saves the raw HTTP response, full unedited proposal if present, precise source/rubric pins, and an explicitly *unreviewed* summary to `research/uart_tx_eu_proof/evidence/attempt_001/`. Rerunning refuses to overwrite evidence and never retries automatically. If HTTP succeeds but output is poor, the poor output is still evidence.

The caller's API key is used only as an HTTP Authorization header; it is never written to evidence. There is no reference RTL, SLC-004, revision-1 decisions, or production dispatch.

The runner **does not pretend to grade semantics**. Its requirement-ID mention map is informational only. The frozen rubric requires human/independent technical assessment and a measured conventional-engineer effort comparison before any economic or qualification verdict.

To verify offline before a call (optional):

```bash
python research/uart_tx_eu_proof/run.py --self-test
```

No Git, patching, or installations are required.

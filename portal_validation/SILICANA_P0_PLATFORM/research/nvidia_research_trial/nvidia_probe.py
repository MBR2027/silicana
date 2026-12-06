"""
SILICANA NVIDIA Research Probe v0.1

Research-only, opt-in external AI experiment.
Uses a fixed synthetic engineering example.

No SDS access.
No engineering writeback.
No approval authority.
No automatic retries.
"""

import json
import os
from urllib.request import Request, urlopen


MODEL = "nvidia/nemotron-3.5-lightning-30b-a3b"
ENDPOINT = "https://integrate.api.nvidia.com/v1/chat/completions"


def main():

    if os.environ.get("SILICANA_NVIDIA_RESEARCH_ENABLED") != "1":
        raise SystemExit("BLOCKED: NVIDIA research mode is disabled")

    key = os.environ.get("NVIDIA_API_KEY", "")

    if not key.startswith("nvapi-") or any(c.isspace() for c in key):
        raise SystemExit("BLOCKED: NVIDIA API key missing or malformed")

    # Fixed synthetic example: no SILICANA design data.
    prompt = (
        "RESEARCH TEST ONLY. "
        "Consider a fictional 8-bit LED controller. "
        "Suggest two example control registers, their offsets, "
        "and one verification question. "
        "This is not a real product specification. "
        "Do not claim design validation or approval."
    )

    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 512,
        "chat_template_kwargs": {"enable_thinking": False},
    }

    request = Request(
        ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + key,
            "Content-Type": "application/json",
        },
        method="POST",
    )

    with urlopen(request, timeout=90) as response:
        result = json.load(response)
        status = response.status

    choices = result.get("choices", [])
    content = choices[0]["message"].get("content") if choices else None

    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("INVALID_OR_EMPTY_MODEL_RESPONSE")

    print("HTTP STATUS:", status)
    print("PROVIDER: NVIDIA_HOSTED_RESEARCH")
    print("PROVENANCE: EXTERNAL_AI_UNREVIEWED")
    print("QUALIFIED: False")
    print("AUTHORITY: NONE")
    print("WRITEBACK: FORBIDDEN")
    print("SYNTHETIC MODEL OUTPUT:")
    print(content)


if __name__ == "__main__":
    main()

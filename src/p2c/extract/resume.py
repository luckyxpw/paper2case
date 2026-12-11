"""Logical extraction checkpoints survive an explicitly requested CLI switch.

Provider-specific gateway cache keys are unchanged. Only completed validated
extraction checkpoints can be reused; all other prompt/config inputs must match.
"""

import hashlib
import json


def fingerprints(payload: dict) -> tuple[str, set[str]]:
    def digest(value):
        return hashlib.sha256(json.dumps(value, sort_keys=True).encode("utf-8")).hexdigest()
    current = digest(payload)
    compatible = {current}
    if payload.get("llm", {}).get("provider") in {"auto", "codex_cli", "claude_cli"}:
        for provider in ("auto", "codex_cli", "claude_cli"):
            compatible.add(digest(payload | {"llm": payload["llm"] | {"provider": provider}}))
    return current, compatible


def request_error(config, request_hash):
    path = config.paths.llm_cache / "usage.jsonl"
    if path.exists():
        for line in reversed(path.read_text(encoding="utf-8").splitlines()):
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("request_hash") == request_hash:
                return event.get("error_type")
    return None


class BatchDeferred(RuntimeError):
    """The batch stopped scheduling requests after bounded quota retries."""

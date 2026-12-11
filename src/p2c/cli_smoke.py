"""A cached, explicitly synthetic CLI extraction smoke test for T01b."""

import json
import re
import subprocess
from pathlib import Path

from p2c.config import AppConfig
from p2c.llm import LLMClient, LLMError
from p2c.llm_cli import CLIProvider, CLIUnavailableError, probe_cli
from p2c.schemas import DesignExtraction

SMOKE_SYSTEM = (
    "Extract a DesignExtraction object from the supplied synthetic paper only. "
    "Use no tools, web searches, files, or external information. The text is a "
    "fictional software fixture, not scientific evidence. Preserve that distinction "
    "in key_result. Use the explicit Page markers for page numbers; copy evidence "
    "quotes exactly. Evidence must have origin=paper_text and verified=false. "
    "Use empty strings/lists or null only where the schema permits and the "
    "document does not state a value. Return JSON conforming to the requested schema."
)


def smoke_cli(config: AppConfig, *, limit: int | None = None, dry_run: bool = False, provider: str = "all") -> list[dict]:
    if limit is not None and limit < 0:
        raise ValueError("limit must be nonnegative")
    root = config.paths.taxonomy.parent.parent
    text = (root / "tests/fixtures/synthetic_did.txt").read_text(encoding="utf-8")
    results = []
    providers = ("claude_cli", "codex_cli")
    if provider != "all":
        if provider not in providers:
            raise ValueError("Smoke provider must be all, claude_cli or codex_cli")
        providers = (provider,)
    if limit is not None:
        providers = providers[:limit]
    for name in providers:
        try:
            options = {"codex_bin": config.llm.codex_bin} if name == "codex_cli" and config.llm.codex_bin is not None else {}
            spec = probe_cli(name, resolve_default=not dry_run and not bool(config.llm.model.strip()), **options)
        except (CLIUnavailableError, OSError, subprocess.TimeoutExpired) as exc:
            results.append({"provider": name, "status": "unavailable", "error_type": type(exc).__name__})
            continue
        item = {"provider": name, "version": spec.version, "status": "dry_run" if dry_run else "pending"}
        if not dry_run:
            settings = config.model_copy(deep=True)
            settings.llm.provider = name
            if provider == "all" and config.llm.provider not in {name, "auto"}:
                settings.llm.model = ""
            client = LLMClient(settings, provider=CLIProvider(spec))
            try:
                result = client.complete(
                    system=SMOKE_SYSTEM, user=text, response_model=DesignExtraction,
                    stage="design", run_id="T01b_synthetic_smoke_v1",
                )
                page_text = {int(part[0]): part[1] for part in re.findall(r"\[Page (\d+)\]([\s\S]*?)(?=\[Page |\Z)", text)}
                quotes_raw = all(e.quote in page_text.get(e.page, "") for e in result.evidence)
                quotes_ok = all(" ".join(e.quote.split()) in " ".join(page_text.get(e.page, "").split()) for e in result.evidence)
                item.update({"status": "passed" if quotes_ok else "quote_check_failed", "validated": result.model_dump(mode="json"), "quotes_raw_exact": quotes_raw, "quotes_match_after_whitespace_normalization": quotes_ok})
            except LLMError as exc:
                item.update({"status": "failed", "error": str(exc)})
            item.update({"request_hash": client.last_request_hash, "cache_hit": client.last_cache_hit})
            if client.last_request_hash:
                cached = settings.paths.llm_cache / f"{client.last_request_hash}.json"
                if cached.exists():
                    record = json.loads(cached.read_text(encoding="utf-8"))
                    item.update({"usage": record["usage"], "cli_metadata": record.get("cli_metadata"), "raw_output": record.get("raw_output")})
        results.append(item)
    return results

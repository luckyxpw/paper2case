"""Resumable design extraction; self cards take precedence over CCIE matches."""

import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from threading import Event

import pyarrow as pa
import pyarrow.parquet as pq
from rapidfuzz.fuzz import token_set_ratio

from p2c.config import AppConfig
from p2c.extract.evidence import EVIDENCE_VERIFIER_VERSION, verify_with_relocation, visible_pages
from p2c.ingest.candidates import backup_file, normalize_match_title, read_csv, replace_csv_if_changed
from p2c.ingest.ccie import card_arrow_schema
from p2c.ingest.pdf2text import manifest_rows, prompt_page_text, read_pages
from p2c.jel import valid_jel_codes
from p2c.llm import LLMClient
from p2c.llm import LLMError
from p2c.extract.resume import fingerprints, request_error, BatchDeferred
from p2c.schemas import DesignCard, DesignExtraction, ExtractionMeta

RUN_ID = "T02_design_v2"


def build_user_text(row: dict, pages: list[dict], max_chars: int) -> tuple[str, dict]:
    remaining, sections = max_chars, []
    available = sum(len(prompt_page_text(page)) for page in pages)
    included, truncated_pages = [], []
    for page in pages:
        text = prompt_page_text(page)
        if not text.strip():
            continue
        if len(text) > remaining:
            truncated_pages.append(page["page"])
        if remaining <= 0:
            continue
        text = text[:remaining]
        sections.append(f"[Page {page['page']}]\n{text}")
        remaining -= len(text)
        included.append(page["page"])
    if not sections:
        raise ValueError(f"No non-reference text for {row['paper_id']}; OCR may be needed")
    metadata = {"paper_id": row["paper_id"], "manifest_title": row["title"], "manifest_design": row["design"]}
    marker = row.get("notes", "").find("s2_metadata=")
    if marker >= 0:
        provenance, _ = json.JSONDecoder().raw_decode(row["notes"][marker + len("s2_metadata="):])
        metadata["verified_pdf_cover_metadata"] = provenance.get("pdf_metadata", {})
    header = "Human manifest hints (verify against the PDF):\n"+json.dumps(metadata, ensure_ascii=False)
    truncated = available > max_chars
    if truncated:
        header += "\nINPUT TRUNCATED at the configured character cap."
    return header+"\n\n"+"\n\n".join(sections), {
        "input_characters": max_chars-remaining, "available_characters": available,
        "included_pages": included, "truncated": truncated,
        "truncated_pages": truncated_pages,
        "excluded_pages": [p["page"] for p in pages if p.get("excluded_from_model", False)],
    }


def match_ccie(title: str, year: int, ccie_cards: list[DesignCard]) -> tuple[str | None, dict]:
    matches = []
    for card in ccie_cards:
        difference = abs(year-card.year)
        if difference > 3:
            continue
        score = token_set_ratio(normalize_match_title(title), normalize_match_title(card.title))
        if score >= 92:
            matches.append({"ccie_paper_id": card.ccie_paper_id, "score": round(score, 3), "year_difference": difference})
    matches.sort(key=lambda item: (-item["score"], item["year_difference"], item["ccie_paper_id"] or ""))
    ambiguous = len(matches) > 1 and (matches[0]["score"], matches[0]["year_difference"]) == (matches[1]["score"], matches[1]["year_difference"])
    selected = matches[0]["ccie_paper_id"] if matches and not ambiguous else None
    return selected, {"matches": matches, "ambiguous": ambiguous, "selected": selected}


def merge_design_cards(self_cards: list[DesignCard], ccie_cards: list[DesignCard]) -> list[DesignCard]:
    """A query/build can consume this view without redistributing CCIE data."""
    matched = {card.ccie_paper_id for card in self_cards if card.ccie_paper_id}
    ids = {card.card_id for card in self_cards}
    return [*self_cards, *(card for card in ccie_cards if card.ccie_paper_id not in matched and card.card_id not in ids)]


def save_self_cards(path: Path, cards: list[DesignCard]) -> None:
    table = pa.Table.from_pylist([card.model_dump(mode="json") for card in sorted(cards, key=lambda c: c.paper_id)], schema=card_arrow_schema())
    if path.exists() and pq.read_table(path).equals(table):
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_suffix(".parquet.part")
    try:
        pq.write_table(table, pending)
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


def extract_one(row: dict, config: AppConfig, ccie_cards: list[DesignCard], stop: Event | None = None) -> tuple[DesignCard, dict]:
    started = time.perf_counter()
    text_path = config.paths.text / f"{row['paper_id']}.jsonl"
    system = (config.paths.prompts / "design_system.md").read_text(encoding="utf-8")
    system += "\nOfficial valid three-character AEA JEL codes:\n" + " ".join(sorted(valid_jel_codes()))
    max_chars = config.llm.stages.design.max_chars
    pages = read_pages(text_path)
    meta_path = config.paths.text / f"{row['paper_id']}.meta.json"
    pdf_sha256 = json.loads(meta_path.read_text(encoding="utf-8")).get("pdf_sha256") if meta_path.exists() else None
    user, input_stats = build_user_text(row, pages, max_chars)
    fingerprint, compatible = fingerprints({
        "user": user, "system": system,
        "schema": DesignExtraction.model_json_schema(), "manifest": {k: row.get(k) for k in ("paper_id", "title", "design", "year")},
        "llm": config.llm.model_dump(mode="json"), "max_chars": max_chars,
    })
    state_path = config.paths.llm_cache.parent / "design" / f"{row['paper_id']}.json"
    if state_path.exists():
        state = json.loads(state_path.read_text(encoding="utf-8"))
        if state["fingerprint"] in compatible:
            policy = {"version": EVIDENCE_VERIFIER_VERSION, "min_ratio": config.evidence.min_ratio}
            if state.get("evidence_policy") != policy:
                backup_file(state_path, config.paths.llm_cache.parent / "design_backups")
                record = json.loads((config.paths.llm_cache / (state["audit"]["request_hash"] + ".json")).read_text(encoding="utf-8"))
                raw = DesignExtraction.model_validate(record["response"])
                verified = [verify_with_relocation(e, visible_pages(pages, max_chars), min_ratio=config.evidence.min_ratio) for e in raw.evidence]
                card = DesignCard.model_validate(state["card"]).model_copy(update={"evidence": [item[0] for item in verified]})
                state["card"] = card.model_dump(mode="json")
                state["audit"].update(evidence_checks=[item[1] for item in verified],
                    evidence_passed=sum(item[0].verified for item in verified), evidence_total=len(verified),
                    evidence_reverified=True)
                state["evidence_policy"] = policy
                state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
            return DesignCard.model_validate(state["card"]), state["audit"] | {"status": "skipped", "resume_seconds": round(time.perf_counter()-started, 3)}
        backup_file(state_path, config.paths.llm_cache.parent / "design_backups")
    if stop is not None and stop.is_set():
        raise BatchDeferred("Provider quota exhausted")
    client = LLMClient(config)
    llm_started = time.perf_counter()
    try:
        extracted = client.complete(system=system, user=user, response_model=DesignExtraction, stage="design", run_id=RUN_ID)
    except LLMError:
        if stop is not None and request_error(config, client.last_request_hash) == "CLIRateLimit":
            stop.set()
        raise
    llm_seconds = time.perf_counter()-llm_started
    record = json.loads((config.paths.llm_cache / f"{client.last_request_hash}.json").read_text(encoding="utf-8"))
    evidence, checks = [], []
    # Verify only text actually sent to the model, after bibliography removal.
    visible = visible_pages(pages, max_chars)
    for quote in extracted.evidence:
        verified, check = verify_with_relocation(quote, visible, min_ratio=config.evidence.min_ratio)
        evidence.append(verified)
        checks.append(check)
    ccie_id, match = match_ccie(extracted.title, extracted.year, ccie_cards)
    warnings = []
    if row.get("ccie_paper_id"):
        if ccie_id and row["ccie_paper_id"] != ccie_id:
            warnings.append("manifest_ccie_id_conflict_preserved")
        ccie_id = row["ccie_paper_id"]
    title_score = token_set_ratio(normalize_match_title(extracted.title), normalize_match_title(row["title"]))
    if title_score < 85:
        warnings.append("pdf_title_differs_from_manifest")
    if extracted.design != row["design"]:
        warnings.append("pdf_design_differs_from_manifest")
    card = DesignCard(
        **(extracted.model_dump(exclude={"evidence"})), evidence=evidence,
        card_id=f"D:{row['paper_id']}", paper_id=row["paper_id"], source="self", ccie_paper_id=ccie_id,
        extraction_meta=ExtractionMeta(model=record["model"] or "cli:unreported", run_id=RUN_ID, created_at=record["created_at"], manifest_year=int(row["year"]) if row.get("year") else None),
    )
    audit = {
        "paper_id": row["paper_id"], "status": "extracted", "design": card.design,
        **input_stats, "pdf_sha256": pdf_sha256, "request_hash": client.last_request_hash, "cache_hit": client.last_cache_hit,
        "llm_seconds": round(llm_seconds, 3), "elapsed_seconds": round(time.perf_counter()-started, 3),
        "usage": record["usage"], "provider": record["provider"], "model": record["model"],
        "cli_metadata": record.get("cli_metadata"), "evidence_checks": checks,
        "evidence_passed": sum(check.get("verified", False) for check in checks),
        "evidence_total": sum(check["included"] for check in checks),
        "ccie_match": match, "manifest_title_score": round(title_score, 3), "warnings": warnings,
    }
    state_path.parent.mkdir(parents=True, exist_ok=True)
    pending = state_path.with_suffix(".json.part")
    try:
        pending.write_text(json.dumps({"fingerprint": fingerprint, "evidence_policy": {"version": EVIDENCE_VERIFIER_VERSION, "min_ratio": config.evidence.min_ratio}, "card": card.model_dump(mode="json"), "audit": audit}, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        pending.replace(state_path)
    finally:
        pending.unlink(missing_ok=True)
    return card, audit


def run_design(config: AppConfig, *, limit: int | None = None, dry_run: bool = False,
               paper_ids: list[str] | None = None, full_corpus: bool = False) -> dict:
    if limit is not None and limit < 0:
        raise ValueError("limit must be nonnegative")
    all_rows = manifest_rows(config)
    rows = [row for row in all_rows if row["role"] in {"original", "applied"}]
    if paper_ids:
        requested = set(paper_ids)
        if requested - {row["paper_id"] for row in rows}:
            raise ValueError("Requested paper is absent or is not original/applied")
        rows = [row for row in rows if row["paper_id"] in requested]
    if limit is not None:
        rows = rows[:limit]
    if dry_run:
        return {"dry_run": True, "provider": config.llm.provider, "paper_ids": [row["paper_id"] for row in rows]}
    started = time.perf_counter()
    ccie_path = config.paths.kb / "cards_design_ccie.parquet"
    ccie_cards = [DesignCard.model_validate(row | {"jel_source": "ccie"}) for row in pq.read_table(ccie_path).to_pylist()] if ccie_path.exists() else []
    output = config.paths.kb / "cards_design_self.parquet"
    cards = {}
    if output.exists():
        backup_file(output, config.paths.llm_cache.parent / "design_backups")
        selected = {row["paper_id"] for row in rows}
        for stored in pq.read_table(output).to_pylist():
            try:
                card = DesignCard.model_validate(stored)
            except ValueError:
                if stored["paper_id"] not in selected:
                    raise ValueError("Legacy self card needs explicit re-extraction: " + stored["paper_id"])
            else:
                cards[card.paper_id] = card
    audit_path = config.paths.reports / "T02_design_audit.json"
    previous = json.loads(audit_path.read_text(encoding="utf-8")) if audit_path.exists() else {}
    audits = {item["paper_id"]: item for item in previous.get("papers", [])}
    current = []
    stop = Event()
    with ThreadPoolExecutor(max_workers=config.llm.max_concurrency) as executor:
        futures = {executor.submit(extract_one, row, config, ccie_cards, stop): row for row in rows}
        for future in as_completed(futures):
            row = futures[future]
            try:
                card, audit = future.result()
                cards[card.paper_id] = card
                save_self_cards(output, list(cards.values()))
            except Exception as exc:
                # Provider errors are sanitized by llm.py; do not record arbitrary SDK messages.
                audit = {"paper_id": row["paper_id"], "status": "deferred" if isinstance(exc, BatchDeferred) else "failed", "error_type": type(exc).__name__}
            current.append(audit)
            audits[row["paper_id"]] = audit
            config.paths.reports.mkdir(parents=True, exist_ok=True)
            audit_path.write_text(json.dumps({"papers": sorted(audits.values(), key=lambda a: a["paper_id"])}, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
            print(f"Design {row['paper_id']}: {audit['status']}", flush=True)
    manifest = config.paths.manifest / "papers_v1.csv"
    columns, stored_rows = read_csv(manifest)
    for row in stored_rows:
        if row["paper_id"] in cards and cards[row["paper_id"]].ccie_paper_id and not row.get("ccie_paper_id"):
            row["ccie_paper_id"] = cards[row["paper_id"]].ccie_paper_id
    replace_csv_if_changed(manifest, columns, stored_rows, backup_dir=config.paths.llm_cache.parent / "manifest_backups")
    runs = previous.get("runs", [])
    if not runs and previous.get("last_run_seconds") is not None:
        runs = [{"paper_ids": previous["last_run_paper_ids"], "wall_seconds": previous["last_run_seconds"],
                 "extracted": sum(p["status"] == "extracted" for p in previous["papers"]), "skipped": 0,
                 "failed": previous["failed"]}]
    wall_seconds = round(time.perf_counter()-started, 3)
    runs.append({"paper_ids": [row["paper_id"] for row in rows], "wall_seconds": wall_seconds,
                 "extracted": sum(p["status"] == "extracted" for p in current),
                 "skipped": sum(p["status"] == "skipped" for p in current),
                 "failed": sum(p["status"] == "failed" for p in current)})
    report = {
        "provider_config": config.llm.provider, "papers": sorted(audits.values(), key=lambda a: a["paper_id"]),
        "last_run_paper_ids": [row["paper_id"] for row in rows],
        "last_run_seconds": wall_seconds, "runs": runs,
        "failed": sum(item["status"] == "failed" for item in current),
        "deferred": [item["paper_id"] for item in current if item["status"] == "deferred"],
        "quality_failed": [
            item["paper_id"] for item in current if item["status"] in {"extracted", "skipped"}
            and (not item.get("evidence_total") or item["evidence_passed"] / item["evidence_total"] < .9)
        ],
        "self_cards": len(cards), "ccie_duplicates_suppressed": len(ccie_cards)+len(cards)-len(merge_design_cards(list(cards.values()), ccie_cards)),
        "gate": None if full_corpus else "STOP: pilot complete; wait for user approval before expanding the corpus",
    }
    config.paths.reports.mkdir(parents=True, exist_ok=True)
    audit_path.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    return report

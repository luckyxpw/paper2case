"""Resumable, three-run threat extraction with audited source-document provenance."""

import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from threading import Event

import pyarrow as pa
import pyarrow.parquet as pq

from p2c.config import AppConfig
from p2c.extract.aggregate import aggregate_runs, assign_card_ids
from p2c.extract.design import build_user_text
from p2c.extract.evidence import EVIDENCE_VERIFIER_VERSION, verify_with_relocation, visible_pages
from p2c.ingest.candidates import backup_file, read_csv
from p2c.ingest.ccie import card_arrow_schema
from p2c.ingest.pdf2text import manifest_rows, read_pages
from p2c.llm import LLMClient, LLMError
from p2c.schemas import ThreatCard, threat_response_model
from p2c.taxonomy import load_taxonomy
from p2c.extract.resume import fingerprints

RUN_ID = "T03_threats_v1"


def write_json(path: Path, value) -> None:
    text = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_suffix(path.suffix + ".part")
    try:
        pending.write_text(text, encoding="utf-8")
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


def select_sources(config: AppConfig, *, limit=None, paper_ids=None) -> list[dict]:
    if limit is not None and limit < 0:
        raise ValueError("limit must be nonnegative")
    rows = [row for row in manifest_rows(config) if row["role"] in {"method", "applied", "original", "comment"}]
    if paper_ids:
        wanted = set(paper_ids)
        if wanted - {row["paper_id"] for row in rows}:
            raise ValueError("Requested paper is absent or has no threats source role")
        rows = [row for row in rows if row["paper_id"] in wanted]
    rows = rows if limit is None else rows[:limit]
    _, pairs = read_csv(config.paths.manifest / "comment_pairs_v1.csv", require_paper_id=False)
    targets = {}
    for pair in pairs:
        if pair["verified_by_user"].strip().lower() != "true":
            continue
        comment = pair["comment_paper_id"]
        if comment in targets and targets[comment] != pair["original_paper_id"]:
            raise ValueError("Comment has ambiguous verified target")
        targets[comment] = pair["original_paper_id"]
    selected = []
    for row in rows:
        source = row["paper_id"]
        if row["role"] == "comment" and source not in targets:
            raise ValueError(f"No verified target for comment: {source}")
        target = targets[source] if row["role"] == "comment" else source
        selected.append(row | {"target_paper_id": target})
    return selected


def prepare_document(row: dict, config: AppConfig) -> dict:
    pages = read_pages(config.paths.text / (row["paper_id"] + ".jsonl"))
    cap = config.llm.stages.threats.max_chars
    body, stats = build_user_text(row, pages, cap)
    context = {"source_paper_id": row["paper_id"], "target_paper_id": row["target_paper_id"],
               "role": row["role"], "design": row["design"]}
    user = "Trusted extraction context:\n" + json.dumps(context, sort_keys=True) + "\n\n" + body
    taxonomy = load_taxonomy(config.paths.taxonomy)
    facet = [{"id": m.id, "name_en": m.name_en, "name_zh": m.name_zh, "mechanism": m.mechanism}
             for m in taxonomy.motifs_for(row["design"])]
    system = (config.paths.prompts / "threats_system.md").read_text(encoding="utf-8")
    system += "\n\nApplicable taxonomy (complete names and mechanisms):\n" + json.dumps(facet, ensure_ascii=False, indent=2)
    model = threat_response_model(row["design"], row["role"])
    fingerprint, compatible = fingerprints({
        "system": system, "user": user, "schema": model.model_json_schema(),
        "llm": config.llm.model_dump(mode="json"), "run_family": RUN_ID,
    })
    metadata_path = config.paths.text / (row["paper_id"] + ".meta.json")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8")) if metadata_path.exists() else {}
    return {"row": row, "system": system, "user": user, "stats": stats, "model": model,
            "visible": visible_pages(pages, cap), "fingerprint": fingerprint,
            "pdf_sha256": metadata.get("pdf_sha256"), "compatible_fingerprints": compatible}


def verify_response(response, document: dict, config: AppConfig) -> tuple[dict, list[dict]]:
    entries, checks = [], []
    for index, threat in enumerate(response.threats):
        evidence = []
        for quote in threat.evidence:
            verified, audit = verify_with_relocation(quote, document["visible"], min_ratio=config.evidence.min_ratio)
            evidence.append(verified)
            checks.append(audit | {"threat_index": index, "motif_id": threat.motif_id.value})
        entries.append(threat.model_copy(update={"evidence": evidence}).model_dump(mode="json"))
    return {"threats": entries}, checks


def extract_run(document: dict, run_index: int, config: AppConfig, stop: Event, *, stop_on_timeout=True,
                stop_on_provider_failure=False) -> dict:
    started = time.perf_counter()
    source = document["row"]["paper_id"]
    base = {"source_paper_id": source, "target_paper_id": document["row"]["target_paper_id"],
            "source_design": document["row"]["design"], "source_role": document["row"]["role"],
            "run_index": run_index}
    path = config.paths.llm_cache.parent / "threats" / source / f"run_{run_index}.json"
    policy = {"version": EVIDENCE_VERIFIER_VERSION, "min_ratio": config.evidence.min_ratio}
    if path.exists():
        state = json.loads(path.read_text(encoding="utf-8"))
        if state["fingerprint"] in document.get("compatible_fingerprints", {document["fingerprint"]}):
            # A verifier revision never requires a new LLM request.
            if state.get("evidence_policy") != policy:
                backup_file(path, config.paths.llm_cache.parent / "threats_backups" / source)
                raw = document["model"].model_validate(state["raw_response"])
                verified, checks = verify_response(raw, document, config)
                state.update(response=verified, evidence_checks=checks, evidence_policy=policy,
                             evidence_passed=sum(check["verified"] for check in checks), evidence_total=len(checks))
                write_json(path, state)
            document["model"].model_validate(state["response"])
            return state | {"status": "skipped", "resume_seconds": round(time.perf_counter()-started, 3)}
        backup_file(path, config.paths.llm_cache.parent / "threats_backups" / source)
    if stop.is_set():
        return base | {"status": "cancelled"}
    client = LLMClient(config)
    started_at = datetime.now(timezone.utc).isoformat()
    try:
        response = client.complete(
            system=document["system"], user=document["user"], response_model=document["model"],
            run_id=f"{RUN_ID}:{run_index}", stage="threats",
            **({"retry_provider_errors": False} if stop_on_provider_failure else {}),
        )
    except LLMError as exc:
        usage_path = config.paths.llm_cache / "usage.jsonl"
        events = []
        if usage_path.exists():
            for line in usage_path.read_text(encoding="utf-8").splitlines():
                try:
                    events.append(json.loads(line))
                except ValueError:
                    # Another worker may be appending the last line right now.
                    continue
        events = [event for event in events if event["request_hash"] == client.last_request_hash]
        event = events[-1] if events else {}
        fatal = stop_on_provider_failure or (event.get("error_type") == "CLIRateLimit" or
                 (stop_on_timeout and event.get("error_type") == "CLITimeout")) or event.get("cli_metadata", {}).get(
            "diagnostic_category"
        ) in {"model_unavailable", "configuration_error", "authentication_required"}
        if fatal:
            stop.set()
        return base | {"status": "failed", "error_type": event.get("error_type", type(exc).__name__),
                       "request_hash": client.last_request_hash, "fatal_provider_error": fatal,
                       "elapsed_seconds": round(time.perf_counter()-started, 3)}
    record = json.loads((config.paths.llm_cache / (client.last_request_hash + ".json")).read_text(encoding="utf-8"))
    verified, checks = verify_response(response, document, config)
    state = base | {
        "status": "extracted", "fingerprint": document["fingerprint"], "evidence_policy": policy,
        "raw_response": response.model_dump(mode="json"), "response": verified,
        "evidence_checks": checks, "evidence_passed": sum(c["verified"] for c in checks),
        "evidence_total": len(checks), "request_hash": client.last_request_hash,
        "cache_hit": client.last_cache_hit, "provider": record["provider"], "model": record["model"],
        "usage": record["usage"], "cli_metadata": record.get("cli_metadata"),
        "elapsed_seconds": round(time.perf_counter()-started, 3),
        "started_at": started_at, "completed_at": datetime.now(timezone.utc).isoformat(),
        "input_stats": document["stats"], "pdf_sha256": document["pdf_sha256"],
    }
    write_json(path, state)
    return state


def write_cards(path: Path, cards: list[ThreatCard], *, backup_dir: Path | None = None) -> None:
    table = pa.Table.from_pylist([card.model_dump(mode="json") for card in cards],
                                schema=card_arrow_schema(ThreatCard))
    if path.exists() and pq.read_table(path).equals(table):
        return
    if backup_dir is not None:
        backup_file(path, backup_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_suffix(".parquet.part")
    try:
        pq.write_table(table, pending)
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


def resolve_batch_provider(config: AppConfig) -> tuple[AppConfig, dict]:
    """Auto may use another installed CLI after a recent confirmed quota refusal.

    This changes no model selector or persisted config, and does not share cache
    keys between providers. Completed logical-run checkpoints stay reusable.
    """
    info = {"requested_provider": config.llm.provider, "runtime_provider": config.llm.provider}
    if config.llm.provider != "auto" or config.llm.model.strip():
        return config, info
    usage = config.paths.llm_cache / "usage.jsonl"
    if not usage.exists():
        return config, info
    now = datetime.now(timezone.utc)
    timed_out_requests = set()
    for line in reversed(usage.read_text(encoding="utf-8").splitlines()):
        try:
            event = json.loads(line)
            age = (now-datetime.fromisoformat(event["created_at"])).total_seconds()
        except (ValueError, KeyError):
            continue
        if event.get("provider") != "claude_cli" or not 0 <= age <= 900:
            continue
        if event.get("success"):
            break
        if event.get("error_type") == "CLITimeout":
            timed_out_requests.add(event.get("request_hash"))
        quota = event.get("error_type") == "CLIRateLimit"
        if not quota and len(timed_out_requests) < 2:
            continue
        from p2c.llm_cli import CLIUnavailableError, probe_cli
        try:
            options = {"codex_bin": config.llm.codex_bin} if config.llm.codex_bin else {}
            spec = probe_cli("codex_cli", **options)
        except CLIUnavailableError:
            return config, info | {"fallback_unavailable": True}
        effective = config.model_copy(deep=True)
        effective.llm.provider = "codex_cli"
        return effective, info | {
            "runtime_provider": "codex_cli", "reason": "recent_claude_subscription_rate_limit" if quota else "multiple_recent_claude_timeouts",
            "source_event_at": event["created_at"], "lookback_seconds": 900,
            "cli_version": spec.version,
        }
    return config, info


def run_threats(config: AppConfig, *, limit=None, dry_run=False, paper_ids=None, full_corpus=False,
                provider_stopped=False, stop_on_provider_failure=False) -> dict:
    rows = select_sources(config, limit=limit, paper_ids=paper_ids)
    if dry_run:
        return {"dry_run": True, "provider": config.llm.provider, "n_runs": config.extract.n_runs,
                "requests": len(rows)*config.extract.n_runs,
                "sources": [{k: row[k] for k in ("paper_id", "target_paper_id", "role", "design")} for row in rows]}
    audit_path = config.paths.reports / "T03_threats_audit.json"
    previous_audit = json.loads(audit_path.read_text(encoding="utf-8")) if audit_path.exists() else {}
    # Preflight all inputs before invoking any provider.
    documents, preparation_failed = [], []
    for row in rows:
        try:
            documents.append(prepare_document(row, config))
        except (OSError, ValueError, RuntimeError) as exc:
            if not full_corpus:
                raise
            preparation_failed.append({"paper_id": row["paper_id"], "error_type": type(exc).__name__})
    runtime_config, provider_resolution = resolve_batch_provider(config)
    # An interrupted logical batch keeps its working backend even if the short
    # health-event window expired while other documents were being processed.
    previous_sources = {p["source_paper_id"]: p for p in previous_audit.get("papers", [])}
    matching_resume = bool(previous_audit.get("incomplete_papers")) and set(previous_sources) == {
        d["row"]["paper_id"] for d in documents
    } and all(
        all(r.get("fingerprint") in {None, d["fingerprint"]} for r in previous_sources[d["row"]["paper_id"]]["runs"])
        for d in documents
    )
    if (config.llm.provider == "auto" and not config.llm.model.strip() and matching_resume
            and previous_audit.get("provider_resolution", {}).get("runtime_provider") == "codex_cli"):
        runtime_config = config.model_copy(deep=True)
        runtime_config.llm.provider = "codex_cli"
        provider_resolution = {"requested_provider": "auto", "runtime_provider": "codex_cli",
                               "reason": "resume_previous_batch_backend"}
    started = time.perf_counter()
    stop, results = Event(), {}
    if provider_stopped:
        stop.set()
    progress_path = config.paths.reports / "T03_threats_progress.json"
    with ThreadPoolExecutor(max_workers=config.llm.max_concurrency) as executor:
        futures = {executor.submit(extract_run, doc, index, runtime_config, stop,
                                   **({"stop_on_timeout": False} if full_corpus and not stop_on_provider_failure else {}),
                                   **({"stop_on_provider_failure": True} if stop_on_provider_failure else {})): (doc, index)
                   for doc in documents for index in range(config.extract.n_runs)}
        for future in as_completed(futures):
            doc, index = futures[future]
            source = doc["row"]["paper_id"]
            try:
                result = future.result()
            except Exception as exc:
                result = {"source_paper_id": source, "target_paper_id": doc["row"]["target_paper_id"],
                          "run_index": index, "status": "failed", "error_type": type(exc).__name__}
            if stop_on_provider_failure and result["status"] == "failed":
                stop.set()
            results[(source, index)] = result
            progress = [
                {k: v for k, v in result.items() if k not in {"raw_response", "response", "evidence_checks", "cli_metadata"}}
                for _, result in sorted(results.items())
            ]
            write_json(progress_path, {"planned_requests": len(futures), "completed_requests": len(results),
                                       "requests": progress})
            print(f"Threats {source} run {index+1}/{config.extract.n_runs}: {result['status']}", flush=True)
    entries, summaries, incomplete = [], [], []
    taxonomy = load_taxonomy(config.paths.taxonomy)
    for doc in documents:
        row, source = doc["row"], doc["row"]["paper_id"]
        runs = [results[(source, index)] for index in range(config.extract.n_runs)]
        valid = all(run["status"] in {"extracted", "skipped"} for run in runs)
        summary = {"source_paper_id": source, "target_paper_id": row["target_paper_id"],
                   "role": row["role"], "design": row["design"], "year": row.get("year"),
                   "pdf_sha256": doc["pdf_sha256"], "input_stats": doc["stats"],
                   "complete": valid, "elapsed_seconds": round(sum(r.get("elapsed_seconds", 0) for r in runs), 3),
                   "runs": [{k:v for k,v in run.items() if k not in {"raw_response", "response"}} for run in runs]}
        summaries.append(summary)
        if not valid:
            incomplete.append(source)
            continue
        parsed = [doc["model"].model_validate(run["response"]).threats for run in runs]
        for entry in aggregate_runs(row["target_paper_id"], parsed, taxonomy=taxonomy):
            entries.append(entry | {"source_paper_id": source, "source_role": row["role"],
                                    "source_year": row.get("year"), "pdf_sha256": doc["pdf_sha256"],
                                    "request_hash": runs[entry["selected_run"]]["request_hash"]})
    # Preserve completed documents outside an explicitly selected subset on reruns.
    provenance_path = config.paths.kb / "cards_threat_provenance.json"
    old_provenance = json.loads(provenance_path.read_text(encoding="utf-8")) if provenance_path.exists() else []
    selected = {doc["row"]["paper_id"] for doc in documents}
    unselected_ids = {p["card_id"] for p in old_provenance if p["source_paper_id"] not in selected}
    old_cards = {}
    for name in ("cards_threat.parquet", "cards_threat_lowconf.parquet"):
        path = config.paths.kb / name
        if path.exists():
            old_cards.update({row["card_id"]: ThreatCard.model_validate(row) for row in pq.read_table(path).to_pylist()
                              if row["card_id"] in unselected_ids})
    for item in old_provenance:
        if item["source_paper_id"] not in selected and item["card_id"] in old_cards:
            entries.append({k:v for k,v in item.items() if k != "card_id"} | {"card": old_cards[item["card_id"]]})
    entries = assign_card_ids(entries)
    high = [entry["card"] for entry in entries if entry["retained"]]
    low = [entry["card"] for entry in entries if not entry["retained"]]
    backups = config.paths.llm_cache.parent / "threat_cards_backups"
    write_cards(config.paths.kb / "cards_threat.parquet", high, backup_dir=backups)
    write_cards(config.paths.kb / "cards_threat_lowconf.parquet", low, backup_dir=backups)
    backup_file(provenance_path, backups)
    provenance = [{k:v for k,v in entry.items() if k != "card"} | {"card_id": entry["card"].card_id}
                  for entry in entries]
    write_json(provenance_path, provenance)
    write_json(config.paths.reports / "T03_threat_cards.json",
               {"accepted": [c.model_dump(mode="json") for c in high], "lowconf": [c.model_dump(mode="json") for c in low]})
    quality_failed = []
    for summary in summaries:
        source_entries = [entry["card"] for entry in entries if entry["source_paper_id"] == summary["source_paper_id"]]
        evidence = [e for card in source_entries for e in card.evidence]
        summary["cards"] = len(source_entries)
        summary["accepted_cards"] = sum(e["retained"] for e in entries if e["source_paper_id"] == summary["source_paper_id"])
        summary["evidence_passed"] = sum(e.verified for e in evidence)
        summary["evidence_total"] = len(evidence)
        if evidence and summary["evidence_passed"]/len(evidence) < .9:
            quality_failed.append(summary["source_paper_id"])
    report = {"provider_config": config.llm.provider, "provider_resolution": provider_resolution,
              "n_runs": config.extract.n_runs,
              "paper_count": len(rows), "planned_requests": len(rows)*config.extract.n_runs,
              "failed": sum(r["status"]=="failed" for r in results.values()),
              "cancelled": sum(r["status"]=="cancelled" for r in results.values()),
              "incomplete_papers": incomplete, "quality_failed": quality_failed,
              "preparation_failed": preparation_failed,
              "last_run_seconds": round(time.perf_counter()-started, 3),
              "accepted_cards": len(high), "lowconf_cards": len(low), "papers": summaries,
              "gate": None if full_corpus else "STOP: review pilot results before expanding the corpus"}
    report["gen_other_accepted_share"] = sum(c.motif_id.value == "GEN-OTHER" for c in high)/len(high) if high else 0
    report["hard_gates_passed"] = not incomplete and not quality_failed and report["gen_other_accepted_share"] < .15
    previous_scope = [p["source_paper_id"] for p in previous_audit.get("papers", [])]
    current_scope = [p["source_paper_id"] for p in summaries]
    previous_fingerprints = [r.get("fingerprint") for p in previous_audit.get("papers", []) for r in p["runs"]]
    current_fingerprints = [r.get("fingerprint") for p in summaries for r in p["runs"]]
    known_pairs = [(old, new) for old, new in zip(previous_fingerprints, current_fingerprints)
                   if old is not None and new is not None]
    same_scope = (previous_scope == current_scope and bool(known_pairs)
                  and len(previous_fingerprints) == len(current_fingerprints)
                  and all(old == new for old, new in known_pairs))
    previous_full = same_scope and bool(previous_audit) and not previous_audit.get("incomplete_papers")
    full_seconds = previous_audit.get("first_complete_run_seconds", previous_audit.get("last_run_seconds")) if previous_full else None
    report["cumulative_processing_seconds"] = report["last_run_seconds"] + (
        previous_audit.get("cumulative_processing_seconds", previous_audit.get("last_run_seconds", 0))
        if same_scope else 0
    )
    report["first_complete_run_seconds"] = full_seconds if full_seconds is not None else (
        report["cumulative_processing_seconds"] if not incomplete else None
    )
    report["first_complete_provider_resolution"] = previous_audit.get(
        "first_complete_provider_resolution", previous_audit.get("provider_resolution")
    ) if previous_full else provider_resolution if not incomplete else None
    report["aggregation_policy"] = {
        "version": 4, "taxonomy_version": taxonomy.version, "similarity": "NFKC + default_process + token_set_ratio",
        "threshold": 70, "clustering": "complete_link",
        "agreement": "motif_distinct_runs",
        "retention": "motif_runs>=2 and verified_quote and (cluster_runs>=2 or best_fallback_if_no_repeated_cluster)",
    }
    history = previous_audit.get("run_history", []) if same_scope else []
    if same_scope and previous_audit and not history:
        previous_requests = [r for p in previous_audit.get("papers", []) for r in p["runs"]]
        history = [{
            "wall_seconds": previous_audit["last_run_seconds"],
            "provider_resolution": previous_audit.get("provider_resolution"),
            "extracted": sum(r["status"] == "extracted" for r in previous_requests),
            "skipped": sum(r["status"] == "skipped" for r in previous_requests),
            "failed": previous_audit["failed"], "cancelled": previous_audit["cancelled"],
        }]
    report["run_history"] = history + [{
        "wall_seconds": report["last_run_seconds"], "provider_resolution": provider_resolution,
        "extracted": sum(r["status"] == "extracted" for r in results.values()),
        "skipped": sum(r["status"] == "skipped" for r in results.values()),
        "failed": report["failed"], "cancelled": report["cancelled"],
    }]
    backup_file(audit_path, config.paths.llm_cache.parent / "threats_audit_backups")
    write_json(audit_path, report)
    return report

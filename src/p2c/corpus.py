"""Incremental full-corpus extraction and explicit per-source KB admission."""

import json
import time
import re
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq

from p2c.extract.design import run_design
from p2c.extract.threats import run_threats, write_json
from p2c.extract.critique import run_critique, select_pairs
from p2c.extract.evidence import verify_evidence, visible_pages
from p2c.ingest.ccie import run_import
from p2c.ingest.pairs import run_pairs
from p2c.ingest.pdf2text import manifest_rows, run_text, read_pages
from p2c.kb.build import build_kb, kb_stats
from p2c.schemas import DesignCard, ThreatCard, CritiqueCard, threat_response_model


def read_json(path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def write_corpus_report(config, path, result):
    """Persist portable artifact locations while leaving runtime results intact."""
    imported = result.get("import", {})
    if "outputs" in imported:
        root = config.paths.taxonomy.parent.parent
        result = result | {"import": imported | {
            "outputs": [(Path(name).relative_to(root) if Path(name).is_absolute() else Path(name)).as_posix()
                        for name in imported["outputs"]]}}
    write_json(path, result)


def cards_at(config, filename, model):
    path = config.paths.kb / filename
    return [model.model_validate(r) for r in pq.read_table(path).to_pylist()] if path.exists() else []


def same_source(config, paper_id, digest):
    """Old design checkpoints predate PDF hashes; their threat runs bind the PDF."""
    design = read_json(config.paths.llm_cache.parent / "design" / (paper_id + ".json"), {})
    known = [design.get("pdf_sha256"), design.get("audit", {}).get("pdf_sha256")]
    for path in (config.paths.llm_cache.parent / "threats" / paper_id).glob("run_*.json"):
        known.append(read_json(path, {}).get("pdf_sha256"))
    known = [value for value in known if value]
    return bool(known) and set(known) == {digest}


def quota_since(config, offset):
    path = config.paths.llm_cache / "usage.jsonl"
    events = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()[offset:]] if path.exists() else []
    return any(e.get("error_type") == "CLIRateLimit" for e in events)


def reusable_threats(row, states, digest, n_runs):
    """An unchanged PDF is insufficient when its reviewed facet/target changes."""
    if len(states) != n_runs:
        return False
    model = threat_response_model(row["design"], row["role"])
    for state in states:
        if state.get("pdf_sha256") != digest or state.get("target_paper_id") != row["target_paper_id"]:
            return False
        try:
            parsed = model.model_validate(state.get("response"))
        except ValueError:
            return False
        if not parsed.threats and (state.get("source_design"), state.get("source_role")) != (row["design"], row["role"]):
            return False
    return True


def admission(config, text_audit, *, report_prefix="T10"):
    """Quarantine whole source papers; retain immutable extraction artifacts."""
    if not re.fullmatch(r"[A-Za-z0-9_-]+", report_prefix):
        raise ValueError("Report prefix must be a safe filename component")
    text = {r["paper_id"]: r for r in text_audit["papers"]}
    rows = [r for r in manifest_rows(config) if r["paper_id"] in text]
    designs = cards_at(config, "cards_design_self.parquet", DesignCard)
    design_map = {card.paper_id: card for card in designs}
    threats = cards_at(config, "cards_threat.parquet", ThreatCard)
    low = cards_at(config, "cards_threat_lowconf.parquet", ThreatCard)
    critiques = cards_at(config, "cards_critique.parquet", CritiqueCard)
    provenance = {p["card_id"]: p for p in read_json(config.paths.kb / "cards_threat_provenance.json", [])}
    cprov = {p["card_id"]: p for p in read_json(config.paths.kb / "cards_critique_provenance.json", [])}
    previous = read_json(config.paths.kb / "admission.json", {})
    gates = {p["paper_id"]: p for p in previous.get("papers", []) if p["paper_id"] not in text}
    gates.update({r["paper_id"]: {"paper_id": r["paper_id"], "reasons": [], "stages": {}} for r in rows})
    for row in rows:
        pid = row["paper_id"]
        if text.get(pid, {}).get("status") not in {"converted", "skipped"}:
            gates[pid]["reasons"].append("text_unusable")
        if row["role"] in {"original", "applied"} and not any(c.paper_id == pid for c in designs):
            gates[pid]["reasons"].append("design_missing")
        if pid in design_map and design_map[pid].design != row.get("design"):
            gates[pid]["reasons"].append("design_conflicts_with_manifest")
        if row["role"] in {"method", "original", "applied", "comment"}:
            states = [read_json(config.paths.llm_cache.parent / "threats" / pid / f"run_{i}.json", {})
                      for i in range(config.extract.n_runs)]
            if not all(s.get("pdf_sha256") == text.get(pid, {}).get("pdf_sha256") and "response" in s for s in states):
                gates[pid]["reasons"].append("threats_incomplete")
    def evidence_gate(pid, stage, evidence, cap):
        if pid not in gates:
            return
        try:
            pages = visible_pages(read_pages(config.paths.text / (pid + ".jsonl")), cap)
            # Admission checks the stored citation; it must not silently pass a
            # relocated quote while leaving the old page number in the card.
            checked = [verify_evidence(e, pages, min_ratio=config.evidence.min_ratio)[0] for e in evidence]
        except (OSError, ValueError):
            checked = []
        passed = sum(e.verified for e in checked)
        total = len(evidence)
        ratio = passed / total if total else 1.0
        gates[pid]["stages"][stage] = {"passed": passed, "total": total, "ratio": ratio}
        if ratio < .9:
            gates[pid]["reasons"].append(stage + "_evidence_below_90pct")
    for card in designs:
        if card.paper_id in text:
            evidence_gate(card.paper_id, "design", card.evidence, config.llm.stages.design.max_chars)
    for row in rows:
        pid = row["paper_id"]
        evidence = [e for c in threats + low if provenance[c.card_id]["source_paper_id"] == pid for e in c.evidence]
        wrong_facet = [c for c in threats + low if provenance[c.card_id]["source_paper_id"] == pid
                       and c.design != (design_map[c.paper_id].design if c.card_kind == "instance" and c.paper_id in design_map else row.get("design"))]
        if wrong_facet:
            gates[pid]["reasons"].append("threat_design_conflicts_with_source_design")
        if evidence:
            evidence_gate(pid, "threats", evidence, config.llm.stages.threats.max_chars)
    for card in critiques:
        sources = cprov[card.card_id]["evidence_sources"]
        for pid in set(sources):
            if pid in text:
                evidence_gate(pid, "critique", [e for e, source in zip(card.evidence, sources) if source == pid],
                              config.llm.stages.critique.max_chars)
    excluded = {pid: g["reasons"] for pid, g in gates.items() if g["reasons"]}
    retained = [c for c in threats if provenance[c.card_id]["source_paper_id"] not in excluded and c.paper_id not in excluded]
    other = sum(c.motif_id.value == "GEN-OTHER" for c in retained)
    share = other / len(retained) if retained else 0
    before_share = share
    if share >= .15:
        # A corpus-level failure quarantines whole contributing papers, never
        # silently drops just their inconvenient GEN-OTHER cards.
        affected = {provenance[c.card_id]["source_paper_id"] for c in retained if c.motif_id.value == "GEN-OTHER"}
        for pid in affected:
            gates[pid]["reasons"].append("corpus_gen_other_share_at_least_15pct")
        excluded = {pid: g["reasons"] for pid, g in gates.items() if g["reasons"]}
        retained = [c for c in threats if provenance[c.card_id]["source_paper_id"] not in excluded and c.paper_id not in excluded]
        other = sum(c.motif_id.value == "GEN-OTHER" for c in retained)
        share = other / len(retained) if retained else 0
    result = {"version": 1, "excluded_papers": excluded, "papers": list(gates.values()),
              "gen_other_count": other, "retained_threats": len(retained), "gen_other_share": share,
              "gen_other_share_before_quarantine": before_share,
              "gen_other_passed": share < .15}
    write_json(config.paths.kb / "admission.json", result)
    write_json(config.paths.reports / f"{report_prefix}_admission.json", result)
    return result


def run_corpus(config, *, provider="codex_cli", limit=None, dry_run=False, reextract_paper_ids=None,
               report_prefix="T10", stop_on_provider_failure=False):
    if limit is not None and limit < 0:
        raise ValueError("limit must be nonnegative")
    if provider not in {"codex_cli", "claude_cli"}:
        raise ValueError("Select one CLI backend; full-corpus runs never silently switch accounts")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", report_prefix):
        raise ValueError("Report prefix must be a safe filename component")
    runtime = config.model_copy(deep=True)
    runtime.llm.provider = provider
    runtime.llm.max_concurrency = 2
    reextract = set(reextract_paper_ids or [])
    if dry_run:
        return {"dry_run": True, "provider": provider, "concurrency": 2,
                "import": run_import(config, dry_run=True), "limit": limit,
                "reextract_paper_ids": sorted(reextract), "report_prefix": report_prefix}
    if limit == 0:
        return {"dry_run": False, "provider": provider, "limit": 0, "papers": [], "wall_seconds": 0}
    started = time.perf_counter()
    usage = config.paths.llm_cache / "usage.jsonl"
    offset = len(usage.read_text(encoding="utf-8").splitlines()) if usage.exists() else 0
    result = {"provider": provider, "persisted_provider": config.llm.provider, "concurrency": 2,
              "usage_offset": offset, "import": run_import(config), "pairs": run_pairs(config)}
    text = run_text(config, limit=limit)
    result["text"] = text
    chosen = {r["paper_id"] for r in text["papers"] if r["status"] in {"converted", "skipped"}}
    rows = [r for r in manifest_rows(config) if r["paper_id"] in chosen]
    if reextract - {r["paper_id"] for r in manifest_rows(config)}:
        raise ValueError("Requested re-extraction paper is absent from the merged manifest")
    result["reextract_paper_ids"] = sorted(reextract)
    digests = {r["paper_id"]: r["pdf_sha256"] for r in text["papers"] if r["paper_id"] in chosen}
    existing = {c.paper_id for c in cards_at(config, "cards_design_self.parquet", DesignCard)}
    design_rows = [r for r in rows if r["role"] in {"original", "applied"}]
    reused = [r["paper_id"] for r in design_rows if r["paper_id"] not in reextract and r["paper_id"] in existing and same_source(config, r["paper_id"], digests[r["paper_id"]])]
    pending = [r["paper_id"] for r in design_rows if r["paper_id"] not in reused]
    result["design_reused"] = reused
    result["design"] = run_design(runtime, paper_ids=pending, full_corpus=True) if pending else {"pending": [], "failed": 0}
    # Existing accepted sources are immutable in this expansion. All three raw
    # runs must bind the unchanged PDF before skipping them.
    prov = read_json(config.paths.kb / "cards_threat_provenance.json", [])
    stored_sources = {p["source_paper_id"] for p in prov}
    pair_targets = {p["comment_paper_id"]: p["original_paper_id"] for p in select_pairs(config)}
    reused_threats, pending_threats = [], []
    for row in rows:
        if row["role"] not in {"method", "applied", "original", "comment"}:
            continue
        pid = row["paper_id"]
        states = [read_json(config.paths.llm_cache.parent / "threats" / pid / f"run_{i}.json", {}) for i in range(config.extract.n_runs)]
        typed_row = row | {"target_paper_id": pair_targets.get(pid, pid)}
        complete = pid not in reextract and pid in stored_sources and reusable_threats(typed_row, states, digests[pid], config.extract.n_runs)
        (reused_threats if complete else pending_threats).append(pid)
    result["threats_reused"] = reused_threats
    write_corpus_report(config, config.paths.reports / f"{report_prefix}_corpus_progress.json", result)
    result["threats"] = run_threats(runtime, paper_ids=pending_threats, full_corpus=True,
                                    provider_stopped=quota_since(config, offset),
                                    **({"stop_on_provider_failure": True} if stop_on_provider_failure else {})) if pending_threats else {"pending": [], "failed": 0}
    if stop_on_provider_failure and (result["threats"].get("failed") or result["threats"].get("cancelled")
                                     or result["threats"].get("preparation_failed")):
        events = [json.loads(line) for line in usage.read_text(encoding="utf-8").splitlines()[offset:]] if usage.exists() else []
        result.update(status="stopped_after_provider_failure", kb_rebuilt=False,
                      wall_seconds=round(time.perf_counter()-started, 3), usage_end=offset+len(events),
                      calls_by_provider=dict(Counter(e["provider"] for e in events)),
                      calls_by_stage=dict(Counter(e["stage"] for e in events)),
                      quota_exhausted=quota_since(config, offset))
        write_corpus_report(config, config.paths.reports / f"{report_prefix}_corpus_audit.json", result)
        return result
    # Verified pairs already accepted under T04 remain unchanged, including its
    # reviewed character cap. New pairs use the current cap and selected backend.
    accepted = {c.card_id for c in cards_at(config, "cards_critique.parquet", CritiqueCard)}
    pairs = select_pairs(config)
    result["critique_reused"] = [p["pair_id"] for p in pairs if "C:" + p["comment_paper_id"] in accepted]
    pending_pairs = [p["pair_id"] for p in pairs if "C:" + p["comment_paper_id"] not in accepted
                     and {p["comment_paper_id"], *([p["reply_paper_id"]] if p.get("reply_paper_id") else [])} <= chosen]
    result["critique_deferred_sources"] = [p["pair_id"] for p in pairs
                                           if p["pair_id"] not in result["critique_reused"] + pending_pairs]
    result["critique"] = run_critique(runtime, pair_ids=pending_pairs) if pending_pairs and not quota_since(config, offset) else {"pending": pending_pairs}
    result["admission"] = admission(config, text, report_prefix=report_prefix)
    result["kb"] = build_kb(config)
    result["stats"] = kb_stats(config)
    events = [json.loads(line) for line in usage.read_text(encoding="utf-8").splitlines()[offset:]] if usage.exists() else []
    result.update(wall_seconds=round(time.perf_counter() - started, 3), usage_end=offset+len(events),
                  calls_by_provider=dict(Counter(e["provider"] for e in events)),
                  calls_by_stage=dict(Counter(e["stage"] for e in events)),
                  quota_exhausted=quota_since(config, offset))
    write_corpus_report(config, config.paths.reports / f"{report_prefix}_corpus_audit.json", result)
    return result

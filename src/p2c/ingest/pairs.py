"""Import only human-verified comment pairs with available local PDFs."""

import hashlib
import json
import re

from p2c.config import AppConfig
from p2c.ingest.candidates import PAPER_COLUMNS, read_csv, replace_csv_if_changed


def run_pairs(config: AppConfig, *, limit: int | None = None, dry_run: bool = False) -> dict:
    if limit is not None and limit < 0:
        raise ValueError("limit must be nonnegative")
    directory = config.paths.manifest
    _, pairs = read_csv(directory / "comment_pairs_v1.csv", require_paper_id=False)
    selected = [pair for pair in pairs if pair["verified_by_user"].strip().lower() == "true"]
    if limit is not None:
        selected = selected[:limit]
    metadata_path = directory / "s2_pdf_metadata.json"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8")) if metadata_path.exists() else {}
    target = directory / "papers_v1.csv"
    columns, existing = read_csv(target) if target.exists() else ([], [])
    columns = list(dict.fromkeys([*columns, *PAPER_COLUMNS]))
    rows = [{key: row.get(key, "") for key in columns} for row in existing]
    by_id = {row["paper_id"]: row for row in rows}
    if len(by_id) != len(rows):
        raise ValueError("Duplicate paper_id in manifest")
    report = {"dry_run": dry_run, "pair_ids": [], "added": [], "existing": [],
              "missing_pdfs": [], "uncertain_metadata": [], "conflicts": []}
    for pair in selected:
        report["pair_ids"].append(pair["pair_id"])
        for role in ("original", "comment", "reply"):
            paper_id = pair.get(role + "_paper_id", "").strip()
            if not paper_id:
                continue
            if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", paper_id):
                raise ValueError("Unsafe paper_id in verified pair")
            source = config.paths.raw_pdfs / (paper_id + ".pdf")
            if not source.is_file():
                report["missing_pdfs"].append(paper_id)
                continue
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            info = metadata.get(paper_id, {})
            if info.get("pdf_sha256") != digest:
                info = {}
            if not info.get("title") or not info.get("year"):
                report["uncertain_metadata"].append(paper_id)
            # No filenames, expected motifs, or prior-paper memory are metadata sources.
            provenance = {
                "pair_id": pair["pair_id"], "pair_notes": pair.get("notes", ""),
                "pdf_sha256": digest, "pdf_metadata": info,
            }
            note = "s2_metadata=" + json.dumps(provenance, ensure_ascii=False, sort_keys=True)
            incoming = dict.fromkeys(columns, "") | {
                "paper_id": paper_id, "role": role, "design": pair["design"],
                "title": info.get("title", ""), "authors": info.get("authors", ""),
                "year": str(info.get("year", "")), "venue": info.get("venue", ""),
                "doi": info.get("doi", ""), "pdf_path": source.relative_to(config.paths.taxonomy.parent.parent).as_posix()
                if source.is_relative_to(config.paths.taxonomy.parent.parent) else str(source),
                "notes": note,
            }
            if paper_id in by_id:
                row = by_id[paper_id]
                for key, value in incoming.items():
                    if key == "notes":
                        if note not in row.get("notes", ""):
                            row["notes"] = " | ".join(filter(None, [row.get("notes", ""), note]))
                    elif not row.get(key):
                        row[key] = value
                    elif value and row[key] != value:
                        report["conflicts"].append({"paper_id": paper_id, "field": key, "preserved": row[key], "incoming": value})
                report["existing"].append(paper_id)
            else:
                rows.append(incoming)
                by_id[paper_id] = incoming
                report["added"].append(paper_id)
    report["papers_rows"] = len(rows)
    if not dry_run:
        report["manifest_changed"] = replace_csv_if_changed(
            target, columns, rows, backup_dir=config.paths.llm_cache.parent / "manifest_backups",
        )
        config.paths.reports.mkdir(parents=True, exist_ok=True)
        (config.paths.reports / "T03_s2_ingest_audit.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
        )
    return report

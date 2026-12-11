"""Deterministic, field-stratified S3 candidates and human-owned manifests."""

import csv
import hashlib
import json
import math
import re
import shutil
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from rapidfuzz import fuzz

CANDIDATE_COLUMNS = [
    "ccie_paper_id", "title", "authors", "year", "design", "subtype",
    "n_edges", "eo_max", "research_question",
]
PAPER_COLUMNS = [
    "paper_id", "role", "design", "title", "authors", "year", "venue", "doi",
    "pdf_path", "ccie_paper_id", "notes", "revisited_by",
]
DRAFT_NAMES = ("s1_method_papers_draft.csv", "s3_applied_seed_draft.csv", "s1b_classic_methods_draft.csv")
DRAFT_NOTE_FIELDS = ("priority", "motifs", "subtype", "batch", "revisited_by", "where_to_find")
TITLE_MATCH_THRESHOLD = 92
PAIR_COLUMNS = [
    "pair_id", "original_paper_id", "comment_paper_id", "reply_paper_id",
    "design", "expected_motifs", "verified_by_user",
    "notes",
]
# Unverified transcriptions of PLAN section 3, not bibliographic verification.
SEED_PAIRS = [
    ("minwage", "card1994minwage", "neumark2000minwage", "card2000minwage", "DID", "DID-MEASUREMENT;DID-CONTROL-CHOICE"),
    ("police", "levitt1997police", "mccrary2002police", "levitt2002police", "IV", "ANY-DATA-ERROR;IV-WEAK"),
    ("schools", "hoxby2000schools", "rothstein2007schools", "hoxby2007schools", "IV", "ANY-DATA-ERROR;IV-SPECIFICATION-SEARCH"),
    ("institutions", "acemoglu2001institutions", "albouy2012institutions", "acemoglu2012institutions", "IV", "ANY-DATA-ERROR;IV-WEAK;IV-EXCLUSION;IV-INDEPENDENCE"),
    ("rainfall", "miguel2004conflict", "ciccone2011conflict", "miguel2011conflict", "IV", "IV-INSTRUMENT-SPEC;ANY-DYNAMICS"),
    ("abortion", "donohue2001crime", "foote2008crime", "donohue2008crime", "DID", "ANY-DATA-ERROR;DID-MEASUREMENT;DID-INFERENCE"),
    ("pregnant", "kearney2015pregnant", "jaeger2020pregnant", "kearney2020pregnant", "IV", "IV-EXCLUSION;DID-PT-TREND"),
    ("border", "dube2010minwage", "neumark2014minwage", "allegretto2017minwage", "DID", "DID-CONTROL-CHOICE"),
]


def rank_key(row: dict) -> tuple:
    return (-row["eo_max"], -row["n_edges"], row["ccie_paper_id"])


def select_stratified(rows: list[dict], target: int) -> list[dict]:
    """Reserve one per observed stratum, then use proportional largest remainders."""
    if target < 0:
        raise ValueError("target must be nonnegative")
    if len(rows) <= target:
        return sorted(rows, key=rank_key)
    if target == 0:
        return []
    groups = defaultdict(list)
    for row in rows:
        groups[row["stratum"]].append(row)
    for group in groups.values():
        group.sort(key=rank_key)
    names = sorted(groups)
    quotas = {name: 0 for name in names}
    if target >= len(names):
        quotas = {name: 1 for name in names}
    remaining = target - sum(quotas.values())
    capacity = {name: len(groups[name]) - quotas[name] for name in names}
    total = sum(capacity.values())
    ideal = {name: remaining * capacity[name] / total for name in names}
    for name in names:
        quotas[name] += math.floor(ideal[name])
    left = target - sum(quotas.values())
    for name in sorted(names, key=lambda name: (-(ideal[name] % 1), name))[:left]:
        quotas[name] += 1
    selected = [row for name in names for row in groups[name][:quotas[name]]]
    return sorted(selected, key=rank_key)


def select_candidates(rows: list[dict], *, limit: int | None = None) -> list[dict]:
    selected = []
    for design, target in [("DID", 120), ("IV", 80), ("SSIV", 60)]:
        selected.extend(select_stratified([r for r in rows if r["design"] == design], target))
    selected.sort(key=rank_key)
    return selected if limit is None else selected[:limit]


def read_csv(path: Path, *, require_paper_id: bool = True) -> tuple[list[str], list[dict]]:
    # utf-8-sig also accepts ordinary UTF-8, preserving human Excel CSVs with BOM.
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        columns = reader.fieldnames or []
        rows = list(reader)
    if require_paper_id and "paper_id" not in columns:
        raise ValueError(f"Manifest has no paper_id column: {path}")
    return columns, rows


def read_drafts(directory: Path) -> tuple[list[dict], dict]:
    rows, sources = [], {}
    for name in DRAFT_NAMES:
        path = directory / name
        if not path.exists():
            sources[name] = {"exists": False, "rows": 0}
            continue
        _, items = read_csv(path)
        sources[name] = {
            "exists": True, "rows": len(items),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
        for row_number, row in enumerate(items, start=2):
            if not (row.get("paper_id") or "").strip():
                raise ValueError(f"Empty paper_id in {name}:{row_number}")
            if None in row:
                raise ValueError(f"Malformed CSV row in {name}:{row_number}")
            rows.append(row | {"_draft_source": name})
    return rows, sources


def backup_file(path: Path, directory: Path) -> None:
    if not path.exists():
        return
    digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
    backup = directory / f"{path.name}.{digest}.bak"
    if not backup.exists():
        directory.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, backup)


def replace_csv_if_changed(path: Path, columns: list[str], rows: list[dict], *, backup_dir: Path | None = None) -> bool:
    """Atomic, content-idempotent update; caller first merges human-owned rows."""
    if path.exists():
        existing_columns, existing = read_csv(path, require_paper_id=False)
        if existing_columns == columns and existing == rows:
            return False
    if backup_dir is not None:
        backup_file(path, backup_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_suffix(path.suffix + ".part")
    try:
        with pending.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="raise")
            writer.writeheader()
            writer.writerows(rows)
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)
    return True


def sync_draft_notes(notes: str, generated: str) -> str:
    """Refresh generated JSON blocks without rewriting human notes."""
    decoder = json.JSONDecoder()
    pattern = re.compile(r'(?:^| \| )(draft_metadata|draft_extra)=')
    for match in pattern.finditer(generated):
        _, size = decoder.raw_decode(generated[match.end():])
        block = match.group(1) + '=' + generated[match.end():match.end()+size]
        if block in notes:
            # Earlier imports may retain a historical block beside the current
            # one. Do not rewrite that history when the current block is present.
            continue
        existing = next((item for item in pattern.finditer(notes) if item.group(1) == match.group(1)), None)
        if existing:
            _, old_size = decoder.raw_decode(notes[existing.end():])
            start = existing.end()-len(match.group(1))-1
            notes = notes[:start] + block + notes[existing.end()+old_size:]
        elif block not in notes:
            notes = ' | '.join(part for part in (notes, block) if part)
    return notes


def merge_draft_manifests(directory: Path, *, root: Path, dry_run: bool = False) -> dict:
    """Merge only existing PDF files, preserving existing rows and nonempty edits."""
    drafts, sources = read_drafts(directory)
    path = directory / "papers_v1.csv"
    old_columns, old_rows = read_csv(path) if path.exists() else ([], [])
    columns = list(dict.fromkeys([*old_columns, *PAPER_COLUMNS]))
    rows = [{name: row.get(name, "") or "" for name in columns} for row in old_rows]
    by_id = {}
    for row in rows:
        if row["paper_id"] in by_id:
            raise ValueError(f"Duplicate paper_id in {path}: {row['paper_id']}")
        by_id[row["paper_id"]] = row
    missing, merged, conflicts = [], [], []
    available = Counter()
    available_ids = []
    for draft in drafts:
        raw_path = (draft.get("pdf_path") or "").strip()
        pdf_path = Path(raw_path)
        resolved = (pdf_path if pdf_path.is_absolute() else root / pdf_path).resolve()
        if not raw_path or not resolved.is_file():
            missing.append({
                "source": draft["_draft_source"], "paper_id": draft["paper_id"],
                "title": draft.get("title", ""), "pdf_path": raw_path,
                "resolved_path": str(resolved) if raw_path else "",
                "reason": "missing_file" if raw_path else "empty_pdf_path",
            })
            continue
        available[draft["_draft_source"]] += 1
        available_ids.append(draft["paper_id"])
        metadata = {name: draft[name] for name in DRAFT_NOTE_FIELDS if draft.get(name)}
        note_block = "draft_metadata=" + json.dumps(metadata, ensure_ascii=False, sort_keys=True) if metadata else ""
        incoming = {name: draft.get(name, "") or "" for name in columns}
        # Preserve arbitrary nonempty draft columns in notes rather than losing them.
        unknown = {name: value for name, value in draft.items() if name not in columns and name not in DRAFT_NOTE_FIELDS and not name.startswith("_") and value}
        if unknown:
            note_block += (" | " if note_block else "") + "draft_extra=" + json.dumps(unknown, ensure_ascii=False, sort_keys=True)
        current = by_id.get(draft["paper_id"])
        if current is None:
            incoming["notes"] = " | ".join(part for part in [incoming["notes"], note_block] if part)
            rows.append(incoming)
            by_id[incoming["paper_id"]] = incoming
            merged.append(incoming["paper_id"])
            continue
        for name in columns:
            if name == "notes":
                note = incoming["notes"]
                if note and note not in current["notes"]:
                    current["notes"] = " | ".join(part for part in [current["notes"], note] if part)
                current["notes"] = sync_draft_notes(current["notes"], note_block)
            elif not current[name]:
                current[name] = incoming[name]
            elif incoming[name] and current[name] != incoming[name]:
                conflicts.append({"paper_id": current["paper_id"], "column": name, "kept": current[name], "draft": incoming[name]})
    changed = old_columns != columns or old_rows != rows
    if not dry_run:
        replace_csv_if_changed(path, columns, rows, backup_dir=root / "cache/manifest_backups")
    return {
        "sources": sources, "draft_rows": len(drafts), "available_pdfs": dict(available),
        "available_paper_ids": sorted(set(available_ids)),
        "missing_pdfs": missing, "added_paper_ids": merged, "papers_rows": len(rows),
        "conflicts": conflicts, "manifest_changed": changed,
    }


def normalize_match_title(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold().replace("&", " and ")
    return " ".join(re.sub(r"[^\w]+", " ", value).split())


def exclude_s3_draft_titles(rows: list[dict], drafts: list[dict], *, threshold: float = TITLE_MATCH_THRESHOLD) -> tuple[list[dict], list[dict]]:
    """Exclude before stratified sampling, independently of draft PDF presence.

    Token-set matching handles punctuation, word order and working-paper titles.
    A length guard prevents a short generic title from matching a long title
    purely because its words are a subset. No year restriction is imposed.
    """
    seeds = [(draft, normalize_match_title(draft.get("title", ""))) for draft in drafts if draft.get("_draft_source") == DRAFT_NAMES[1]]
    kept, excluded = [], []
    for row in rows:
        title = normalize_match_title(row["title"])
        best = None
        for draft, seed in seeds:
            if not title or not seed or min(len(title), len(seed)) / max(len(title), len(seed)) < 0.75:
                continue
            score = fuzz.token_set_ratio(title, seed)
            if score >= threshold and (best is None or score > best[0]):
                best = score, draft
        if best is None:
            kept.append(row)
        else:
            score, draft = best
            excluded.append({
                "ccie_paper_id": row["ccie_paper_id"], "ccie_title": row["title"],
                "draft_paper_id": draft["paper_id"], "draft_title": draft["title"],
                "score": score,
            })
    return kept, excluded


def write_csv_if_missing(path: Path, columns: list[str], rows: list[dict]) -> None:
    """Never overwrite human edits or an already completed candidate file."""
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_suffix(path.suffix + ".part")
    try:
        with pending.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


def initialize_manifests(directory: Path, *, dry_run: bool = False) -> list[Path]:
    paths = [directory / "papers_v1.csv", directory / "comment_pairs_v1.csv"]
    if not dry_run:
        write_csv_if_missing(paths[0], PAPER_COLUMNS, [])
        rows = [dict(zip(PAIR_COLUMNS, (*pair, "false", "类 shift-share" if pair[0] == "pregnant" else ""), strict=True)) for pair in SEED_PAIRS]
        write_csv_if_missing(paths[1], PAIR_COLUMNS, rows)
    return paths

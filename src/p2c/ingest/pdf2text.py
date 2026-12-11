"""Page-preserving local PDF conversion, with removable bibliography spans."""

import hashlib
import json
import re
import time
import unicodedata
from collections import Counter
from pathlib import Path

import pymupdf

from p2c.config import AppConfig
from p2c.ingest.candidates import backup_file, read_csv

CONVERTER_VERSION = 6
# Fixed, local function/common-word vocabulary: no dictionary downloads or OCR.
# Counting tokens (rather than alphabetic character coverage) catches Caesar-
# shifted fonts whose output still consists entirely of Latin letters.
COMMON_ENGLISH_WORDS = frozenset("""
a about above after again against all also am an and any are as at be because
been before being below between both but by can cannot could did do does doing
down during each few for from further had has have having he her here hers
herself him himself his how i if in into is it its itself just may me might
more most must my myself no nor not now of off on once only or other our ours
ourselves out over own same she should so some such than that the their theirs
them themselves then there these they this those through to too under until up
us very was we were what when where which while who whom why will with would
you your yours yourself yourselves one two first second new use used using
however since thus whether without within across among although another even
either neither per rather respectively respectively both each effect effects
data model estimates estimate estimated results sample treatment control time
year years table figure regression standard errors study paper analysis
""".split())


def visible_glyphs(text: str) -> Counter:
    """Compare literal printable glyphs; never decode PDF font control codes."""
    return Counter(c for c in unicodedata.normalize("NFKC", text)
                   if not c.isspace() and unicodedata.category(c) != "Cc")
REFERENCE_HEADING = re.compile(r"^\s*(?:(?:[IVX]+|\d+)[.)]?\s+)?(?:references|bibliography|literature cited)\s*$", re.I)
RESUME_HEADING = re.compile(
    r"^\s*(?:(?:online|web|internet|technical|supplementary)\s+)?appendi(?:x|ces)"
    r"(?:\s*[A-Z0-9]?(?:\s*[:.\-].*)?|\s+(?:table|figure)\s+(?:\d+|[IVXLC]+).*)?\s*$"
    r"|^\s*(?:table|figure)\s+(?:\d+|[IVXLC]+)(?:\s*[:.\-—].*)?\s*$", re.I,
)


def manifest_rows(config: AppConfig) -> list[dict]:
    _, rows = read_csv(config.paths.manifest / "papers_v1.csv")
    ids = [row["paper_id"] for row in rows]
    if len(ids) != len(set(ids)) or any(not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", value) for value in ids):
        raise ValueError("Manifest paper_ids must be unique safe slugs")
    return rows


def mark_references(texts: list[str]) -> list[dict]:
    """Keep original text; mark offsets, including mixed body/reference pages.

    Explicit appendix/table/figure headings end a bibliography, so appendices
    and post-reference tables are retained in the model input.
    """
    active = False
    pages = []
    for number, text in enumerate(texts, 1):
        spans = []
        start = 0 if active else None
        offset = 0
        for line in text.splitlines(keepends=True):
            if REFERENCE_HEADING.fullmatch(line.strip()):
                if not active:
                    start, active = offset, True
            elif active and RESUME_HEADING.fullmatch(line.strip()):
                if start is not None and offset > start:
                    spans.append([start, offset])
                start, active = None, False
            offset += len(line)
        if active and start is not None and len(text) > start:
            spans.append([start, len(text)])
        pages.append({"page": number, "text": text, "is_reference": bool(spans), "reference_spans": spans})
    return pages


def page_quality(text: str) -> dict:
    """Conservative English-text check: numeric tables are not symbol corruption."""
    normalized = unicodedata.normalize("NFKC", text)
    visible = [c for c in normalized if not c.isspace()]
    size = len(visible)
    words = re.findall(r"\b[A-Za-z]{3,}\b", normalized)
    coverage = sum(map(len, words)) / max(size, 1)
    letters = sum(c.isascii() and c.isalpha() for c in visible) / max(size, 1)
    symbols = sum(not c.isalnum() for c in visible) / max(size, 1)
    tokens = re.findall(r"\b[A-Za-z]+\b", normalized.casefold())
    common_ratio = sum(w in COMMON_ENGLISH_WORDS for w in tokens) / max(len(tokens), 1)
    symbol_corruption = size >= 120 and coverage < .10 and letters < .20 and symbols > .35
    # Sparse numeric/formula pages do not supply enough English to diagnose a
    # shifted font. Record their ratio, but require 20 tokens for that test.
    shifted = len(tokens) >= 20 and common_ratio < .10
    garbled = symbol_corruption or shifted
    return {"readable_word_coverage": round(coverage, 4), "latin_letter_ratio": round(letters, 4),
            "symbol_ratio": round(symbols, 4), "common_english_word_ratio": round(common_ratio, 4),
            "english_tokens": len(tokens), "shifted_text": shifted, "garbled": garbled}


def prompt_page_text(page: dict) -> str:
    if page.get("excluded_from_model", False):
        return ""
    text = page["text"]
    parts, cursor = [], 0
    for start, end in page.get("reference_spans", []):
        if not 0 <= cursor <= start <= end <= len(text):
            raise ValueError("Invalid reference span")
        parts.append(text[cursor:start])
        cursor = end
    parts.append(text[cursor:])
    return "".join(parts)


def read_pages(path: Path) -> list[dict]:
    pages = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if [page["page"] for page in pages] != list(range(1, len(pages) + 1)):
        raise ValueError(f"Non-sequential PDF pages: {path}")
    return pages


def convert_paper(row: dict, config: AppConfig) -> dict:
    started = time.perf_counter()
    root = config.paths.taxonomy.parent.parent
    source = Path(row["pdf_path"])
    source = source if source.is_absolute() else root / source
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    output = config.paths.text / f"{row['paper_id']}.jsonl"
    metadata = config.paths.text / f"{row['paper_id']}.meta.json"
    if output.exists():
        if not metadata.exists():
            raise ValueError(f"Existing text has no provenance: {output}")
        previous = json.loads(metadata.read_text(encoding="utf-8"))
        if previous["pdf_sha256"] == digest and previous["converter_version"] == CONVERTER_VERSION:
            read_pages(output)
            return previous | {"status": "quality_rejected" if previous.get("quality_rejected") else "skipped",
                               "resume_seconds": round(time.perf_counter()-started, 3)}
        backups = config.paths.llm_cache.parent / "text_backups"
        backup_file(output, backups)
        backup_file(metadata, backups)
    with pymupdf.open(source) as document:
        texts = [page.get_text(sort=True) for page in document]
        pages = mark_references(texts)
        native_pages = mark_references([page.get_text(sort=False) for page in document])
        for page in pages:
            page["text_quality"] = page_quality(page["text"])
            page["excluded_from_model"] = page["text_quality"]["garbled"]
            page["exclusion_reason"] = "garbled_text" if page["excluded_from_model"] else None
            primary = prompt_page_text(page)
            native = prompt_page_text(native_pages[page["page"]-1])
            # Alternative reading order comes directly from the same PDF page.
            # Never restore reference/garbled text absent from the model input.
            page["verification_texts"] = [native] if primary and native != primary and not (visible_glyphs(native)-visible_glyphs(primary)) else []
        image_pages = [i+1 for i, page in enumerate(document) if len(texts[i].strip()) < 100 and page.get_images()]
    empty = [i+1 for i, text in enumerate(texts) if not text.strip()]
    short = [i+1 for i, text in enumerate(texts) if len(text.strip()) < 100]
    garbled = [page["page"] for page in pages if page["excluded_from_model"]]
    rejected = len(garbled) > len(pages) / 2
    if rejected:
        for page in pages:
            page.update(excluded_from_model=True, exclusion_reason="majority_garbled_paper", verification_texts=[])
    if not rejected and not any(prompt_page_text(page).strip() for page in pages):
        raise ValueError(f"{row['paper_id']}: no readable text layer; scanned/garbled PDF unsupported; v1 does not perform OCR")
    warnings = []
    if garbled:
        warnings.append("garbled_pages_excluded")
    if empty:
        warnings.append("empty_text_pages")
    if image_pages:
        warnings.append("possible_scanned_pages_no_ocr")
    if short and not empty:
        warnings.append("sparse_text_pages")
    if not any(page["is_reference"] for page in pages):
        warnings.append("reference_heading_not_detected")
    chars = sum(map(len, texts))
    nonref = sum(len(prompt_page_text(page)) for page in pages)
    if nonref > config.text.max_chars:
        warnings.append("model_input_will_be_truncated")
    result = {
        "paper_id": row["paper_id"], "role": row["role"], "design": row["design"],
        "status": "quality_rejected" if rejected else "converted", "quality_rejected": rejected,
        "rejection_reason": "majority_garbled_pages" if rejected else None,
        "pdf_sha256": digest, "converter_version": CONVERTER_VERSION,
        "native_verification_pages": [p["page"] for p in pages if p["verification_texts"]],
        "pages": len(pages), "characters": chars, "nonreference_characters": nonref,
        "reference_pages": [p["page"] for p in pages if p["is_reference"]],
        "garbled_pages": garbled, "excluded_pages": [p["page"] for p in pages if p["excluded_from_model"]],
        "empty_pages": empty, "sparse_pages": short, "possible_scanned_pages": image_pages,
        "warnings": warnings, "elapsed_seconds": round(time.perf_counter()-started, 3),
    }
    config.paths.text.mkdir(parents=True, exist_ok=True)
    pending = output.with_suffix(".jsonl.part")
    try:
        pending.write_text("".join(json.dumps(p, ensure_ascii=False)+"\n" for p in pages), encoding="utf-8")
        pending.replace(output)
        metadata.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    finally:
        pending.unlink(missing_ok=True)
    return result


def run_text(config: AppConfig, *, limit: int | None = None, dry_run: bool = False) -> dict:
    if limit is not None and limit < 0:
        raise ValueError("limit must be nonnegative")
    rows = manifest_rows(config)
    if limit is not None:
        rows = rows[:limit]
    if dry_run:
        return {"dry_run": True, "paper_ids": [row["paper_id"] for row in rows]}
    results = []
    for row in rows:
        try:
            item = convert_paper(row, config)
        except (OSError, ValueError, RuntimeError) as exc:
            item = {"paper_id": row["paper_id"], "status": "failed", "error": str(exc)}
        results.append(item)
    report = {"dry_run": False, "papers": results, "failed": sum(p["status"] == "failed" for p in results),
              "quality_rejected": [p["paper_id"] for p in results if p["status"] == "quality_rejected"]}
    config.paths.reports.mkdir(parents=True, exist_ok=True)
    (config.paths.reports / "T02_text_audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    return report

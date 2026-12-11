import hashlib
import json

from p2c.config import AppConfig, PathsConfig
from p2c.ingest.candidates import PAPER_COLUMNS, read_csv, replace_csv_if_changed
from p2c.ingest.pairs import run_pairs


def setup_pairs(tmp_path):
    config = AppConfig(paths=PathsConfig(
        taxonomy=tmp_path / "specs/threat_taxonomy_v1.yaml",
        manifest=tmp_path / "data/manifest", raw_pdfs=tmp_path / "data/raw/pdfs",
        llm_cache=tmp_path / "cache/llm", reports=tmp_path / "reports",
    ))
    config.paths.raw_pdfs.mkdir(parents=True)
    pairs = [
        {"pair_id": "verified", "original_paper_id": "original2000", "comment_paper_id": "comment2001",
         "reply_paper_id": "reply2002", "design": "IV", "verified_by_user": "true", "notes": "Checked versions"},
        {"pair_id": "police", "original_paper_id": "police1997", "comment_paper_id": "", "reply_paper_id": "",
         "design": "IV", "verified_by_user": "false", "notes": "Scanned PDF excluded"},
    ]
    replace_csv_if_changed(config.paths.manifest / "comment_pairs_v1.csv", list(pairs[0]), pairs)
    replace_csv_if_changed(config.paths.manifest / "papers_v1.csv", PAPER_COLUMNS, [])
    metadata = {}
    for pid in ("original2000", "comment2001", "reply2002", "police1997"):
        source = config.paths.raw_pdfs / (pid + ".pdf")
        source.write_bytes(b"synthetic fixture, no PDF parsing is needed by the manifest merger")
        metadata[pid] = {"title": "Verified " + pid, "year": 1999, "pdf_sha256": hashlib.sha256(source.read_bytes()).hexdigest()}
    (config.paths.manifest / "s2_pdf_metadata.json").write_text(json.dumps(metadata), encoding="utf-8")
    return config


def test_verified_pairs_merge_idempotently_and_dry_run_is_read_only(tmp_path):
    config = setup_pairs(tmp_path)
    path = config.paths.manifest / "papers_v1.csv"
    before = path.read_bytes()
    preview = run_pairs(config, dry_run=True)
    assert len(preview["added"]) == 3 and path.read_bytes() == before
    assert not config.paths.reports.exists()
    first = run_pairs(config)
    assert first["papers_rows"] == 3 and not first["uncertain_metadata"]
    columns, rows = read_csv(path)
    assert {r["role"] for r in rows} == {"original", "comment", "reply"}
    assert all(r["design"] == "IV" and r["year"] == "1999" for r in rows)
    assert all("pdf_metadata" in r["notes"] for r in rows)
    assert not any(r["paper_id"] == "police1997" for r in rows)
    mtime = path.stat().st_mtime_ns
    assert not run_pairs(config)["manifest_changed"]
    assert path.stat().st_mtime_ns == mtime


def test_missing_or_unverified_metadata_is_not_guessed(tmp_path):
    config = setup_pairs(tmp_path)
    (config.paths.raw_pdfs / "reply2002.pdf").unlink()
    (config.paths.raw_pdfs / "original2000.pdf").write_bytes(b"replacement PDF")
    result = run_pairs(config)
    assert result["missing_pdfs"] == ["reply2002"]
    assert result["uncertain_metadata"] == ["original2000"]
    rows = read_csv(config.paths.manifest / "papers_v1.csv")[1]
    original = next(row for row in rows if row["paper_id"] == "original2000")
    assert original["title"] == "" and original["year"] == ""


def test_existing_nonempty_human_metadata_is_preserved(tmp_path):
    config = setup_pairs(tmp_path)
    path = config.paths.manifest / "papers_v1.csv"
    row = dict.fromkeys(PAPER_COLUMNS, "") | {"paper_id": "original2000", "title": "Human title", "notes": "Human note"}
    replace_csv_if_changed(path, PAPER_COLUMNS, [row])
    report = run_pairs(config, limit=1)
    original = read_csv(path)[1][0]
    assert original["title"] == "Human title" and original["notes"].startswith("Human note | ")
    assert report["conflicts"][0]["field"] == "title"
    assert run_pairs(config, limit=0, dry_run=True)["pair_ids"] == []

import csv
import json
from pathlib import Path

import pytest

from p2c.ingest.candidates import (
    DRAFT_NAMES, PAPER_COLUMNS, exclude_s3_draft_titles, initialize_manifests,
    merge_draft_manifests, read_csv, read_drafts, select_candidates,
)


def write_rows(path: Path, columns: list[str], rows: list[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def test_pdf_merge_preserves_metadata_revisited_column_and_is_idempotent(tmp_path: Path, monkeypatch):
    root = tmp_path / "project"
    directory = root / "data/manifest"
    pdf = root / "data/raw/pdfs/present.pdf"
    pdf.parent.mkdir(parents=True)
    pdf.write_bytes(b"%PDF-synthetic-existence-fixture")
    rows = [
        {"paper_id": "present", "role": "applied", "design": "SSIV", "title": "Synthetic paper",
         "pdf_path": "data/raw/pdfs/present.pdf", "notes": "保留原备注", "priority": "core",
         "motifs": "SSIV-SHOCKS", "subtype": "bartik", "batch": "1",
         "revisited_by": "method2024", "where_to_find": "Author page"},
        {"paper_id": "absent", "pdf_path": "data/raw/pdfs/absent.pdf"},
        {"paper_id": "directory", "pdf_path": "data/raw/pdfs"},
        {"paper_id": "empty", "pdf_path": ""},
    ]
    path = directory / DRAFT_NAMES[1]
    columns = list(dict.fromkeys(name for row in rows for name in row))
    write_rows(path, columns, rows)
    original = path.read_bytes()
    monkeypatch.chdir(tmp_path)
    preview = merge_draft_manifests(directory, root=root, dry_run=True)
    assert preview["added_paper_ids"] == ["present"]
    assert not (directory / "papers_v1.csv").exists()
    result = merge_draft_manifests(directory, root=root)
    fields, merged = read_csv(directory / "papers_v1.csv")
    assert fields == PAPER_COLUMNS and len(merged) == 1
    assert merged[0]["revisited_by"] == "method2024"
    assert merged[0]["notes"].startswith("保留原备注 | draft_metadata=")
    metadata = json.loads(merged[0]["notes"].split("draft_metadata=", 1)[1])
    assert metadata == {name: rows[0][name] for name in ["priority", "motifs", "subtype", "batch", "revisited_by", "where_to_find"]}
    assert {row["paper_id"] for row in result["missing_pdfs"]} == {"absent", "directory", "empty"}
    mtime = (directory / "papers_v1.csv").stat().st_mtime_ns
    again = merge_draft_manifests(directory, root=root)
    assert not again["manifest_changed"]
    assert mtime == (directory / "papers_v1.csv").stat().st_mtime_ns
    assert path.read_bytes() == original


def test_existing_human_rows_and_columns_survive_and_new_pdfs_are_discovered(tmp_path: Path):
    directory = tmp_path / "data/manifest"
    paper = directory / "papers_v1.csv"
    write_rows(paper, ["paper_id", "title", "notes", "reviewer_column"], [
        {"paper_id": "existing", "title": "Human corrected title", "notes": "Human note", "reviewer_column": "keep"},
        {"paper_id": "manual_only", "title": "Manual missing PDF", "notes": "do not remove"},
    ])
    draft = directory / DRAFT_NAMES[0]
    write_rows(draft, ["paper_id", "title", "pdf_path", "revisited_by"], [
        {"paper_id": "existing", "title": "Original draft title", "pdf_path": "data/raw/pdfs/existing.pdf", "revisited_by": "methodA"},
        {"paper_id": "new", "title": "New draft", "pdf_path": "data/raw/pdfs/new.pdf"},
    ])
    first = merge_draft_manifests(directory, root=tmp_path)
    assert first["papers_rows"] == 2
    pdf_dir = tmp_path / "data/raw/pdfs"
    pdf_dir.mkdir(parents=True)
    for name in ["existing", "new"]:
        (pdf_dir / f"{name}.pdf").write_bytes(b"%PDF-synthetic")
    second = merge_draft_manifests(directory, root=tmp_path)
    _, rows = read_csv(paper)
    mapped = {row["paper_id"]: row for row in rows}
    assert second["added_paper_ids"] == ["new"]
    assert len(rows) == 3 and mapped["existing"]["title"] == "Human corrected title"
    assert mapped["existing"]["reviewer_column"] == "keep"
    assert mapped["existing"]["revisited_by"] == "methodA"
    assert second["conflicts"][0]["column"] == "title"
    assert list((tmp_path / "cache/manifest_backups").glob("papers_v1.csv.*.bak"))


def test_absolute_pdf_paths_and_legacy_header_migration(tmp_path: Path):
    directory = tmp_path / "manifest"
    pdf = tmp_path / "absolute.pdf"
    pdf.write_bytes(b"%PDF-synthetic")
    write_rows(directory / "papers_v1.csv", ["paper_id", "notes"], [])
    write_rows(directory / DRAFT_NAMES[0], ["paper_id", "pdf_path"], [{"paper_id": "absolute", "pdf_path": str(pdf)}])
    result = merge_draft_manifests(directory, root=tmp_path)
    fields, rows = read_csv(directory / "papers_v1.csv")
    assert "revisited_by" in fields and rows[0]["pdf_path"] == str(pdf)
    assert result["missing_pdfs"] == []


def test_s3_exclusion_uses_fuzzy_title_not_pdf_or_year_and_precedes_quota():
    drafts = [
        {"_draft_source": DRAFT_NAMES[1], "paper_id": "human", "title": "Bartik Instruments: What, When, Why, and How", "pdf_path": "missing.pdf", "year": "2020"},
        {"_draft_source": DRAFT_NAMES[0], "paper_id": "method", "title": "Keep this S1 title"},
        {"_draft_source": DRAFT_NAMES[1], "paper_id": "generic", "title": "Effects of Policy"},
    ]
    rows = [
        {"ccie_paper_id": "old_wp", "title": "BARTIK Instruments - What When Why & How", "year": 2010, "design": "SSIV", "stratum": "J", "eo_max": 9, "n_edges": 5},
        {"ccie_paper_id": "s1_keep", "title": "Keep this S1 title", "design": "SSIV", "stratum": "J", "eo_max": 8, "n_edges": 4},
        {"ccie_paper_id": "different", "title": "Different Institutions and the Long Run Effects of Policy on Migration", "design": "SSIV", "stratum": "J", "eo_max": 7, "n_edges": 3},
    ]
    kept, excluded = exclude_s3_draft_titles(rows, drafts)
    assert [row["ccie_paper_id"] for row in excluded] == ["old_wp"]
    assert excluded[0]["score"] == 100
    assert {row["ccie_paper_id"] for row in select_candidates(kept)} == {"s1_keep", "different"}


def test_seed_pair_verification_is_never_reset_by_draft_merging(tmp_path: Path):
    _, pair_path = initialize_manifests(tmp_path)
    text = pair_path.read_text(encoding="utf-8").replace("false", "true", 1)
    pair_path.write_text(text, encoding="utf-8")
    initialize_manifests(tmp_path)
    merge_draft_manifests(tmp_path, root=tmp_path)
    assert pair_path.read_text(encoding="utf-8") == text


def test_duplicate_existing_ids_and_malformed_drafts_are_rejected(tmp_path: Path):
    write_rows(tmp_path / "papers_v1.csv", ["paper_id"], [{"paper_id": "duplicate"}, {"paper_id": "duplicate"}])
    with pytest.raises(ValueError, match="Duplicate paper_id"):
        merge_draft_manifests(tmp_path, root=tmp_path)
    (tmp_path / DRAFT_NAMES[0]).write_text("paper_id,title\n,missing id\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Empty paper_id"):
        read_drafts(tmp_path)


def test_classic_optional_methods_are_merged_only_when_pdf_exists(tmp_path):
    pdf=tmp_path/"data/raw/pdfs/classic.pdf"
    pdf.parent.mkdir(parents=True);pdf.write_bytes(b"local PDF presence fixture")
    directory=tmp_path/"data/manifest"
    write_rows(directory/"s1b_classic_methods_draft.csv",["paper_id","role","design","priority","pdf_path"],[
        {"paper_id":"classic","role":"method","design":"DID","priority":"optional","pdf_path":"data/raw/pdfs/classic.pdf"},
        {"paper_id":"missing","role":"method","design":"DID","priority":"core","pdf_path":"data/raw/pdfs/missing.pdf"}])
    result=merge_draft_manifests(directory,root=tmp_path)
    assert result["added_paper_ids"]==["classic"]
    assert [r["paper_id"] for r in result["missing_pdfs"]]==["missing"]
    assert '"priority": "optional"' in read_csv(directory/"papers_v1.csv")[1][0]["notes"]


def test_changed_draft_metadata_replaces_generated_json_and_preserves_human_fields(tmp_path):
    directory=tmp_path/'data/manifest'
    pdf=tmp_path/'data/raw/pdfs/method.pdf';pdf.parent.mkdir(parents=True);pdf.write_bytes(b'local fixture')
    draft={'paper_id':'method','role':'method','design':'DID','title':'Draft title',
           'pdf_path':'data/raw/pdfs/method.pdf','motifs':'old_motif',
           'notes':'Human note with | separator','custom':'preserve | JSON string'}
    write_rows(directory/DRAFT_NAMES[0],list(draft),[draft])
    merge_draft_manifests(directory,root=tmp_path)
    fields,rows=read_csv(directory/'papers_v1.csv')
    rows[0]['title']='Human corrected title'
    rows[0]['notes']+=' | Reviewer suffix'
    write_rows(directory/'papers_v1.csv',fields,rows)
    before=read_csv(directory/'papers_v1.csv')[1]
    draft['motifs']='new_motif'
    write_rows(directory/DRAFT_NAMES[0],list(draft),[draft])
    merge_draft_manifests(directory,root=tmp_path)
    after=read_csv(directory/'papers_v1.csv')[1]
    assert {k:v for k,v in before[0].items() if k!='notes'}=={k:v for k,v in after[0].items() if k!='notes'}
    assert after[0]['notes']==before[0]['notes'].replace('old_motif','new_motif')
    assert after[0]['notes'].count('draft_metadata=')==1
    assert not merge_draft_manifests(directory,root=tmp_path)['manifest_changed']


def test_current_generated_block_does_not_rewrite_historical_corrections():
    from p2c.ingest.candidates import sync_draft_notes
    old='draft_metadata={"subtype": "old"} | Reviewed correction | draft_metadata={"subtype": "current"}'
    assert sync_draft_notes(old,'draft_metadata={"subtype": "current"}')==old

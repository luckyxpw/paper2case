import io
import json
from pathlib import Path
from unittest.mock import Mock

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from p2c.ingest import ccie
from p2c.ingest.candidates import initialize_manifests, select_candidates, select_stratified
from p2c.schemas import DesignCard


def test_download_is_atomic_and_skips_existing_files(tmp_path: Path, monkeypatch):
    buffer = io.BytesIO()
    pq.write_table(pa.table({"paper_id": ["example"]}), buffer)
    opener = Mock(side_effect=lambda *args, **kwargs: io.BytesIO(buffer.getvalue()))
    monkeypatch.setattr(ccie, "urlopen", opener)
    targets = ccie.download_sources(tmp_path)
    assert len(targets) == 4 and opener.call_count == 4
    assert ccie.download_sources(tmp_path) == targets
    assert opener.call_count == 4
    manifest = json.loads((tmp_path / "sources.json").read_text(encoding="utf-8"))
    assert all(record["rows"] == 1 and len(record["sha256"]) == 64 for record in manifest)
    assert not list(tmp_path.glob("*.part"))


def test_download_dry_run_and_failed_response_leave_no_outputs(tmp_path: Path, monkeypatch):
    target = tmp_path / "raw"
    opener = Mock(return_value=io.BytesIO(b"not parquet"))
    monkeypatch.setattr(ccie, "urlopen", opener)
    assert len(ccie.download_sources(target, dry_run=True)) == 4
    assert not target.exists()
    opener.assert_not_called()
    with pytest.raises(pa.ArrowInvalid):
        ccie.download_sources(target)
    assert not list(target.iterdir())


def test_download_retries_transient_failures_without_repeating_completed_files(tmp_path: Path, monkeypatch):
    buffer = io.BytesIO()
    pq.write_table(pa.table({"paper_id": ["synthetic"]}), buffer)
    responses = [TimeoutError("temporary"), *(io.BytesIO(buffer.getvalue()) for _ in range(4))]
    opener = Mock(side_effect=responses)
    monkeypatch.setattr(ccie, "urlopen", opener)
    pause = Mock()
    monkeypatch.setattr(ccie.time, "sleep", pause)
    assert len(ccie.download_sources(tmp_path)) == 4
    assert opener.call_count == 5
    pause.assert_called_once_with(1)


def test_dictionary_covers_types_examples_and_missingness(tmp_path: Path):
    path = tmp_path / "example.parquet"
    pq.write_table(pa.table({"value": [None, "a", "a", "b", "c", "d"], "empty": [None] * 6}), path)
    result = ccie.data_dictionary([path])[path.name]
    assert result["rows"] == 6
    assert result["columns"]["value"] == {
        "dtype": "string", "nulls": 1, "examples": ["a", "b", "c"], "missing_ratio": 1 / 6,
    }
    assert result["columns"]["empty"]["missing_ratio"] == 1


def synthetic_edge(paper_id="w0001", **changes):
    return {
        "paper_id": paper_id, "title": "Synthetic paper", "year": 2001.0,
        "edge_overlap": 4, "cause": "policy", "effect": "employment",
        "sources_of_exogenous_variation": None, "jel_cause": "H20", "jel_effect": "J21",
        "causal_inference_method": "did", "is_labour": True, "is_finance": False,
    } | changes


@pytest.fixture
def synthetic_data(tmp_path: Path):
    graph = tmp_path / "graph.parquet"
    rows = [
        synthetic_edge(),
        synthetic_edge(cause="tax", edge_overlap=7),
        synthetic_edge(cause="tax", edge_overlap=5),  # Duplicate edge, not another paper.
        synthetic_edge(cause="irrelevant low EO", edge_overlap=3),
        synthetic_edge("DP2", title="Synthetic IV", causal_inference_method="iv",
                       sources_of_exogenous_variation="A Bartik shift-share instrument", claim_snippets='["Exact CCIE snippet"]'),
        synthetic_edge("w0003", title="Synthetic event study", causal_inference_method="event study"),
        synthetic_edge("w0004", title="Synthetic FE", causal_inference_method="fixed effects models"),
        synthetic_edge("w0005", title="Synthetic theory", causal_inference_method="theoretical/non-empirical"),
        synthetic_edge("w0006", title="Synthetic unknown", causal_inference_method="do not know"),
    ]
    # Keep optional snippets for all rows in the Arrow schema.
    rows = [dict(row, claim_snippets=row.get("claim_snippets")) for row in rows]
    pq.write_table(pa.Table.from_pylist(rows), graph)
    metadata = tmp_path / "metadata.parquet"
    pq.write_table(pa.Table.from_pylist([
        {"paper_id": "0001_nber", "title": "Synthetic paper", "year_of_release": 2001.0, "authors": "Author One; Author Two"},
        {"paper_id": "DP2_cepr", "title": "Synthetic IV", "year_of_release": 2001.0, "authors": "Author Three"},
        {"paper_id": "0003_nber", "title": "Synthetic event study", "year_of_release": 2001.0, "authors": "Author Four"},
    ]), metadata)
    return graph, metadata


def test_eo_filter_top_three_unique_edges_ssiv_and_evidence(synthetic_data):
    graph, metadata = synthetic_data
    papers, audit = ccie.collect_papers([graph])
    cards, candidates, card_audit = ccie.build_cards(papers, metadata)
    assert len(cards) == 3
    assert audit["duplicate_eligible_edges"] == 1
    by_external = {card.ccie_paper_id: card for card in cards}
    assert by_external["w0001"].research_question == "tax → employment; policy → employment"
    assert by_external["w0001"].authors == ["Author One", "Author Two"]
    assert by_external["w0001"].evidence == []
    ssiv = by_external["DP2"]
    assert ssiv.design == "SSIV" and ssiv.design_subtype == "bartik"
    assert ssiv.evidence[0].quote == "Exact CCIE snippet"
    assert ssiv.evidence[0].page is None and not ssiv.evidence[0].verified
    assert ssiv.extraction_meta.model == "external:ccie"
    assert ssiv.extraction_meta.run_id == "ccie_eo4"
    assert by_external["w0003"].design_subtype == "event_study"
    assert card_audit["metadata_matches"] == {"id_and_title_year": 3}
    assert {r["ccie_paper_id"]: r["n_edges"] for r in candidates}["w0001"] == 2
    assert len(card_audit["ssiv_examples"]) == 1


def test_method_usage_deduplicates_and_defines_denominator(synthetic_data):
    graph, _ = synthetic_data
    papers, _ = ccie.collect_papers([graph])
    rows = ccie.method_usage(papers)
    overall = {row["design"]: row for row in rows if row["field"] is None}
    assert overall["DID"]["n_papers"] == 2
    assert overall["SSIV"]["n_papers"] == 1
    assert overall["IV"]["n_papers"] == 0
    assert overall["DID"]["n_empirical_papers"] == 4  # DID, SSIV, event study, FE.
    assert overall["DID"]["share_of_empirical_papers"] == 0.5
    assert overall["DID"]["period"] == "2000-2004"
    assert overall["DID"]["n_graph_papers"] == 6
    assert all(row["small_sample"] and row["source"] == "ccie" for row in rows)
    assert {row["field"] for row in rows} == {None, "labour"}


def test_low_eo_papers_still_enter_method_usage_denominator(tmp_path: Path):
    path = tmp_path / "low.parquet"
    pq.write_table(pa.Table.from_pylist([synthetic_edge(edge_overlap=1)]), path)
    papers, _ = ccie.collect_papers([path])
    assert not next(iter(papers.values()))["edges"]
    assert next(row for row in ccie.method_usage(papers) if row["design"] == "DID")["n_papers"] == 1


def test_external_id_match_must_be_validated_by_title_and_year():
    metadata = {"paper_id": "0001_nber", "title": "Wrong title", "year_of_release": 2001}
    paper = {"paper_id": "w0001", "title": "Actual title", "year": 2001}
    assert ccie.match_metadata(paper, {"w0001": [metadata]}, {}) == (None, "unmatched_metadata")
    valid = metadata | {"title": "Actual title"}
    assert ccie.match_metadata(paper, {}, {("actual title", 2001): [valid, valid]}) == (None, "ambiguous_metadata")


def test_missing_columns_and_conflicting_ids_are_rejected(tmp_path: Path):
    path = tmp_path / "invalid.parquet"
    pq.write_table(pa.table({"paper_id": ["w1"]}), path)
    with pytest.raises(ValueError, match="Missing CCIE columns"):
        ccie.collect_papers([path])
    pq.write_table(pa.Table.from_pylist([synthetic_edge(), synthetic_edge(year=2002.0)]), path)
    with pytest.raises(ValueError, match="Conflicting identity"):
        ccie.collect_papers([path])


def test_card_parquet_schema_preserves_empty_evidence_type(tmp_path: Path, design_payload):
    card = DesignCard.model_validate(design_payload | {"source": "ccie_light", "jel_source": "ccie", "evidence": []})
    path = tmp_path / "cards.parquet"
    table = pa.Table.from_pylist([card.model_dump(mode="json")], schema=ccie.card_arrow_schema())
    ccie.write_parquet_if_missing(path, table)
    reread = pq.read_table(path)
    assert pa.types.is_struct(reread.schema.field("evidence").type.value_type)
    assert DesignCard.model_validate(reread.to_pylist()[0]) == card
    ccie.write_parquet_if_missing(path, table.slice(0, 0))
    assert pq.read_table(path).num_rows == 1


def test_stratification_respects_quotas_and_global_eo_order():
    rows = [{"stratum": group, "ccie_paper_id": f"{group}{i}", "eo_max": 9 - i, "n_edges": 2, "design": "DID"}
            for group, count in [("A", 9), ("B", 1), ("C", 5)] for i in range(count)]
    selected = select_stratified(rows, 6)
    assert len(selected) == 6 and {r["stratum"] for r in selected} == {"A", "B", "C"}
    assert [r["eo_max"] for r in selected] == sorted([r["eo_max"] for r in selected], reverse=True)
    assert select_stratified(rows, 0) == []
    assert len(select_stratified(rows, 1)) == 1


def test_candidate_caps_and_no_duplicate_ids():
    rows = [{"ccie_paper_id": f"{design}{i}", "design": design, "eo_max": 9, "n_edges": 1, "stratum": "J"}
            for design in ["DID", "IV", "SSIV"] for i in range(150)]
    result = select_candidates(rows)
    assert {design: sum(r["design"] == design for r in result) for design in ["DID", "IV", "SSIV"]} == {"DID": 120, "IV": 80, "SSIV": 60}
    assert len({row["ccie_paper_id"] for row in result}) == 260


def test_human_manifests_are_seeded_once_and_never_overwritten(tmp_path: Path):
    import csv

    initialize_manifests(tmp_path, dry_run=True)
    assert not list(tmp_path.iterdir())
    papers, pairs = initialize_manifests(tmp_path)
    with pairs.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 8 and {row["verified_by_user"] for row in rows} == {"false"}
    assert rows[6]["design"] == "IV" and rows[6]["notes"] == "类 shift-share"
    papers.write_text("human edits\n", encoding="utf-8")
    initialize_manifests(tmp_path)
    assert papers.read_text(encoding="utf-8") == "human edits\n"


def test_import_dry_run_is_offline_and_writes_nothing(config, tmp_path: Path, monkeypatch):
    from p2c.config import PathsConfig

    config.paths = PathsConfig(
        raw_ccie=tmp_path / "raw", kb=tmp_path / "kb", manifest=tmp_path / "manifest",
        reports=tmp_path / "reports",
    )
    opener = Mock(side_effect=AssertionError("dry-run must be offline"))
    monkeypatch.setattr(ccie, "urlopen", opener)
    result = ccie.run_import(config, limit=10, dry_run=True)
    assert result["dry_run"] and result["limit"] == 10
    assert all("limit10" in path for path in result["outputs"])
    opener.assert_not_called()
    assert not list(tmp_path.iterdir())


def test_import_end_to_end_and_resume_are_offline_and_idempotent(config, tmp_path: Path, monkeypatch, synthetic_data):
    from p2c.config import PathsConfig

    graph, metadata = synthetic_data
    config.paths = PathsConfig(
        raw_ccie=tmp_path / "raw", kb=tmp_path / "kb", manifest=tmp_path / "manifest",
        reports=tmp_path / "reports", taxonomy=tmp_path / "specs/taxonomy.yaml",
    )
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/PLAN_v1.md").write_text("Synthetic test specification\n", encoding="utf-8")
    downloader = Mock(return_value=[metadata, graph])
    monkeypatch.setattr(ccie, "download_sources", downloader)
    first = ccie.run_import(config)
    assert first["card_counts"] == {"DID": 2, "SSIV": 1}
    report=(config.paths.reports/'T01_ccie.md').read_text(encoding='utf-8')
    assert '无缺失 PDF' in report and '有限运行不检查' not in report
    assert 'raw/import_audit.json' in report
    assert str(tmp_path) not in report
    outputs = [Path(path) for path in first["outputs"]]
    before = {path: path.stat().st_mtime_ns for path in outputs}
    second = ccie.run_import(config)
    assert second["resumed"] is True
    assert before == {path: path.stat().st_mtime_ns for path in outputs}
    downloader.assert_called_once()
    # Interrupted after card/rate output: preserve those artifacts and rebuild CSV.
    candidate = config.paths.manifest / "candidates_s3.csv"
    candidate.unlink()
    third = ccie.run_import(config)
    assert third["candidate_counts"] == {"DID": 2, "SSIV": 1}
    assert (config.paths.kb / "cards_design_ccie.parquet").stat().st_mtime_ns == before[config.paths.kb / "cards_design_ccie.parquet"]
    audit = json.loads((config.paths.raw_ccie / "import_audit.json").read_text(encoding="utf-8"))
    stored = {row["card_id"]: row for row in pq.read_table(config.paths.kb / "cards_design_ccie.parquet").to_pylist()}
    assert all(sample == stored[sample["card_id"]] for sample in audit["sample_cards"])


def test_limit_outputs_cannot_be_confused_with_full_import(config, tmp_path: Path, monkeypatch, synthetic_data):
    from p2c.config import PathsConfig

    graph, metadata = synthetic_data
    config.paths = PathsConfig(
        raw_ccie=tmp_path / "raw", kb=tmp_path / "kb", manifest=tmp_path / "manifest",
        reports=tmp_path / "reports", taxonomy=tmp_path / "specs/taxonomy.yaml",
    )
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/PLAN_v1.md").write_text("Synthetic test specification\n", encoding="utf-8")
    monkeypatch.setattr(ccie, "download_sources", Mock(return_value=[metadata, graph]))
    result = ccie.run_import(config, limit=1)
    assert sum(result["card_counts"].values()) == 1
    report=(config.paths.reports/'T01_ccie_limit1.md').read_text(encoding='utf-8')
    assert '有限运行不检查' in report and '无缺失 PDF' not in report
    assert 'raw/import_audit_limit1.json' in report and str(tmp_path) not in report
    assert not (config.paths.kb / "cards_design_ccie.parquet").exists()
    assert pq.read_table(config.paths.kb / "cards_design_ccie_limit1.parquet").num_rows == 1


@pytest.mark.parametrize("phrase", [
    "A BARTIK instrument", "shift-share instruments", "shift share", "shiftshare",
    "shift–share", "shift‑share", "shift−share", "shift\n share", "shift\u00adshare", "SSIV",
])
def test_ssiv_explicit_keyword_separator_variants(phrase):
    row = synthetic_edge(sources_of_exogenous_variation=phrase)
    assert ccie.design_for(row) == "SSIV"
    assert ccie.ssiv_signal(row)["match_family"] == "explicit_method"


@pytest.mark.parametrize("phrase", [
    "2SLS estimation with an exogenous instrument", "instrumental variable", "exclusion restriction",
    "an isolated enclave", "exposure design", "market share growth", "embartik example",
])
def test_generic_iv_or_exposure_terms_do_not_imply_ssiv(phrase):
    assert ccie.design_for(synthetic_edge(causal_inference_method="iv", sources_of_exogenous_variation=phrase)) == "IV"


def test_share_structure_requires_iv_context_and_exposure_requires_components():
    for phrase in ["industry composition", "share-weighted shocks", "immigrant enclave instrument"]:
        assert ccie.design_for(synthetic_edge(sources_of_exogenous_variation=phrase)) == "DID"
        assert ccie.design_for(synthetic_edge(causal_inference_method="iv", sources_of_exogenous_variation=phrase)) == "SSIV"
    assert ccie.design_for(synthetic_edge(causal_inference_method="iv", sources_of_exogenous_variation="exposure design using baseline shares and national growth")) == "SSIV"
    assert ccie.design_for(synthetic_edge(causal_inference_method="iv", sources_of_exogenous_variation="exposure design using national growth")) == "IV"


def test_resume_rechecks_pdf_availability_and_s3_titles_without_rescanning(config, tmp_path: Path, monkeypatch, synthetic_data):
    import csv
    from p2c.config import PathsConfig

    graph, metadata = synthetic_data
    config.paths = PathsConfig(
        raw_ccie=tmp_path / "raw", kb=tmp_path / "kb", manifest=tmp_path / "manifest",
        reports=tmp_path / "reports", taxonomy=tmp_path / "specs/taxonomy.yaml",
    )
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/PLAN_v1.md").write_text("Synthetic specification\n", encoding="utf-8")
    config.paths.manifest.mkdir()
    draft_path = config.paths.manifest / "s3_applied_seed_draft.csv"
    columns = ["paper_id", "title", "role", "design", "pdf_path", "revisited_by"]
    draft_rows = [{
        "paper_id": "local_synthetic", "title": "Synthetic IV", "role": "applied", "design": "SSIV",
        "pdf_path": "pdfs/synthetic.pdf", "revisited_by": "method2024",
    }]

    def write_draft():
        with draft_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns)
            writer.writeheader()
            writer.writerows(draft_rows)

    write_draft()
    downloader = Mock(return_value=[metadata, graph])
    monkeypatch.setattr(ccie, "download_sources", downloader)
    first = ccie.run_import(config)
    assert first["candidate_counts"] == {"DID": 2}
    assert first["missing_pdfs"] == 1 and first["papers_rows"] == 0
    monkeypatch.setattr(ccie, "collect_papers", Mock(side_effect=AssertionError("cached corpus must not be rescanned")))
    (tmp_path / "pdfs").mkdir()
    (tmp_path / "pdfs/synthetic.pdf").write_bytes(b"%PDF-synthetic")
    second = ccie.run_import(config)
    assert second["missing_pdfs"] == 0 and second["papers_rows"] == 1
    with (config.paths.manifest / "papers_v1.csv").open(encoding="utf-8", newline="") as handle:
        assert list(csv.DictReader(handle))[0]["revisited_by"] == "method2024"
    draft_rows.append({"paper_id": "other_synthetic", "title": "Synthetic event study", "pdf_path": "missing.pdf"})
    write_draft()
    third = ccie.run_import(config)
    assert third["candidate_counts"] == {"DID": 1}
    downloader.assert_called_once()
    outputs = [Path(path) for path in third["outputs"]] + [config.paths.manifest / "papers_v1.csv"]
    before = {path: path.stat().st_mtime_ns for path in outputs}
    assert ccie.run_import(config)["resumed"]
    assert before == {path: path.stat().st_mtime_ns for path in outputs}


def test_rule_version_invalidates_derived_outputs_and_keeps_backup(config, tmp_path: Path, monkeypatch, synthetic_data):
    from p2c.config import PathsConfig

    graph, metadata = synthetic_data
    config.paths = PathsConfig(
        raw_ccie=tmp_path / "raw", kb=tmp_path / "kb", manifest=tmp_path / "manifest",
        reports=tmp_path / "reports", taxonomy=tmp_path / "specs/taxonomy.yaml",
    )
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/PLAN_v1.md").write_text("Synthetic specification\n", encoding="utf-8")
    downloader = Mock(return_value=[metadata, graph])
    monkeypatch.setattr(ccie, "download_sources", downloader)
    ccie.run_import(config)
    path = config.paths.raw_ccie / "import_audit.json"
    audit = json.loads(path.read_text(encoding="utf-8"))
    audit["ssiv_rule_version"] = "old-rules"
    path.write_text(json.dumps(audit), encoding="utf-8")
    assert not ccie.run_import(config)["resumed"]
    assert downloader.call_count == 2
    assert list((config.paths.raw_ccie / "previous_runs").glob("cards_design_ccie.parquet.*.bak"))

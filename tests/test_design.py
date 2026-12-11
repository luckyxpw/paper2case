import json
from pathlib import Path
from unittest.mock import Mock

import pyarrow.parquet as pq
import pytest

from p2c.config import AppConfig, PathsConfig
from p2c.extract import design
from p2c.ingest.candidates import PAPER_COLUMNS, read_csv, replace_csv_if_changed
from p2c.schemas import DesignCard, DesignExtraction


def test_prompt_removes_bibliography_retains_appendices_and_caps_characters():
    pages = [{"page": 1, "text": "Body.\nCitation.", "reference_spans": [[6, 15]]},
             {"page": 2, "text": "Appendix data.", "reference_spans": []}]
    row = {"paper_id": "example2020", "title": "Example", "design": "DID"}
    user, stats = design.build_user_text(row, pages, 100)
    assert "Citation" not in user and "Appendix data" in user and "[Page 2]" in user
    assert not stats["truncated"]
    user, stats = design.build_user_text(row, pages, 8)
    assert stats["input_characters"] == 8 and stats["truncated"]
    assert "INPUT TRUNCATED" in user
    with pytest.raises(ValueError, match="No non-reference text"):
        design.build_user_text(row, [], 100)


def test_ccie_title_and_year_matching_and_self_precedence(design_payload):
    self_card = DesignCard.model_validate(design_payload | {"title": "A precise research paper", "ccie_paper_id": "external-1"})
    external = DesignCard.model_validate(design_payload | {
        "title": "A Precise Research Paper!", "source": "ccie_light", "jel_source": "ccie", "evidence": [],
        "paper_id": "ccie-external-1", "card_id": "D:ccie-external-1", "ccie_paper_id": "external-1",
    })
    assert design.match_ccie(self_card.title, 2023, [external])[0] == "external-1"
    assert design.match_ccie(self_card.title, 2024, [external])[0] is None
    assert design.match_ccie("A completely unrelated topic", 2020, [external])[0] is None
    assert design.merge_design_cards([self_card], [external]) == [self_card]
    alternative = external.model_copy(update={"ccie_paper_id": "external-2", "paper_id": "ccie-external-2", "card_id": "D:ccie-external-2"})
    match, audit = design.match_ccie(self_card.title, 2020, [external, alternative])
    assert match is None and audit["ambiguous"]


def test_design_pipeline_only_extracts_applied_original_and_resumes(tmp_path, monkeypatch, design_payload):
    config = AppConfig(paths=PathsConfig(
        taxonomy=tmp_path / "specs/threat_taxonomy_v1.yaml", manifest=tmp_path / "data/manifest",
        text=tmp_path / "data/text", reports=tmp_path / "reports", prompts=tmp_path / "prompts",
        kb=tmp_path / "kb", llm_cache=tmp_path / "cache/llm",
    ))
    rows = []
    for paper_id, role in [("example2020", "applied"), ("method2020", "method")]:
        rows.append(dict.fromkeys(PAPER_COLUMNS, "") | {"paper_id": paper_id, "role": role, "title": "示例论文", "design": "DID", "year": "2020"})
    replace_csv_if_changed(config.paths.manifest / "papers_v1.csv", PAPER_COLUMNS, rows)
    config.paths.text.mkdir(parents=True)
    (config.paths.text / "example2020.jsonl").write_text(json.dumps({"page": 1, "text": "Exact quote", "reference_spans": []})+"\n", encoding="utf-8")
    config.paths.prompts.mkdir()
    (config.paths.prompts / "design_system.md").write_text("Trusted extraction prompt", encoding="utf-8")
    extracted = DesignExtraction.model_validate({k: v for k, v in design_payload.items() if k in DesignExtraction.model_fields})

    class FakeClient:
        last_request_hash = "mock-request-hash"
        last_cache_hit = False

        def __init__(self, config):
            self.config = config

        def complete(self, **kwargs):
            assert kwargs["stage"] == "design" and kwargs["response_model"] == DesignExtraction
            assert "method2020" not in kwargs["user"]
            config.paths.llm_cache.mkdir(parents=True, exist_ok=True)
            (config.paths.llm_cache / "mock-request-hash.json").write_text(json.dumps({
                "model": "mock-model", "provider": "claude_cli", "created_at": "2026-11-07T00:00:00Z",
                "usage": {"input_tokens": 100, "output_tokens": 50},
            }), encoding="utf-8")
            return extracted

    factory = Mock(side_effect=FakeClient)
    monkeypatch.setattr(design, "LLMClient", factory)
    preview = design.run_design(config, dry_run=True, limit=1)
    assert preview["paper_ids"] == ["example2020"] and not config.paths.kb.exists()
    first = design.run_design(config, limit=1)
    assert first["self_cards"] == 1 and first["failed"] == 0 and first["quality_failed"] == []
    cards = pq.read_table(config.paths.kb / "cards_design_self.parquet").to_pylist()
    assert cards[0]["evidence"][0]["verified"]
    assert cards[0]["extraction_meta"]["model"] == "mock-model"
    modified = (config.paths.kb / "cards_design_self.parquet").stat().st_mtime_ns
    second = design.run_design(config, limit=1)
    assert second["papers"][0]["status"] == "skipped" and factory.call_count == 1
    assert (config.paths.kb / "cards_design_self.parquet").stat().st_mtime_ns == modified
    with pytest.raises(ValueError, match="absent or is not"):
        design.run_design(config, paper_ids=["method2020"], dry_run=True)
    assert len(read_csv(config.paths.manifest / "papers_v1.csv")[1]) == 2
    assert cards[0]["extraction_meta"]["manifest_year"] == 2020
    # A deliberate prompt revision must invalidate the checkpoint, retaining its provenance.
    (config.paths.prompts / "design_system.md").write_text("Revised extraction prompt", encoding="utf-8")
    design.run_design(config, limit=1)
    assert factory.call_count == 2
    assert list((config.paths.llm_cache.parent / "design_backups").glob("*.bak"))



def test_verified_cover_metadata_does_not_leak_pair_expectations():
    row = {"paper_id": "original2000", "title": "Original", "design": "IV",
           "notes": 'Human note | s2_metadata=' + json.dumps({
               "pair_notes": "SECRET_EXPECTED_MOTIF",
               "pdf_metadata": {"year": 2000, "title": "Verified title", "metadata_pages": [1]},
           })}
    user, _ = design.build_user_text(row, [{"page": 3, "text": "Readable body."}], 1000)
    assert "verified_pdf_cover_metadata" in user and "2000" in user
    assert "SECRET_EXPECTED_MOTIF" not in user


def test_low_quality_checkpoint_is_reported_without_rebilling(tmp_path, monkeypatch, design_payload):
    config = AppConfig(paths=PathsConfig(
        manifest=tmp_path / "data/manifest", text=tmp_path / "data/text",
        reports=tmp_path / "reports", kb=tmp_path / "kb", llm_cache=tmp_path / "cache/llm",
    ))
    row = dict.fromkeys(PAPER_COLUMNS, "") | {
        "paper_id": "example2020", "role": "original", "title": "Example", "design": "DID", "year": "2020",
    }
    replace_csv_if_changed(config.paths.manifest / "papers_v1.csv", PAPER_COLUMNS, [row])
    card = DesignCard.model_validate(design_payload)
    monkeypatch.setattr(design, "extract_one", lambda *args: (card, {
        "paper_id": "example2020", "status": "skipped", "evidence_passed": 7, "evidence_total": 9,
    }))
    result = design.run_design(config)
    assert result["failed"] == 0 and result["quality_failed"] == ["example2020"]

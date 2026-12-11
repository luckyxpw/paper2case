import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from p2c.config import project_root
from p2c.schemas import (
    EXPORT_MODELS, CritiqueCard, DesignCard, DesignExtraction, Evidence, ExtractedThreat, MotifId, QuerySpec,
    ThreatCard, ThreatExtraction, export_schemas,
)
from p2c.taxonomy import load_taxonomy


def test_motif_enum_matches_taxonomy_exactly():
    assert {m.value for m in MotifId} == {m.id for m in load_taxonomy().motifs}
    schema = ThreatExtraction.model_json_schema()
    assert set(schema["$defs"]["MotifId"]["enum"]) == {m.value for m in MotifId}
    assert schema["properties"]["threats"]["type"] == "array"


def test_valid_threat_and_empty_extraction(threat_payload):
    response = ThreatExtraction.model_validate({"threats": [threat_payload]})
    assert response.threats[0].motif_id.value == "DID-PT-TREND"
    assert ThreatExtraction.model_validate({"threats": []}).threats == []


@pytest.mark.parametrize("update", [
    {"motif_id": "INVENTED-MOTIF"},
    {"motif_id": "GEN-OTHER"},
    {"motif_id": "GEN-OTHER", "motif_other_label": "  "},
    {"evidence": []},
    {"severity": "critical"},
    {"motif_id": "IV-EXCLUSION"},
])
def test_invalid_threats_rejected(threat_payload, update):
    with pytest.raises(ValidationError):
        ThreatExtraction.model_validate({"threats": [threat_payload | update]})


def test_gen_other_label_and_ssiv_parent_motif(threat_payload):
    payload = threat_payload | {"motif_id": "GEN-OTHER", "motif_other_label": "其他具体机制"}
    assert ThreatExtraction.model_validate({"threats": [payload]}).threats
    payload = threat_payload | {"design": "SSIV", "motif_id": "IV-EXCLUSION"}
    assert ThreatExtraction.model_validate({"threats": [payload]}).threats


@pytest.mark.parametrize("suffix", ["", ":1", ":2"])
def test_threat_card_ids(threat_payload, suffix):
    card = ThreatCard.model_validate(threat_payload | {
        "card_id": "T:example2020:DID-PT-TREND" + suffix,
        "paper_id": "example2020", "agreement": 2 / 3,
        "layer": "identification",
    })
    assert card.agreement == 2 / 3


@pytest.mark.parametrize("update", [
    {"card_id": "T:wrong:DID-PT-TREND"},
    {"card_id": "T:example2020:DID-PT-TREND:0"},
    {"card_id": "T:example2020:DID-PT-TREND:foo"},
    {"agreement": 1.1},
])
def test_threat_card_constraints(threat_payload, update):
    payload = threat_payload | {
        "card_id": "T:example2020:DID-PT-TREND", "paper_id": "example2020", "agreement": 1,
        "layer": "identification",
    }
    with pytest.raises(ValidationError):
        ThreatCard.model_validate(payload | update)


def test_design_and_critique_card_ids(design_payload):
    design = design_payload
    card = DesignCard.model_validate(design)
    assert DesignCard.model_validate_json(card.model_dump_json()) == card
    with pytest.raises(ValidationError, match="card_id"):
        DesignCard.model_validate(design | {"card_id": "D:wrong"})
    critique = {
        "card_id": "C:comment2021", "target_paper_id": "example2020",
        "critique_paper_id": "comment2021", "critique_type": "comment", "venue": "Test",
        "year": 2021, "authors": ["Critic"], "motif_ids": ["DID-PT-TREND"],
        "critique_summary": "示例批评。", "verdict": "disputed",
        "evidence": [{"quote": "Exact comment", "page": 1}],
    }
    assert CritiqueCard.model_validate(critique).reply_paper_id is None
    with pytest.raises(ValidationError, match="card_id"):
        CritiqueCard.model_validate(critique | {"card_id": "C:wrong"})


def test_evidence_preserves_verbatim_quote_and_page_constraints():
    quote = "  We report ‘pre-treatment’\ntrends.  "
    assert Evidence(quote=quote, page=1).quote == quote
    with pytest.raises(ValidationError):
        Evidence(quote="x", page=0)


def test_query_spec_temporal_and_exclusion_fields():
    query = QuerySpec(
        x_concept="policy", y_concept="employment", design="DID", design_subtype="staggered",
        variation_source="policy", unit="county", sample="panel", as_of_year=2020,
        exclude_paper_ids=["example2020"], suspected_motifs=["DID-TWFE-STAGGERED"],
    )
    assert query.as_of_year == 2020
    assert query.exclude_paper_ids == ["example2020"]


def test_schema_export_and_committed_artifacts_match(tmp_path: Path):
    paths = export_schemas(tmp_path)
    assert len(paths) == len(EXPORT_MODELS)
    for model, path in zip(EXPORT_MODELS, paths, strict=True):
        exported = json.loads(path.read_text(encoding="utf-8"))
        assert exported == model.model_json_schema()
        committed = project_root() / "specs/schemas" / path.name
        assert json.loads(committed.read_text(encoding="utf-8")) == exported
    before = {path: path.stat().st_mtime_ns for path in paths}
    assert export_schemas(tmp_path) == paths
    assert before == {path: path.stat().st_mtime_ns for path in paths}


def test_export_limit_and_dry_run_have_no_side_effects(tmp_path: Path):
    target = tmp_path / "uncreated"
    assert len(export_schemas(target, limit=2, dry_run=True)) == 2
    assert not target.exists()
    assert export_schemas(target, limit=0) == []
    assert not target.exists()
    with pytest.raises(ValueError):
        export_schemas(target, limit=-1)


@pytest.mark.parametrize("payload", [
    {"quote": "q", "page": None},
    {"quote": "q"},
    {"quote": "q", "origin": "ccie_snippet", "page": 1},
    {"quote": "q", "origin": "ccie_snippet", "verified": True},
])
def test_invalid_evidence_origin_rules(payload):
    with pytest.raises(ValidationError):
        Evidence.model_validate(payload)


def test_ccie_evidence_is_unverified_and_pageless():
    snippet = Evidence(quote="CCIE claim", origin="ccie_snippet")
    assert snippet.page is None and snippet.verified is False
    assert Evidence(quote="Paper quote", page=1).origin == "paper_text"


@pytest.mark.parametrize("source,evidence,valid", [
    ("self", [], False),
    ("self", [{"quote": "paper", "page": 1}], True),
    ("self", [{"quote": "snippet", "origin": "ccie_snippet"}], False),
    ("ccie_light", [], True),
    ("ccie_light", [{"quote": "snippet", "origin": "ccie_snippet"}], True),
    ("ccie_light", [{"quote": "paper", "page": 1}], False),
])
def test_design_evidence_depends_on_source(design_payload, source, evidence, valid):
    payload = design_payload | {"source": source, "evidence": evidence, "jel_source": "ccie" if source == "ccie_light" else "inferred"}
    if valid:
        assert DesignCard.model_validate(payload).source == source
    else:
        with pytest.raises(ValidationError):
            DesignCard.model_validate(payload)


def test_paper_extraction_and_threats_cannot_use_ccie_snippets(design_payload, threat_payload):
    extraction = {k: v for k, v in design_payload.items() if k in DesignExtraction.model_fields}
    snippet = [{"quote": "CCIE claim", "origin": "ccie_snippet"}]
    with pytest.raises(ValidationError):
        DesignExtraction.model_validate(extraction | {"evidence": snippet})
    with pytest.raises(ValidationError):
        ThreatExtraction.model_validate({"threats": [threat_payload | {"evidence": snippet}]})


@pytest.mark.parametrize("layer", [None, "estimation", "inference", "unknown", "invalid"])
def test_threat_card_layer_is_required_and_matches_taxonomy(threat_payload, layer):
    payload = threat_payload | {
        "card_id": "T:example2020:DID-PT-TREND", "paper_id": "example2020", "agreement": 1,
    }
    if layer is not None:
        payload["layer"] = layer
    with pytest.raises(ValidationError):
        ThreatCard.model_validate(payload)


def test_all_taxonomy_layers_can_be_stored_but_not_generated(threat_payload):
    for motif in load_taxonomy().motifs:
        payload = threat_payload | {"motif_id": motif.id, "design": "DID" if motif.design == "ANY" else motif.design}
        if motif.id == "GEN-OTHER":
            payload["motif_other_label"] = "Explicit unclassified mechanism"
        extracted = ExtractedThreat.model_validate(payload)
        assert "layer" not in extracted.model_dump()
        card = ThreatCard.model_validate(payload | {
            "card_id": f"T:example2020:{motif.id}", "paper_id": "example2020",
            "agreement": 1, "layer": motif.layer,
        })
        assert card.layer == motif.layer
    assert "layer" in ThreatCard.model_json_schema()["required"]
    assert "layer" not in ExtractedThreat.model_json_schema()["properties"]
    with pytest.raises(ValidationError):
        ExtractedThreat.model_validate(threat_payload | {"layer": "identification"})

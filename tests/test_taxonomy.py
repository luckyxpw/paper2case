from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from p2c.taxonomy import Taxonomy, layer_of, load_taxonomy, motifs_for


def test_load_real_taxonomy_and_fields():
    taxonomy = load_taxonomy()
    assert taxonomy.version == 3
    assert len(taxonomy.motifs) == 42
    assert len({m.id for m in taxonomy.motifs}) == len(taxonomy.motifs)
    assert all(m.mechanism and m.name_zh and m.name_en for m in taxonomy.motifs)


@pytest.mark.parametrize("design", ["DID", "IV", "SSIV"])
def test_design_facets_and_shared_fallback(design):
    selected = motifs_for(design)
    assert "GEN-OTHER" in {m.id for m in selected}
    expected = {design, "ANY"} | ({"IV"} if design == "SSIV" else set())
    assert {m.design for m in selected} == expected


def test_ssiv_inherits_all_iv_motifs():
    iv = {m.id for m in motifs_for("IV")}
    ssiv = {m.id for m in motifs_for("SSIV")}
    assert iv < ssiv
    assert not any(m.id.startswith("DID-") for m in motifs_for("SSIV"))


def test_duplicate_ids_rejected():
    payload = load_taxonomy().model_dump()
    payload["motifs"].append(payload["motifs"][0].copy())
    with pytest.raises(ValidationError, match="unique"):
        Taxonomy.model_validate(payload)


def test_invalid_design_rejected_by_yaml_loader(tmp_path: Path):
    payload = load_taxonomy().model_dump()
    payload["motifs"][0]["design"] = "RDD"
    path = tmp_path / "invalid.yaml"
    path.write_text(yaml.safe_dump(payload, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ValidationError):
        load_taxonomy(path)


def test_unsupported_query_design_rejected():
    with pytest.raises(ValueError, match="Unsupported design"):
        motifs_for("RDD")


@pytest.mark.parametrize("layer", [None, "invalid", "unknown"])
def test_regular_motif_requires_known_layer(layer):
    payload = load_taxonomy().model_dump()
    if layer is None:
        payload["motifs"][0].pop("layer")
    else:
        payload["motifs"][0]["layer"] = layer
    with pytest.raises(ValidationError):
        Taxonomy.model_validate(payload)


@pytest.mark.parametrize("layer", ["estimation", "inference", "identification"])
def test_gen_other_requires_unknown_layer(layer):
    payload = load_taxonomy().model_dump()
    next(m for m in payload["motifs"] if m["id"] == "GEN-OTHER")["layer"] = layer
    with pytest.raises(ValidationError, match="GEN-OTHER"):
        Taxonomy.model_validate(payload)


def test_layer_lookup_matches_all_motifs_and_rejects_unknown_id():
    taxonomy = load_taxonomy()
    for motif in taxonomy.motifs:
        assert taxonomy.layer_of(motif.id) == layer_of(motif.id) == motif.layer
    assert layer_of("GEN-OTHER") == "unknown"
    with pytest.raises(KeyError, match="Unknown motif"):
        layer_of("NOT-A-MOTIF")


@pytest.mark.parametrize("design", ["DID", "IV", "SSIV"])
def test_v3_cross_design_motifs_and_retired_ids(design):
    ids = {m.id for m in motifs_for(design)}
    assert {"ANY-SPILLOVER", "ANY-BAD-CONTROLS", "ANY-DATA-ERROR",
            "ANY-MISSING-INTERCEPT", "ANY-SAMPLE-SELECTION", "ANY-DYNAMICS"} <= ids
    assert not {"DID-SPILLOVER", "DID-BAD-CONTROLS", "IV-DATA-ERROR"} & ids
    if design in {"IV", "SSIV"}:
        assert {"IV-INSTRUMENT-SPEC", "IV-MECHANICAL"} <= ids


def test_diagnostics_do_not_reference_retired_taxonomy_ids():
    path = Path(__file__).resolve().parents[1] / "specs/diagnostics_v1.yaml"
    diagnostics = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert not {"DID-SPILLOVER", "DID-BAD-CONTROLS", "IV-DATA-ERROR"} & set(
        motif for item in diagnostics["diagnostics"] for motif in item.get("motifs", [])
    )

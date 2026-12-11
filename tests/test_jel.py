import pytest
from pydantic import ValidationError

from p2c.jel import valid_jel_codes
from p2c.schemas import DesignCard, DesignExtraction


@pytest.mark.parametrize("update", [
    {"x_jel": []}, {"y_jel": []}, {"x_jel": ["Z99"]},
    {"x_jel": ["J1"]}, {"x_jel": ["J12", "J12"]},
    {"y_jel": ["J11", "J12", "J13", "J14"]},
    {"jel_source": "ccie"}, {"design_subtype": "first_difference;unknown"},
    {"design_subtype": "unknown"},
])
def test_self_jel_and_subtypes_are_validated(design_payload, update):
    with pytest.raises(ValidationError):
        DesignCard.model_validate(design_payload | update)


def test_jel_source_and_multiple_subtypes(design_payload):
    card = DesignCard.model_validate(design_payload | {
        "design_subtype": "first_difference; non_binary_treatment; on_off_treatment",
        "jel_source": "paper",
    })
    assert card.design_subtype.startswith("first_difference; ")
    assert {"C23", "C26", "J12"}.issubset(valid_jel_codes())
    external = DesignCard.model_validate(design_payload | {
        "source": "ccie_light", "jel_source": "ccie", "x_jel": [], "y_jel": [], "evidence": [],
    })
    assert external.jel_source == "ccie"


def test_discontinuous_quotes_rejected(design_payload):
    payload = {k: v for k, v in design_payload.items() if k in DesignExtraction.model_fields}
    with pytest.raises(ValidationError, match="contiguous"):
        DesignExtraction.model_validate(payload | {"evidence": [{"quote": "Words... more words", "page": 1}]})


def test_invalid_jel_is_retried_by_the_single_llm_gateway(config, design_payload):
    import json
    from unittest.mock import Mock
    from p2c.llm import LLMClient, ProviderResponse, TokenUsage

    payload = {k: v for k, v in design_payload.items() if k in DesignExtraction.model_fields}
    provider = Mock()
    provider.generate.side_effect = [
        ProviderResponse(json.dumps(payload | {"x_jel": ["Z99"]}), TokenUsage(10, 5)),
        ProviderResponse(json.dumps(payload), TokenUsage(10, 5)),
    ]
    result = LLMClient(config, provider=provider).complete(
        system="Extract design", user="Paper", response_model=DesignExtraction, stage="design",
    )
    assert result.x_jel == ["J12"] and provider.generate.call_count == 2
    events = [json.loads(line) for line in (config.paths.llm_cache / "usage.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [event["success"] for event in events] == [False, True]



def test_registry_generator_keeps_only_distinct_three_character_codes():
    from p2c.jel import registry_from_aea_xml

    raw = b"<root><code>C</code><code>C2</code><code>C23</code><code>C23</code><code>J12</code></root>"
    registry = registry_from_aea_xml(raw, retrieved_on="2026-11-12")
    assert registry["codes"] == ["C23", "J12"]
    assert len(registry["source_sha256"]) == 64
    with pytest.raises(ValueError, match="no three-character"):
        registry_from_aea_xml(b"<root/>", retrieved_on="2026-11-12")

import hashlib
import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from pydantic import BaseModel, ConfigDict, Field

from p2c.llm import (
    AnthropicProvider, LLMCacheError, LLMClient, LLMError, OpenAIProvider,
    ProviderResponse, TokenUsage, cache_key, make_provider, structured_schema,
)
from p2c.schemas import ThreatExtraction


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    answer: str = Field(min_length=1)


def successful(text='{"answer":"示例"}'):
    return ProviderResponse(text=text, usage=TokenUsage(input_tokens=20, output_tokens=5))


def usage_events(config):
    return [json.loads(line) for line in (config.paths.llm_cache / "usage.jsonl").read_text(
        encoding="utf-8",
    ).splitlines()]


def complete(client, **kwargs):
    return client.complete(system="system", user="user", response_model=Answer, **kwargs)


def test_cache_key_matches_spec_and_canonical_schema():
    schema = {"type": "object", "properties": {}}
    encoded = json.dumps(schema, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    assert cache_key("m", "s", "u", schema) == hashlib.sha256(
        ("msu" + encoded).encode("utf-8"),
    ).hexdigest()
    assert cache_key("m", "s", "u", schema) == cache_key("m", "s", "u", dict(reversed(list(schema.items()))))


@pytest.mark.parametrize('error', ['CLITimeout', 'CLIRateLimit', 'CLIProcessError', 'CLIOutputError'])
def test_batch_stop_policy_does_not_repeat_provider_failures(config, error):
    provider=Mock()
    provider.generate.return_value=ProviderResponse('',TokenUsage(),error=error)
    with pytest.raises(LLMError,match='after 1 attempts'):
        complete(LLMClient(config,provider=provider),retry_provider_errors=False)
    assert provider.generate.call_count==1
    assert len(usage_events(config))==1


def test_batch_stop_policy_still_allows_schema_correction(config):
    provider=Mock()
    provider.generate.side_effect=[successful('bad'),successful()]
    assert complete(LLMClient(config,provider=provider),retry_provider_errors=False).answer=='示例'
    assert provider.generate.call_count==2


def test_cache_hit_survives_new_client_and_logs_only_paid_call(config):
    provider = Mock()
    provider.generate.return_value = successful()
    first = complete(LLMClient(config, provider=provider))
    assert first.answer == "示例"
    # No provider or environment key is available for this fresh process-like client.
    assert complete(LLMClient(config)) == first
    assert provider.generate.call_count == 1
    events = usage_events(config)
    assert len(events) == 1
    assert events[0]["input_tokens"] == 20 and events[0]["output_tokens"] == 5
    assert events[0]["success"] is True
    assert len(list(config.paths.llm_cache.glob("*.json"))) == 1
    assert not list(config.paths.llm_cache.glob("*.tmp"))


@pytest.mark.parametrize("changed", ["model", "provider", "temperature", "max_tokens", "run_id", "system", "user", "schema"])
def test_cache_separates_request_inputs(config, changed):
    provider = Mock()
    provider.generate.return_value = successful()
    complete(LLMClient(config, provider=provider))
    kwargs = {"system": "system", "user": "user", "response_model": Answer}
    if changed == "run_id":
        kwargs["run_id"] = 1
    elif changed in {"system", "user"}:
        kwargs[changed] = "different"
    elif changed == "schema":
        class OtherAnswer(Answer):
            additional: str | None = None
        kwargs["response_model"] = OtherAnswer
    elif changed in {"temperature", "max_tokens"}:
        setattr(config.llm.stages.design, changed, {"temperature": 0.5, "max_tokens": 100}[changed])
    else:
        setattr(config.llm, changed, {
            "model": "another-mock", "provider": "anthropic", "temperature": 0.5,
            "max_tokens": 100,
        }[changed])
    LLMClient(config, provider=provider).complete(**kwargs)
    assert provider.generate.call_count == 2


@pytest.mark.parametrize("bad_response", [
    ProviderResponse("not json", TokenUsage(10, 2)),
    ProviderResponse('{"answer":123}', TokenUsage(10, 2)),
    ProviderResponse('{"answer":""}', TokenUsage(10, 2)),
    ProviderResponse('{"answer":"x","extra":"y"}', TokenUsage(10, 2)),
    ProviderResponse('{"answer":"ok"}', TokenUsage(10, 2), error="truncated"),
])
def test_validation_and_incomplete_output_retry_and_accounting(config, bad_response):
    provider = Mock()
    provider.generate.side_effect = [bad_response, successful()]
    assert complete(LLMClient(config, provider=provider)).answer == "示例"
    assert provider.generate.call_count == 2
    events = usage_events(config)
    assert [event["success"] for event in events] == [False, True]
    assert [event["input_tokens"] for event in events] == [10, 20]
    assert len({event["request_hash"] for event in events}) == 1


def test_success_on_second_retry_and_hard_stop_after_three_attempts(config):
    provider = Mock()
    provider.generate.side_effect = [successful("bad"), successful("bad"), successful()]
    assert complete(LLMClient(config, provider=provider)).answer == "示例"
    assert provider.generate.call_count == 3
    other = config.model_copy(deep=True)
    other.paths.llm_cache = config.paths.llm_cache.parent / "failed"
    provider = Mock()
    provider.generate.return_value = successful("bad")
    with pytest.raises(LLMError, match="after 3 attempts"):
        complete(LLMClient(other, provider=provider))
    assert provider.generate.call_count == 3
    assert len(usage_events(other)) == 3
    assert not list(other.paths.llm_cache.glob("*.json"))


def test_provider_exceptions_are_bounded_and_never_log_secret_strings(config):
    provider = Mock()
    provider.generate.side_effect = RuntimeError("SECRET-API-KEY must not appear in files")
    with pytest.raises(LLMError) as error:
        complete(LLMClient(config, provider=provider))
    assert provider.generate.call_count == 3
    assert "SECRET-API-KEY" not in str(error.value)
    log = (config.paths.llm_cache / "usage.jsonl").read_text(encoding="utf-8")
    assert "SECRET-API-KEY" not in log
    assert all(event["input_tokens"] is None for event in usage_events(config))


def test_cache_revalidates_and_does_not_silently_rebill(config):
    provider = Mock()
    provider.generate.return_value = successful()
    complete(LLMClient(config, provider=provider))
    path = next(config.paths.llm_cache.glob("*.json"))
    record = json.loads(path.read_text(encoding="utf-8"))
    record["response"] = {"answer": 12}
    path.write_text(json.dumps(record), encoding="utf-8")
    with pytest.raises(LLMCacheError):
        complete(LLMClient(config, provider=provider))
    assert provider.generate.call_count == 1
    path.write_text("{invalid", encoding="utf-8")
    with pytest.raises(LLMCacheError):
        complete(LLMClient(config, provider=provider))
    assert provider.generate.call_count == 1


def test_real_threat_response_validates_taxonomy_constraints(config, threat_payload):
    provider = Mock()
    invalid = threat_payload | {"motif_id": "GEN-OTHER"}
    provider.generate.side_effect = [
        successful(json.dumps({"threats": [invalid]})),
        successful(json.dumps({"threats": [threat_payload]})),
    ]
    response = LLMClient(config, provider=provider).complete(
        system="extract explicit threats", user="mock paper", response_model=ThreatExtraction,
    )
    assert response.threats[0].motif_id.value == "DID-PT-TREND"
    assert provider.generate.call_count == 2


def test_schema_normalization_preserves_enum_and_original_constraints():
    original = ThreatExtraction.model_json_schema()
    before = json.dumps(original, sort_keys=True)
    result = structured_schema(original)
    assert result["$defs"]["MotifId"]["enum"] == original["$defs"]["MotifId"]["enum"]
    evidence = result["$defs"]["Evidence"]
    assert evidence["additionalProperties"] is False
    assert set(evidence["required"]) == set(evidence["properties"])
    page_integer = next(branch for branch in evidence["properties"]["page"]["anyOf"] if branch["type"] == "integer")
    assert "minimum" not in page_integer
    assert "minimum" in page_integer["description"]
    assert json.dumps(original, sort_keys=True) == before


def test_schema_normalization_handles_fields_named_like_schema_keywords():
    class Keywords(BaseModel):
        title: str
        format: str
        default: str
    result = structured_schema(Keywords.model_json_schema())
    assert set(result["properties"]) == {"title", "format", "default"}
    assert set(result["required"]) == set(result["properties"])


@pytest.mark.parametrize("provider,env_name,module_name,class_name", [
    ("openai", "OPENAI_API_KEY", "openai", "OpenAI"),
    ("anthropic", "ANTHROPIC_API_KEY", "anthropic", "Anthropic"),
])
def test_sdk_creation_uses_env_and_disables_internal_retries(
    config, monkeypatch, provider, env_name, module_name, class_name,
):
    import importlib

    config.llm.provider = provider
    with pytest.raises(ValueError, match=env_name):
        make_provider(config.llm)
    constructor = Mock()
    monkeypatch.setattr(importlib.import_module(module_name), class_name, constructor)
    monkeypatch.setenv(env_name, "unit-test-key")
    make_provider(config.llm)
    constructor.assert_called_once_with(
        api_key="unit-test-key", max_retries=0, timeout=config.llm.timeout_seconds,
    )


def test_unconfigured_model_fails_before_any_call(config):
    config.llm.model = ""
    provider = Mock()
    with pytest.raises(ValueError, match="llm.model"):
        complete(LLMClient(config, provider=provider))
    provider.generate.assert_not_called()
    assert not config.paths.llm_cache.exists()


@pytest.mark.parametrize("provider_name", ["openai", "anthropic"])
def test_provider_transport_schema_and_usage(config, provider_name):
    client = Mock()
    if provider_name == "openai":
        provider = OpenAIProvider(client)
        client.responses.create.return_value = SimpleNamespace(
            output_text='{"answer":"ok"}', status="completed",
            usage=SimpleNamespace(input_tokens=40, output_tokens=4,
                                  input_tokens_details=SimpleNamespace(cached_tokens=5)),
        )
        method = client.responses.create
    else:
        provider = AnthropicProvider(client)
        client.messages.create.return_value = SimpleNamespace(
            content=[SimpleNamespace(type="text", text='{"answer":"ok"}')],
            stop_reason="end_turn", usage=SimpleNamespace(
                input_tokens=40, output_tokens=4, cache_read_input_tokens=5,
                cache_creation_input_tokens=7,
            ),
        )
        method = client.messages.create
    config.llm.temperature = None
    schema = structured_schema(Answer.model_json_schema())
    response = provider.generate(
        settings=config.llm, system="s", user="u", schema=schema, schema_name="Answer",
    )
    args = method.call_args.kwargs
    assert args["model"] == config.llm.model
    assert "temperature" not in args
    schema_arg = args["text"]["format"] if provider_name == "openai" else args["output_config"]["format"]
    assert schema_arg["type"] == "json_schema" and schema_arg["schema"] == schema
    if provider_name == "openai":
        assert schema_arg["strict"] is True
    assert response.error is None
    assert response.usage.input_tokens == 40 and response.usage.output_tokens == 4
    assert response.usage.cache_read_input_tokens == 5


def test_provider_refusals_and_truncation_keep_usage(config):
    sdk = Mock()
    sdk.responses.create.return_value = SimpleNamespace(
        output_text="", status="completed", usage=SimpleNamespace(input_tokens=10, output_tokens=2),
    )
    response = OpenAIProvider(sdk).generate(
        settings=config.llm, system="s", user="u", schema={}, schema_name="Answer",
    )
    assert response.error and response.usage.input_tokens == 10
    sdk.messages.create.return_value = SimpleNamespace(
        content=[SimpleNamespace(type="text", text='{"answer":"partial"}')],
        stop_reason="max_tokens", usage=SimpleNamespace(input_tokens=10, output_tokens=20),
    )
    response = AnthropicProvider(sdk).generate(
        settings=config.llm, system="s", user="u", schema={}, schema_name="Answer",
    )
    assert response.error and response.usage.output_tokens == 20


@pytest.mark.parametrize("provider_name", ["openai", "anthropic"])
def test_stage_temperature_null_omitted_from_sdk_request(config, provider_name):
    sdk = Mock()
    if provider_name == "openai":
        sdk.responses.create.return_value = SimpleNamespace(
            output_text='{"answer":"ok"}', status="completed", usage=None,
        )
        provider = OpenAIProvider(sdk)
        method = sdk.responses.create
    else:
        sdk.messages.create.return_value = SimpleNamespace(
            content=[SimpleNamespace(type="text", text='{"answer":"ok"}')],
            stop_reason="end_turn", usage=None,
        )
        provider = AnthropicProvider(sdk)
        method = sdk.messages.create
    config.llm.stages.threats.temperature = None
    complete(LLMClient(config, provider=provider), stage="threats")
    assert "temperature" not in method.call_args.kwargs
    token_field = "max_output_tokens" if provider_name == "openai" else "max_tokens"
    assert method.call_args.kwargs[token_field] == 16000


def test_stage_sampling_and_cache_namespace(config):
    provider = Mock()
    provider.generate.return_value = successful()
    client = LLMClient(config, provider=provider)
    complete(client, stage="threats")
    call = provider.generate.call_args.kwargs
    assert call["settings"].temperature == 0.7
    assert call["settings"].max_tokens == 16000
    assert '"stage":"threats"' in call["system"]
    complete(client, stage="design")
    complete(client, stage="critique")
    complete(client, stage="threats")
    assert provider.generate.call_count == 3
    assert {event["stage"] for event in usage_events(config)} == {"design", "threats", "critique"}

"""DeepSeek strict transport and gateway integration; all clients are fake."""

import hashlib
import json
from types import SimpleNamespace as NS
from unittest.mock import Mock

import httpx
import pytest
from openai import RateLimitError
from pydantic import BaseModel, ConfigDict, Field

from p2c.llm import (
    AnthropicProvider, DeepSeekProvider, LLMClient, LLMError, OpenAIProvider,
    ProviderResponse, TokenUsage, deepseek_schema, make_provider, structured_schema,
)
from p2c.schemas import CritiqueExtraction, DesignExtraction, ThreatExtraction


SENTINEL = "sk-test-SENTINEL"
SCHEMA_BASELINES = {
    "DesignExtraction": "69d9263c216f36b8d0f3dbc4ed65e785ca86b28de751181bca6803f0a0d0aed5",
    "ThreatExtraction": "6c0796181247a1a84fc682bd7244b496d44fed30a7590a5ee161f3f4c0745352",
    "CritiqueExtraction": "c0ee3d45eb23fadf96ca42edb6bbb12ef3656230d315a1754a7935b9f5658a34",
}


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    answer: str = Field(min_length=1)


def reply(arguments='{"answer":"ok"}', *, finish="tool_calls", calls=True,
          name="Answer", usage=True):
    return NS(choices=[NS(finish_reason=finish, message=NS(tool_calls=[
        NS(type="function", function=NS(name=name, arguments=arguments))
    ] if calls else None))], usage=NS(prompt_tokens=24, completion_tokens=7,
        prompt_cache_hit_tokens=8, completion_tokens_details=NS(reasoning_tokens=3)) if usage else None)


@pytest.fixture
def setup(config, monkeypatch):
    config.llm.provider = "deepseek"
    monkeypatch.setenv("DEEPSEEK_API_KEY", SENTINEL)
    sdk = Mock()
    constructor = Mock(return_value=sdk)
    monkeypatch.setattr("openai.OpenAI", constructor)
    sdk.chat.completions.create.return_value = reply()
    return config, sdk, constructor


def complete(client):
    return client.complete(system="extract", user="test text", response_model=Answer)


def events(config):
    return [json.loads(line) for line in (config.paths.llm_cache/"usage.jsonl").read_text(encoding="utf-8").splitlines()]


def test_strict_call_uses_env_model_and_accounts_usage_without_key_persistence(setup, tmp_path):
    config, sdk, constructor = setup
    client = LLMClient(config)
    assert complete(client).answer == "ok"
    assert complete(LLMClient(config)).answer == "ok"
    constructor.assert_called_once_with(api_key=SENTINEL, base_url=config.llm.base_url,
        max_retries=0, timeout=config.llm.timeout_seconds)
    request = sdk.chat.completions.create.call_args.kwargs
    assert request["model"] == config.llm.model
    assert request["extra_body"] == {"thinking":{"type":"disabled"}}
    assert request["tools"] == [{"type":"function", "function":{
        "name":"Answer", "strict":True,
        "parameters":deepseek_schema(structured_schema(Answer.model_json_schema()))}}]
    assert request["tool_choice"] == {"type":"function", "function":{"name":"Answer"}}
    assert request["max_tokens"] == 8192 and request["temperature"] == 0
    assert sdk.chat.completions.create.call_count == 1
    event = events(config)[0]
    assert {key:event[key] for key in ("input_tokens","output_tokens","cache_read_input_tokens","reasoning_tokens")} == {
        "input_tokens":24,"output_tokens":7,"cache_read_input_tokens":8,"reasoning_tokens":3}
    assert event["provider"] == "deepseek" and event["success"]
    report = tmp_path/"report.json"
    report.write_text(json.dumps(event), encoding="utf-8")
    for path in tmp_path.rglob("*"):
        if path.is_file():
            assert SENTINEL.encode() not in path.read_bytes()
    assert SENTINEL not in json.dumps(request)


@pytest.mark.parametrize("bad", [
    reply(calls=False), reply(arguments=" \n\t"), reply(arguments=""),
    reply(finish="length"), reply(finish="content_filter"),
    reply(finish="insufficient_system_resource"), reply(finish="aborted"),
    reply(name="wrong_function"),
])
def test_invalid_provider_output_retries_same_request_and_keeps_usage(setup, bad):
    config, sdk, _ = setup
    sdk.chat.completions.create.side_effect = [bad, reply()]
    assert complete(LLMClient(config)).answer == "ok"
    assert sdk.chat.completions.create.call_count == 2
    log = events(config)
    assert [row["success"] for row in log] == [False,True]
    assert log[0]["error_type"] == "DeepSeekOutputError"
    assert log[0]["input_tokens"] == 24 and log[0]["output_tokens"] == 7
    assert len({row["request_hash"] for row in log}) == 1


@pytest.mark.parametrize("bad", ['{"answer":3}', '{"answer":""}', 'invalid JSON'])
def test_local_pydantic_validation_retries(setup, bad):
    config, sdk, _ = setup
    sdk.chat.completions.create.side_effect = [reply(bad), reply()]
    assert complete(LLMClient(config)).answer == "ok"
    assert [row["error_type"] for row in events(config)] == ["ValidationError",None]


def test_429_reuses_gateway_backoff_and_three_attempt_bound(setup, monkeypatch):
    config, sdk, _ = setup
    error = RateLimitError("quota " + SENTINEL,
        response=httpx.Response(429,request=httpx.Request("POST","https://api.deepseek.com/beta/chat/completions")),
        body=None)
    sdk.chat.completions.create.side_effect = error
    sleep = Mock()
    monkeypatch.setattr("p2c.llm.time.sleep", sleep)
    with pytest.raises(LLMError, match="after 3 attempts") as caught:
        complete(LLMClient(config))
    assert sdk.chat.completions.create.call_count == 3
    assert [call.args[0] for call in sleep.call_args_list] == [1,2]
    assert len(events(config)) == 3
    assert all(row["error_type"] == "DeepSeekRateLimit" for row in events(config))
    assert SENTINEL not in str(caught.value)
    assert all(SENTINEL.encode() not in p.read_bytes() for p in config.paths.llm_cache.rglob("*") if p.is_file())


def test_missing_key_never_uses_another_provider_key(config, monkeypatch):
    config.llm.provider = "deepseek"
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", SENTINEL)
    with pytest.raises(ValueError, match="DEEPSEEK_API_KEY") as caught:
        complete(LLMClient(config))
    assert SENTINEL not in str(caught.value)
    assert not config.paths.llm_cache.exists()


def test_model_still_required_and_incompatible_thinking_fails_before_network(setup):
    config, sdk, constructor = setup
    config.llm.model = ""
    with pytest.raises(ValueError, match="llm.model"):
        complete(LLMClient(config))
    config.llm.model = "test-model"
    config.llm.thinking = True
    with pytest.raises(ValueError, match="llm.thinking=false"):
        make_provider(config.llm)
    constructor.assert_not_called()
    sdk.chat.completions.create.assert_not_called()


def test_threat_sampling_and_missing_usage_fields(setup):
    config, sdk, _ = setup
    sdk.chat.completions.create.return_value = reply(usage=False)
    LLMClient(config).complete(system="s", user="u", response_model=Answer, stage="threats")
    request = sdk.chat.completions.create.call_args.kwargs
    assert request["temperature"] == 0.7 and request["max_tokens"] == 16000
    assert events(config)[0]["cache_read_input_tokens"] == 0
    assert "reasoning_tokens" not in events(config)[0]


def test_thinking_and_base_url_have_distinct_cache_namespaces(setup):
    config, _, _ = setup
    # Injected provider tests cache identity independently of API capabilities.
    provider = Mock()
    provider.generate.return_value = ProviderResponse('{"answer":"ok"}',TokenUsage())
    hashes = []
    for thinking, base_url in [(False,config.llm.base_url),(True,config.llm.base_url),
                               (False,"https://api.deepseek.com/beta/")]:
        config.llm.thinking = thinking
        config.llm.base_url = base_url
        client = LLMClient(config,provider=provider)
        complete(client)
        hashes.append(client.last_request_hash)
        effective = provider.generate.call_args.kwargs["system"]
        metadata = json.loads(effective.split("Paper2Case request metadata:\n",1)[1])
        assert metadata["thinking"] is thinking and metadata["base_url"] == base_url
    assert len(set(hashes)) == 3


def walk_schema(schema):
    yield schema
    for key, value in schema.items():
        if key == "properties":
            for child in value.values():
                yield from walk_schema(child)
        elif isinstance(value,dict):
            yield from walk_schema(value)
        elif isinstance(value,list):
            for child in value:
                if isinstance(child,dict):
                    yield from walk_schema(child)


@pytest.mark.parametrize("model", [DesignExtraction,ThreatExtraction,CritiqueExtraction])
def test_real_deepseek_schemas_are_expanded_strict_and_do_not_mutate_input(model):
    original = structured_schema(model.model_json_schema())
    before = json.dumps(original,sort_keys=True)
    converted = deepseek_schema(original)
    for node in walk_schema(converted):
        assert not {"$ref","$defs","minItems","maxItems","minLength","maxLength"} & node.keys()
        if node.get("type") == "object":
            assert node["additionalProperties"] is False
            assert set(node["required"]) == set(node.get("properties",{}))
    assert json.dumps(original,sort_keys=True) == before
    if model is ThreatExtraction:
        assert converted["properties"]["threats"]["items"]["properties"]["motif_id"]["enum"] == original["$defs"]["MotifId"]["enum"]


def test_schema_adapter_preserves_property_names_bounds_and_ref_descriptions():
    converted = deepseek_schema({"type":"object","properties":{
        "minItems":{"$ref":"#/$defs/bounded","description":"field"},
        "$ref":{"type":"array","minItems":1,"items":{"type":"string"}}},
        "$defs":{"bounded":{"type":"string","minLength":1,"description":"base"}}})
    assert set(converted["properties"]) == {"minItems","$ref"}
    desc = converted["properties"]["minItems"]["description"]
    assert "base" in desc and "field" in desc and '"minLength": 1' in desc
    assert '"minItems": 1' in converted["properties"]["$ref"]["description"]


@pytest.mark.parametrize("schema", [
    {"$ref":"#/$defs/node","$defs":{"node":{"type":"object","properties":{"child":{"$ref":"#/$defs/node"}}}}},
    {"$ref":"https://example.com/schema"}, {"$ref":"#/$defs/missing"},
])
def test_recursive_external_and_unresolved_references_are_rejected(schema):
    with pytest.raises(ValueError):
        deepseek_schema(schema)


@pytest.mark.parametrize("provider_type", [OpenAIProvider,AnthropicProvider])
@pytest.mark.parametrize("model", [DesignExtraction,ThreatExtraction,CritiqueExtraction])
def test_existing_provider_transport_bytes_match_prechange_baselines(config, provider_type, model):
    sdk = Mock()
    if provider_type is OpenAIProvider:
        method = sdk.responses.create
        method.return_value = NS(output_text="{}", status="completed",usage=None)
    else:
        method = sdk.messages.create
        method.return_value = NS(content=[],stop_reason="end_turn",usage=None)
    provider_type(sdk).generate(settings=config.llm,system="s",user="u",
        schema=structured_schema(model.model_json_schema()),schema_name=model.__name__)
    kwargs = method.call_args.kwargs
    schema = kwargs["text"]["format"]["schema"] if provider_type is OpenAIProvider else kwargs["output_config"]["format"]["schema"]
    encoded = json.dumps(schema,ensure_ascii=False,sort_keys=True,separators=(",",":"))
    assert hashlib.sha256(encoded.encode("utf-8")).hexdigest() == SCHEMA_BASELINES[model.__name__]


@pytest.mark.parametrize("provider_name", ["openai","anthropic"])
def test_new_deepseek_settings_do_not_change_existing_api_cache_keys(config, provider_name):
    config.llm.provider = provider_name
    provider = Mock()
    provider.generate.return_value = ProviderResponse('{"answer":"ok"}',TokenUsage())
    first = LLMClient(config,provider=provider)
    complete(first)
    config.llm.thinking = True
    config.llm.base_url = "https://example.com/unused"
    second = LLMClient(config,provider=provider)
    complete(second)
    assert first.last_request_hash == second.last_request_hash
    assert second.last_cache_hit and provider.generate.call_count == 1

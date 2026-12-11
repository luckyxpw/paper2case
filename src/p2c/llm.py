"""Only gateway for model calls: schemas, bounded retries, cache and accounting."""

import hashlib
import json
import os
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol, TypeVar
from uuid import uuid4

from pydantic import BaseModel, ValidationError

from p2c.config import AppConfig, LLMConfig, Stage

ResponseModel = TypeVar("ResponseModel", bound=BaseModel)
MAX_RETRIES = 2


class LLMError(RuntimeError):
    """All three attempts failed; inspect usage.jsonl for attempt metadata."""


class LLMCacheError(RuntimeError):
    """A cache entry is invalid; stop instead of silently paying for it again."""


@dataclass(frozen=True)
class TokenUsage:
    input_tokens: int | None = None
    output_tokens: int | None = None
    cache_read_input_tokens: int | None = 0
    cache_creation_input_tokens: int | None = 0


@dataclass(frozen=True)
class ProviderResponse:
    text: str
    usage: TokenUsage
    error: str | None = None
    metadata: dict[str, Any] | None = None
    raw_output: str | None = None
    rate_limited: bool = False


class Provider(Protocol):
    def generate(
        self, *, settings: LLMConfig, system: str, user: str,
        schema: dict[str, Any], schema_name: str,
    ) -> ProviderResponse: ...


def structured_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Normalize the transport schema to the common strict-output subset.

    All object properties are required (nullable values still allow null).
    Constraints not supported by both providers move into descriptions; the
    original Pydantic model enforces them locally on every response/cache hit.
    """
    unsupported = {
        "minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum",
        "multipleOf", "minLength", "maxLength", "pattern", "format",
        "minItems", "maxItems", "uniqueItems",
    }

    def walk(node: Any) -> Any:
        if isinstance(node, list):
            return [walk(item) for item in node]
        if not isinstance(node, dict):
            return node
        # Property and definition names are arbitrary user names, not keywords.
        result = {}
        constraints = {}
        for key, value in node.items():
            if key in {"default", "title"}:
                continue
            if key in unsupported:
                constraints[key] = value
            elif key in {"properties", "$defs"}:
                result[key] = {name: walk(child) for name, child in value.items()}
            else:
                result[key] = walk(value)
        if constraints:
            result["description"] = (
                result.get("description", "") + " Constraints: "
                + json.dumps(constraints, ensure_ascii=False, sort_keys=True)
            ).strip()
        if "const" in result:
            result["enum"] = [result.pop("const")]
        if result.get("type") == "object":
            result["additionalProperties"] = False
            result["required"] = list(result.get("properties", {}))
        return result

    return walk(schema)


def deepseek_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Inline local references after structured_schema, without changing it.

    DeepSeek's strict subset omits length/item bounds. Keep those constraints
    in descriptions and retain the original Pydantic validation in LLMClient.
    Recursive or external references cannot be safely expanded and fail early.
    """
    unsupported = {"minLength", "maxLength", "minItems", "maxItems"}

    def resolve(ref: str) -> dict[str, Any]:
        if not isinstance(ref, str) or not ref.startswith("#/"):
            raise ValueError("DeepSeek schema requires local JSON Pointer references")
        target: Any = schema
        try:
            for part in ref[2:].split("/"):
                target = target[part.replace("~1", "/").replace("~0", "~")]
        except (KeyError, TypeError) as exc:
            raise ValueError("Unresolved DeepSeek schema reference") from exc
        if not isinstance(target, dict):
            raise ValueError("DeepSeek schema reference must point to a schema object")
        return target

    def walk(node: Any, active: tuple[str, ...] = ()) -> Any:
        if isinstance(node, list):
            return [walk(item, active) for item in node]
        if not isinstance(node, dict):
            return node
        result = {}
        if "$ref" in node:
            ref = node["$ref"]
            if ref in active:
                raise ValueError("Recursive DeepSeek schema reference")
            result = walk(resolve(ref), (*active, ref))
        constraints = {}
        for key, value in node.items():
            if key in {"$ref", "$defs"}:
                continue
            if key in unsupported:
                constraints[key] = value
            elif key == "properties":
                result[key] = {**result.get(key, {}), **{
                    name: walk(child, active) for name, child in value.items()
                }}
            elif key == "description" and result.get("description"):
                result[key] = (result[key] + " " + value).strip()
            else:
                result[key] = walk(value, active)
        if constraints:
            result["description"] = (
                result.get("description", "") + " Constraints: "
                + json.dumps(constraints, ensure_ascii=False, sort_keys=True)
            ).strip()
        if result.get("type") == "object" or "properties" in result:
            result["additionalProperties"] = False
            result["required"] = list(result.get("properties", {}))
        return result

    return walk(schema)


def _deepseek_sampling(settings: LLMConfig) -> None:
    # Named/required tool_choice returns HTTP 400 in DeepSeek thinking mode.
    if settings.thinking:
        raise ValueError("DeepSeek strict extraction requires llm.thinking=false: named tool_choice is unsupported in thinking mode")


class DeepSeekProvider:
    def __init__(self, client: Any):
        self.client = client

    def generate(
        self, *, settings: LLMConfig, system: str, user: str,
        schema: dict[str, Any], schema_name: str,
    ) -> ProviderResponse:
        from openai import RateLimitError

        _deepseek_sampling(settings)
        kwargs: dict[str, Any] = {}
        if settings.temperature is not None:
            kwargs["temperature"] = settings.temperature
        try:
            response = self.client.chat.completions.create(
                model=settings.model,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                tools=[{"type": "function", "function": {
                    "name": schema_name, "parameters": schema, "strict": True,
                }}],
                tool_choice={"type": "function", "function": {"name": schema_name}},
                max_tokens=settings.max_tokens,
                extra_body={"thinking": {"type": "disabled"}},
                **kwargs,
            )
        except RateLimitError:
            # Reuse LLMClient's existing bounded retry/backoff and accounting.
            return ProviderResponse("", TokenUsage(), error="DeepSeekRateLimit", rate_limited=True)
        usage = response.usage
        details = getattr(usage, "completion_tokens_details", None)
        token_usage = TokenUsage(
            input_tokens=getattr(usage, "prompt_tokens", None),
            output_tokens=getattr(usage, "completion_tokens", None),
            cache_read_input_tokens=getattr(usage, "prompt_cache_hit_tokens", 0) or 0,
        )
        choices = response.choices or []
        choice = choices[0] if len(choices) == 1 else None
        calls = getattr(getattr(choice, "message", None), "tool_calls", None) or []
        function = getattr(calls[0], "function", None) if len(calls) == 1 else None
        arguments = getattr(function, "arguments", "")
        valid = (
            getattr(choice, "finish_reason", None) == "tool_calls"
            and len(calls) == 1 and getattr(calls[0], "type", None) == "function"
            and getattr(function, "name", None) == schema_name
            and isinstance(arguments, str) and bool(arguments.strip())
        )
        return ProviderResponse(
            text=arguments if valid else "", usage=token_usage,
            error=None if valid else "DeepSeekOutputError",
            metadata={"reasoning_tokens": getattr(details, "reasoning_tokens", None)},
        )


class OpenAIProvider:
    def __init__(self, client: Any):
        self.client = client

    def generate(
        self, *, settings: LLMConfig, system: str, user: str,
        schema: dict[str, Any], schema_name: str,
    ) -> ProviderResponse:
        kwargs: dict[str, Any] = {}
        if settings.temperature is not None:
            kwargs["temperature"] = settings.temperature
        response = self.client.responses.create(
            model=settings.model,
            instructions=system,
            input=user,
            text={"format": {
                "type": "json_schema", "name": schema_name,
                "schema": schema, "strict": True,
            }},
            max_output_tokens=settings.max_tokens,
            **kwargs,
        )
        usage = response.usage
        details = getattr(usage, "input_tokens_details", None)
        return ProviderResponse(
            text=response.output_text,
            usage=TokenUsage(
                input_tokens=getattr(usage, "input_tokens", None),
                output_tokens=getattr(usage, "output_tokens", None),
                cache_read_input_tokens=getattr(details, "cached_tokens", 0) or 0,
            ),
            error=None if response.status == "completed" and response.output_text
            else "Provider response was incomplete or refused",
        )


class AnthropicProvider:
    def __init__(self, client: Any):
        self.client = client

    def generate(
        self, *, settings: LLMConfig, system: str, user: str,
        schema: dict[str, Any], schema_name: str,
    ) -> ProviderResponse:
        kwargs: dict[str, Any] = {}
        if settings.temperature is not None:
            kwargs["temperature"] = settings.temperature
        response = self.client.messages.create(
            model=settings.model,
            system=system,
            messages=[{"role": "user", "content": user}],
            output_config={"format": {"type": "json_schema", "schema": schema}},
            max_tokens=settings.max_tokens,
            **kwargs,
        )
        text = "".join(block.text for block in response.content if block.type == "text")
        usage = response.usage
        return ProviderResponse(
            text=text,
            usage=TokenUsage(
                input_tokens=getattr(usage, "input_tokens", None),
                output_tokens=getattr(usage, "output_tokens", None),
                cache_read_input_tokens=getattr(usage, "cache_read_input_tokens", 0) or 0,
                cache_creation_input_tokens=getattr(usage, "cache_creation_input_tokens", 0) or 0,
            ),
            error=None if response.stop_reason == "end_turn" and text
            else "Provider response was incomplete or refused",
        )


def make_provider(settings: LLMConfig) -> Provider:
    """No keys or SDK clients are needed until the first uncached request."""
    if settings.provider in {"auto", "claude_cli", "codex_cli"}:
        from p2c.llm_cli import CLIProvider, detect_cli

        options = {"codex_bin": settings.codex_bin} if settings.codex_bin is not None else {}
        return CLIProvider(detect_cli(settings.provider, **options))
    env_name = {"openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY",
                "deepseek": "DEEPSEEK_API_KEY"}[settings.provider]
    api_key = os.environ.get(env_name)
    if not api_key:
        raise ValueError(f"Missing environment variable: {env_name}")
    if not settings.model.strip():
        raise ValueError("Set llm.model in configs/config.yaml before real LLM calls")
    if settings.provider == "deepseek":
        from openai import OpenAI

        _deepseek_sampling(settings)
        return DeepSeekProvider(OpenAI(
            api_key=api_key, base_url=settings.base_url,
            max_retries=0, timeout=settings.timeout_seconds,
        ))
    if settings.provider == "openai":
        from openai import OpenAI

        return OpenAIProvider(OpenAI(
            api_key=api_key, max_retries=0, timeout=settings.timeout_seconds,
        ))
    from anthropic import Anthropic

    return AnthropicProvider(Anthropic(
        api_key=api_key, max_retries=0, timeout=settings.timeout_seconds,
    ))


def cache_key(model: str, system: str, user: str, schema: dict[str, Any]) -> str:
    """sha256(model + effective system + user + canonical JSON Schema)."""
    schema_text = json.dumps(schema, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256((model + system + user + schema_text).encode("utf-8")).hexdigest()


class LLMClient:
    def __init__(self, config: AppConfig, *, provider: Provider | None = None):
        self.config = config.model_copy(deep=True)
        self.provider = provider
        self.last_request_hash: str | None = None
        self.last_cache_hit = False

    def complete(
        self, *, system: str, user: str, response_model: type[ResponseModel],
        run_id: str | int = 0, stage: Stage = "design",
        retry_provider_errors: bool = True,
    ) -> ResponseModel:
        """Return validated JSON; identical requests never call the provider again.

        The run id and sampling settings are appended to the effective system
        prompt so independent extraction runs cannot share a cached response.
        Retries repeat that same request and never create additional run ids.
        """
        settings = self.config.llm.for_stage(stage)
        is_cli = settings.provider in {"auto", "claude_cli", "codex_cli"}
        cli_metadata = {}
        resolved_provider = settings.provider
        if is_cli:
            if self.provider is None:
                self.provider = make_provider(settings)
            cli_metadata = dict(self.provider.cache_metadata)
            if settings.model.strip():
                cli_metadata.pop("default_model_selector", None)
            resolved_provider = cli_metadata["cli_provider"]
            settings = settings.model_copy(update={"temperature": None})
        elif not settings.model.strip():
            raise ValueError("Set llm.model in configs/config.yaml before LLM calls")
        schema = response_model.model_json_schema()
        request_meta = {
            "provider": resolved_provider, "temperature": settings.temperature,
            "max_tokens": None if is_cli else settings.max_tokens,
            "run_id": str(run_id), "stage": stage,
            **cli_metadata,
        }
        if resolved_provider == "deepseek":
            request_meta.update(base_url=settings.base_url, thinking=settings.thinking)
        effective_system = system + "\n\nPaper2Case request metadata:\n" + json.dumps(
            request_meta, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        )
        model_key = settings.model or "<cli-default>"
        key = cache_key(model_key, effective_system, user, schema)
        self.last_request_hash = key
        self.last_cache_hit = False
        cache_dir = self.config.paths.llm_cache
        cache_path = cache_dir / f"{key}.json"
        if cache_path.exists():
            self.last_cache_hit = True
            try:
                record = json.loads(cache_path.read_text(encoding="utf-8"))
                if record["request_hash"] != key:
                    raise ValueError("Mismatched cache key")
                return response_model.model_validate_json(
                    json.dumps(record["response"], ensure_ascii=False), strict=True,
                )
            except (ValueError, KeyError, TypeError) as exc:
                raise LLMCacheError(f"Invalid LLM cache entry: {cache_path.name}") from exc

        if self.provider is None:
            self.provider = make_provider(settings)
        transport_schema = structured_schema(schema)
        if resolved_provider == "deepseek":
            transport_schema = deepseek_schema(transport_schema)
        cache_dir.mkdir(parents=True, exist_ok=True)
        for attempt in range(1, MAX_RETRIES + 2):
            response: ProviderResponse | None = None
            parsed: ResponseModel | None = None
            error_type: str | None = None
            try:
                response = self.provider.generate(
                    settings=settings, system=effective_system, user=user,
                    schema=transport_schema, schema_name=response_model.__name__,
                )
            except Exception as exc:
                # Store only the type; SDK exception strings can contain secrets.
                error_type = type(exc).__name__
            if response is not None:
                if response.error:
                    error_type = response.error if response.error in {
                        "CLITimeout", "CLIRateLimit", "CLIProcessError", "CLIOutputError", "CLIToolUseError",
                        "DeepSeekRateLimit", "DeepSeekOutputError",
                    } else "ProviderOutputError"
                else:
                    try:
                        parsed = response_model.model_validate_json(response.text, strict=True)
                    except ValidationError:
                        error_type = "ValidationError"
            usage = response.usage if response is not None else (
                TokenUsage(None, None, None, None) if is_cli else TokenUsage()
            )
            metadata = (response.metadata or {}) if response is not None else {}
            usage_record = asdict(usage)
            if resolved_provider == "deepseek" and metadata.get("reasoning_tokens") is not None:
                usage_record["reasoning_tokens"] = metadata["reasoning_tokens"]
            actual_model = metadata.get("actual_model") or settings.model or metadata.get("selected_default_model") or None
            event = {
                "created_at": datetime.now(timezone.utc).isoformat(),
                "request_hash": key, "provider": resolved_provider,
                "model": actual_model, "model_selector": settings.model or None,
                "run_id": str(run_id), "stage": stage,
                "attempt": attempt,
                "success": parsed is not None, "error_type": error_type,
                **usage_record,
                **({"cli_version": cli_metadata.get("cli_version"), "cli_metadata": metadata,
                    "ignored_sampling_parameters": ["temperature", "max_tokens"]} if is_cli else {}),
            }
            # Every provider response is logged, including invalid/refused output.
            with (cache_dir / "usage.jsonl").open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(event, ensure_ascii=False) + "\n")
            if parsed is not None:
                record = {
                    "request_hash": key, "provider": resolved_provider,
                    "model": actual_model, "model_selector": settings.model or None,
                    "run_id": str(run_id), "stage": stage,
                    "created_at": event["created_at"], "response": parsed.model_dump(mode="json"),
                    "usage": usage_record,
                    **({"cli_metadata": metadata, "raw_output": response.raw_output} if is_cli else {}),
                }
                pending = cache_dir / f".{key}.{uuid4().hex}.tmp"
                try:
                    pending.write_text(
                        json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
                    )
                    pending.replace(cache_path)
                finally:
                    pending.unlink(missing_ok=True)
                return parsed
            # An explicitly selected batch may stop on its first provider error;
            # schema validation still retains the bounded correction retries.
            if not retry_provider_errors and error_type != "ValidationError":
                break
            if response is not None and response.rate_limited and attempt <= MAX_RETRIES:
                time.sleep(2 ** (attempt - 1))
            if metadata.get("diagnostic_category") in {"model_unavailable", "configuration_error", "authentication_required"}:
                break
            if metadata.get("retryable") is False:
                break
        raise LLMError(
            f"LLM request failed after {attempt} attempts ({key[:12]}): {error_type}"
        ) from None

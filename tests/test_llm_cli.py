import json
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import Mock

import pytest
from pydantic import BaseModel, ConfigDict

from p2c import llm_cli
from p2c.config import LLMConfig
from p2c.llm import LLMClient, LLMError, make_provider


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    answer: str


def spec(provider="claude_cli", version="test-version", native=True):
    schema_flag = "--json-schema" if provider == "claude_cli" else "--output-schema"
    return llm_cli.CLISpec(provider, ("synthetic-cli.exe",), version, schema_flag if native else "no-native-schema")


def result(provider="claude_cli", payload=None, **changes):
    payload = {"answer": "测试"} if payload is None else payload
    if provider == "claude_cli":
        records = [
            {"type": "system", "subtype": "init", "model": "mock-runtime-model", "tools": []},
            {"type": "result", "subtype": "success", "structured_output": payload,
             "usage": {"input_tokens": 30, "output_tokens": 6, "cache_read_input_tokens": 3}},
        ]
    else:
        records = [
            {"type": "thread.started", "thread_id": "synthetic-thread"},
            {"type": "item.completed", "item": {"type": "agent_message", "text": json.dumps(payload)}},
            {"type": "turn.completed", "usage": {"input_tokens": 30, "output_tokens": 6, "cached_input_tokens": 3}},
        ]
    return subprocess.CompletedProcess([], changes.get("returncode", 0),
        changes.get("stdout", "\n".join(json.dumps(r, ensure_ascii=False) for r in records)),
        changes.get("stderr", "model: mock-runtime-model\n" if provider == "codex_cli" else ""))


@pytest.mark.parametrize("provider", ["claude_cli", "codex_cli"])
def test_success_empty_model_cache_usage_and_no_key(config, monkeypatch, provider):
    config.llm.provider = provider
    config.llm.model = ""
    runner = Mock(return_value=result(provider))
    monkeypatch.setattr(llm_cli.subprocess, "run", runner)
    backend = llm_cli.CLIProvider(spec(provider))
    client = LLMClient(config, provider=backend)
    response = client.complete(system="Only extract supplied text", user="Synthetic paper", response_model=Answer)
    assert response.answer == "测试"
    assert not client.last_cache_hit
    assert client.complete(system="Only extract supplied text", user="Synthetic paper", response_model=Answer) == response
    assert client.last_cache_hit and runner.call_count == 1
    record = json.loads(next(config.paths.llm_cache.glob("*.json")).read_text(encoding="utf-8"))
    assert record["model"] == "mock-runtime-model"
    assert record["raw_output"] == runner.return_value.stdout
    usage = json.loads((config.paths.llm_cache / "usage.jsonl").read_text(encoding="utf-8"))
    assert usage["cli_version"] == "test-version"
    assert usage["input_tokens"] == 30 and usage["output_tokens"] == 6
    assert usage["cache_read_input_tokens"] == 3
    assert usage["model_selector"] is None
    assert "--model" not in runner.call_args.args[0]


@pytest.mark.parametrize("provider", ["claude_cli", "codex_cli"])
def test_cwd_flags_stdin_and_environment_isolation(config, monkeypatch, provider):
    config.llm.provider = provider
    monkeypatch.setenv("OPENAI_API_KEY", "never-forward-this-key")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "never-forward-this-other-key")
    monkeypatch.setenv("CLAUDECODE", "parent-context")
    visited = []

    def run(command, **kwargs):
        directory = Path(kwargs["cwd"])
        visited.append(directory)
        assert directory.is_dir() and not (directory / "AGENTS.md").exists()
        assert not list(directory.iterdir())
        assert not (directory / "CLAUDE.md").exists()
        assert directory != Path.cwd()
        assert kwargs["input"] == "x" * 100000
        assert kwargs["shell"] is False and kwargs["encoding"] == "utf-8"
        assert "OPENAI_API_KEY" not in kwargs["env"] and "ANTHROPIC_API_KEY" not in kwargs["env"]
        if provider == "claude_cli":
            assert command[command.index("--tools") + 1] == ""
            assert "--safe-mode" in command and "--strict-mcp-config" in command
            assert command[command.index("--setting-sources") + 1] == ""
            assert "CLAUDECODE" not in kwargs["env"]
        else:
            assert "--ignore-user-config" in command and "--ignore-rules" in command
            assert command[command.index("--sandbox") + 1] == "read-only"
            assert "project_doc_max_bytes=0" in command and 'web_search="disabled"' in command
            assert "shell_tool" in command and "multi_agent" in command
            assert Path(command[command.index("--output-schema") + 1]).is_file()
            assert Path(command[command.index("--output-schema") + 1]).parent != directory
        return result(provider)

    monkeypatch.setattr(llm_cli.subprocess, "run", run)
    llm_cli.CLIProvider(spec(provider)).generate(
        settings=config.llm, system="Extraction only", user="x" * 100000,
        schema=Answer.model_json_schema(), schema_name="Answer",
    )
    assert visited and all(not directory.exists() for directory in visited)


@pytest.mark.parametrize("first", ["non-json", "invalid-schema", "timeout", "process-error"])
def test_failures_retry_then_succeed(config, monkeypatch, first):
    config.llm.provider = "claude_cli"
    invalid = {
        "non-json": result(stdout="This is not JSON"),
        "invalid-schema": result(payload={"answer": 123}),
        "timeout": subprocess.TimeoutExpired("mock-cli", 1),
        "process-error": FileNotFoundError("synthetic missing executable"),
    }[first]
    runner = Mock(side_effect=[invalid, result()])
    monkeypatch.setattr(llm_cli.subprocess, "run", runner)
    client = LLMClient(config, provider=llm_cli.CLIProvider(spec()))
    assert client.complete(system="s", user="u", response_model=Answer).answer == "测试"
    assert runner.call_count == 2
    events = [json.loads(line) for line in (config.paths.llm_cache / "usage.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [event["success"] for event in events] == [False, True]
    assert events[0]["error_type"] == {"non-json": "CLIOutputError", "invalid-schema": "ValidationError", "timeout": "CLITimeout", "process-error": "FileNotFoundError"}[first]
    if first in {"timeout", "process-error"}:
        assert events[0]["input_tokens"] is None
        assert events[0]["cache_read_input_tokens"] is None
        assert events[0]["cache_creation_input_tokens"] is None


def test_rate_limit_backoff_is_exponential_and_bounded(config, monkeypatch):
    config.llm.provider = "claude_cli"
    runner = Mock(return_value=result(returncode=1, stdout="", stderr="HTTP 429: rate limit"))
    monkeypatch.setattr(llm_cli.subprocess, "run", runner)
    pause = Mock()
    monkeypatch.setattr("p2c.llm.time.sleep", pause)
    client = LLMClient(config, provider=llm_cli.CLIProvider(spec()))
    with pytest.raises(LLMError, match="3 attempts"):
        client.complete(system="s", user="u", response_model=Answer)
    assert runner.call_count == 3
    assert [call.args[0] for call in pause.call_args_list] == [1, 2]
    assert not list(config.paths.llm_cache.glob("*.json"))


def test_auto_detects_claude_before_codex_and_falls_back(monkeypatch):
    probe = Mock(side_effect=lambda provider: spec(provider))
    monkeypatch.setattr(llm_cli, "probe_cli", probe)
    assert llm_cli.detect_cli().provider == "claude_cli"
    assert [call.args[0] for call in probe.call_args_list] == ["claude_cli"]
    probe.reset_mock()
    probe.side_effect = [llm_cli.CLIUnavailableError("missing"), spec("codex_cli")]
    assert llm_cli.detect_cli().provider == "codex_cli"
    assert [call.args[0] for call in probe.call_args_list] == ["claude_cli", "codex_cli"]
    probe.side_effect = llm_cli.CLIUnavailableError("missing")
    with pytest.raises(llm_cli.CLIUnavailableError):
        llm_cli.detect_cli()


def test_make_provider_auto_needs_no_api_key(monkeypatch):
    detector = Mock(return_value=spec())
    monkeypatch.setattr(llm_cli, "detect_cli", detector)
    backend = make_provider(LLMConfig())
    assert isinstance(backend, llm_cli.CLIProvider)
    detector.assert_called_once_with("auto")


def test_cli_sampling_is_ignored_and_version_separates_cache(config, monkeypatch):
    config.llm.provider = "claude_cli"
    runner = Mock(return_value=result())
    monkeypatch.setattr(llm_cli.subprocess, "run", runner)
    provider = llm_cli.CLIProvider(spec())
    LLMClient(config, provider=provider).complete(system="s", user="u", response_model=Answer, stage="threats")
    config.llm.stages.threats.temperature = 0.1
    config.llm.stages.threats.max_tokens = 20000
    LLMClient(config, provider=provider).complete(system="s", user="u", response_model=Answer, stage="threats")
    assert runner.call_count == 1
    LLMClient(config, provider=llm_cli.CLIProvider(spec(version="new-version"))).complete(system="s", user="u", response_model=Answer, stage="threats")
    assert runner.call_count == 2
    assert all("--temperature" not in call.args[0] for call in runner.call_args_list)


def test_native_schema_fallback_uses_prompt_then_validates(config, monkeypatch):
    backend = llm_cli.CLIProvider(spec(native=False))
    runner = Mock(return_value=result())
    monkeypatch.setattr(llm_cli.subprocess, "run", runner)
    response = backend.generate(settings=config.llm, system="s", user="u", schema=Answer.model_json_schema(), schema_name="Answer")
    assert response.error is None
    assert "--json-schema" not in runner.call_args.args[0]
    assert '"answer"' in runner.call_args.kwargs["input"]


@pytest.mark.parametrize("provider", ["claude_cli", "codex_cli"])
def test_tool_use_output_is_rejected(provider):
    if provider == "claude_cli":
        stdout = json.dumps({"type": "system", "subtype": "init", "tools": ["Bash"]})
    else:
        stdout = json.dumps({"type": "item.completed", "item": {"type": "command_execution"}})
    parsed = llm_cli.parse_output(spec(provider), stdout, "", 0)
    assert parsed.error == "CLIToolUseError" and parsed.raw_output is None


def test_claude_internal_structured_output_tool_is_allowed():
    records = [
        {"type": "system", "subtype": "init", "tools": ["StructuredOutput"]},
        {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "StructuredOutput"}]}},
        {"type": "result", "structured_output": {"answer": "ok"}},
    ]
    parsed = llm_cli.parse_output(spec(), "\n".join(json.dumps(r) for r in records), "", 0)
    assert parsed.error is None and not parsed.metadata["tools_used"]


def test_probe_refuses_versions_without_isolation_flags(monkeypatch):
    monkeypatch.setattr(llm_cli, "native_command", lambda provider: ("mock-native",))
    monkeypatch.setattr(llm_cli.subprocess, "run", Mock(side_effect=[
        subprocess.CompletedProcess([], 0, "version 1", ""),
        subprocess.CompletedProcess([], 0, "--print only", ""),
    ]))
    with pytest.raises(llm_cli.CLIUnavailableError, match="isolation options"):
        llm_cli.probe_cli("claude_cli")


def test_native_resolution_avoids_windows_cmd_shell(tmp_path: Path, monkeypatch):
    shim = tmp_path / "claude.cmd"
    shim.write_text("not executed", encoding="utf-8")
    package = tmp_path / "node_modules/@anthropic-ai/claude-code"
    binary = package / "bin/claude.exe"
    binary.parent.mkdir(parents=True)
    binary.write_bytes(b"synthetic-native")
    (package / "package.json").write_text(json.dumps({"name": "@anthropic-ai/claude-code", "bin": {"claude": "bin/claude.exe"}}), encoding="utf-8")
    monkeypatch.setattr(llm_cli.shutil, "which", lambda name: str(shim))
    assert llm_cli.native_command("claude_cli") == (str(binary),)


def test_max_concurrency_is_shared_across_provider_instances(config, monkeypatch):
    started = threading.Event()
    release = threading.Event()
    lock = threading.Lock()
    active = 0
    peak = 0

    def run(*args, **kwargs):
        nonlocal active, peak
        with lock:
            active += 1
            peak = max(peak, active)
            if active == 2:
                started.set()
        assert release.wait(timeout=5)
        with lock:
            active -= 1
        return result()

    monkeypatch.setattr(llm_cli.subprocess, "run", run)
    providers = [llm_cli.CLIProvider(spec()) for _ in range(5)]
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(provider.generate, settings=config.llm, system="s", user="u", schema=Answer.model_json_schema(), schema_name="Answer") for provider in providers]
        try:
            assert started.wait(timeout=5)
            assert peak == 2
        finally:
            release.set()
        assert all(future.result().error is None for future in futures)
    assert peak == 2


def test_codex_uses_only_configured_default_model_not_user_instructions(tmp_path: Path, config):
    path = tmp_path / "config.toml"
    path.write_text('model="mock-user-default"\ndeveloper_instructions="DO NOT IMPORT"\n', encoding="utf-8")
    assert llm_cli.codex_default_model(path) == "mock-user-default"
    backend = llm_cli.CLISpec("codex_cli", ("synthetic.exe",), "v", "--output-schema", default_model=llm_cli.codex_default_model(path))
    config.llm.model = ""
    command = llm_cli.command_for(backend, config.llm, "trusted extraction only", {}, tmp_path)
    assert command[command.index("--model") + 1] == "mock-user-default"
    assert not any("DO NOT IMPORT" in argument for argument in command)
    assert "--ignore-user-config" in command and "--strict-config" in command


def test_nonretryable_cli_configuration_errors_fail_fast(config, monkeypatch):
    config.llm.provider = "codex_cli"
    runner = Mock(return_value=result("codex_cli", returncode=1, stdout="", stderr="model mock is not available"))
    monkeypatch.setattr(llm_cli.subprocess, "run", runner)
    with pytest.raises(LLMError, match="1 attempts"):
        LLMClient(config, provider=llm_cli.CLIProvider(spec("codex_cli"))).complete(system="s", user="u", response_model=Answer)
    assert runner.call_count == 1


def test_codex_account_default_selection_never_hardcodes_a_model():
    models = [{"model": "available-default", "isDefault": True}, {"model": "available-alternative", "isDefault": False}]
    assert llm_cli.choose_codex_default("user-default-absent-from-catalog", models) == "user-default-absent-from-catalog"
    assert llm_cli.choose_codex_default("available-alternative", models) == "available-alternative"
    assert llm_cli.choose_codex_default(None, models) == "available-default"


def test_codex_error_items_are_not_misclassified_as_tool_execution():
    stdout = json.dumps({"type": "item.completed", "item": {"type": "error", "message": "model unavailable"}})
    parsed = llm_cli.parse_output(spec("codex_cli"), stdout, "", 1)
    assert parsed.error == "CLIProcessError" and parsed.metadata["tools_used"] is False


def test_codex_model_probe_sends_only_metadata_rpc(monkeypatch):
    import io

    process = Mock()
    process.stdin = io.StringIO()
    process.stdout = io.StringIO('\n'.join([
        json.dumps({"id": 1, "result": {"userAgent": "synthetic"}}),
        json.dumps({"id": 2, "result": {"data": [{"model": "account-default", "isDefault": True}]}}),
    ]) + '\n')
    factory = Mock(return_value=process)
    monkeypatch.setattr(llm_cli.subprocess, "Popen", factory)
    command = ("unique-mock-model-list-binary",)
    models = llm_cli.query_codex_models(command)
    assert models == [{"model": "account-default", "isDefault": True}]
    assert [json.loads(line)["method"] for line in process.stdin.getvalue().splitlines()] == ["initialize", "initialized", "model/list"]
    assert factory.call_args.kwargs["shell"] is False
    process.terminate.assert_called_once()


def test_failed_cli_diagnostics_do_not_persist_credentials():
    secret = "sk-syntheticSecretNotForLogs123456"
    stdout = json.dumps({"type": "error", "error": {"message": "API key " + secret}})
    parsed = llm_cli.parse_output(spec(), stdout, "Authorization: Bearer " + secret, 1)
    assert parsed.raw_output is None
    assert secret not in json.dumps(parsed.metadata)


def test_codex_binary_resolution_config_then_desktop_then_path(tmp_path, monkeypatch):
    configured, desktop, path = [tmp_path / name for name in ("explicit.exe", "desktop.exe", "path.exe")]
    for binary in (configured, desktop, path):
        binary.write_bytes(b"synthetic executable")
    discovery = Mock(return_value=desktop)
    on_path = Mock(return_value=str(path))
    monkeypatch.setattr(llm_cli, "desktop_codex_binary", discovery)
    monkeypatch.setattr(llm_cli.shutil, "which", on_path)
    assert llm_cli.native_command("codex_cli", codex_bin=configured) == (str(configured),)
    discovery.assert_not_called()
    on_path.assert_not_called()
    assert llm_cli.native_command("codex_cli") == (str(desktop),)
    on_path.assert_not_called()
    discovery.return_value = None
    assert llm_cli.native_command("codex_cli") == (str(path),)


def test_invalid_explicit_codex_binary_never_falls_back(tmp_path, monkeypatch):
    discovery = Mock(side_effect=AssertionError("Explicit config must not fall back"))
    monkeypatch.setattr(llm_cli, "desktop_codex_binary", discovery)
    with pytest.raises(llm_cli.CLIUnavailableError, match="does not exist"):
        llm_cli.native_command("codex_cli", codex_bin=tmp_path / "missing.exe")
    discovery.assert_not_called()


def test_desktop_discovery_uses_existing_binary_not_empty_newer_directory(tmp_path, monkeypatch):
    import os

    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    directory = tmp_path / "OpenAI/Codex/bin"
    old, current = directory / "codex.exe", directory / "runtime-hash/codex.exe"
    current.parent.mkdir(parents=True)
    old.write_bytes(b"old")
    current.write_bytes(b"new")
    os.utime(old, (100, 100))
    os.utime(current, (200, 200))
    (directory / "newer-incomplete-runtime").mkdir()
    assert llm_cli.desktop_codex_binary() == current
    current.unlink()
    assert llm_cli.desktop_codex_binary() == old
    old.unlink()
    assert llm_cli.desktop_codex_binary() is None


def test_no_desktop_environment_can_fall_back_to_path(monkeypatch):
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    assert llm_cli.desktop_codex_binary() is None


def test_doctor_warns_about_old_path_without_running_a_model(tmp_path, monkeypatch):
    desktop, path = tmp_path / "desktop.exe", tmp_path / "path.exe"
    for binary in (desktop, path):
        binary.write_bytes(b"synthetic executable")
    monkeypatch.setattr(llm_cli, "desktop_codex_binary", lambda: desktop)
    monkeypatch.setattr(llm_cli.shutil, "which", lambda name: str(path))

    def version(command, **kwargs):
        assert command[1:] == ["--version"]
        assert not list(Path(kwargs["cwd"]).iterdir())
        assert kwargs["shell"] is False
        value = "0.167.0-alpha.3.2" if command[0] == str(desktop) else "0.142.4"
        return subprocess.CompletedProcess(command, 0, "codex-cli " + value, "")

    monkeypatch.setattr(llm_cli.subprocess, "run", version)
    result = llm_cli.codex_binary_diagnostics()
    assert [row["selected"] for row in result["binaries"]] == [True, False]
    assert result["warnings"] == ["PATH 上的 codex 过旧，建议 npm i -g @openai/codex@latest"]
    assert result["resolution_error"] is None


def test_doctor_limit_zero_starts_no_process(monkeypatch):
    monkeypatch.setattr(llm_cli.subprocess, "run", Mock(side_effect=AssertionError("No process expected")))
    assert llm_cli.codex_binary_diagnostics(limit=0) == {"binaries": [], "warnings": []}


def test_probe_preserves_configured_codex_model_without_catalog_lookup(monkeypatch):
    monkeypatch.setattr(llm_cli, "native_command", lambda provider: ("mock.exe",))
    monkeypatch.setattr(llm_cli, "codex_default_model", lambda: "requested-model")
    catalog = Mock(side_effect=AssertionError("A catalog must not replace the requested model"))
    monkeypatch.setattr(llm_cli, "query_codex_models", catalog)
    help_text = "--ignore-user-config --ignore-rules --sandbox --ephemeral --json --skip-git-repo-check"
    monkeypatch.setattr(llm_cli.subprocess, "run", Mock(side_effect=[
        subprocess.CompletedProcess([], 0, "codex-cli test", ""),
        subprocess.CompletedProcess([], 0, "root help", ""),
        subprocess.CompletedProcess([], 0, help_text, ""),
    ]))
    assert llm_cli.probe_cli("codex_cli").default_model == "requested-model"
    catalog.assert_not_called()


def test_make_provider_forwards_configured_codex_binary(monkeypatch, tmp_path):
    detector = Mock(return_value=spec("codex_cli"))
    monkeypatch.setattr(llm_cli, "detect_cli", detector)
    binary = tmp_path / "configured.exe"
    make_provider(LLMConfig(provider="codex_cli", codex_bin=binary, model="explicit-model"))
    detector.assert_called_once_with("codex_cli", codex_bin=binary)


def test_detect_codex_propagates_binary_override(monkeypatch, tmp_path):
    probe = Mock(return_value=spec("codex_cli"))
    monkeypatch.setattr(llm_cli, "probe_cli", probe)
    binary = tmp_path / "configured.exe"
    llm_cli.detect_cli("codex_cli", codex_bin=binary)
    probe.assert_called_once_with("codex_cli", codex_bin=binary)

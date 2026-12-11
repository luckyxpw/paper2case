from unittest.mock import Mock

from p2c import cli_smoke
from p2c.config import load_config
from p2c.llm_cli import CLISpec


def test_smoke_dry_run_probes_help_but_never_resolves_models_or_calls_llm(monkeypatch):
    probe = Mock(return_value=CLISpec("claude_cli", ("mock",), "test-version", "--json-schema"))
    client = Mock(side_effect=AssertionError("dry-run must not call a model"))
    monkeypatch.setattr(cli_smoke, "probe_cli", probe)
    monkeypatch.setattr(cli_smoke, "LLMClient", client)
    results = cli_smoke.smoke_cli(load_config(), limit=1, dry_run=True)
    assert [row["status"] for row in results] == ["dry_run"]
    probe.assert_called_once_with("claude_cli", resolve_default=False)
    client.assert_not_called()


def test_smoke_limit_zero_starts_no_process(monkeypatch):
    probe = Mock(side_effect=AssertionError("limit=0 must start no CLI"))
    monkeypatch.setattr(cli_smoke, "probe_cli", probe)
    assert cli_smoke.smoke_cli(load_config(), limit=0) == []
    probe.assert_not_called()


def test_smoke_can_select_only_codex_without_calling_claude(monkeypatch):
    probe = Mock(return_value=CLISpec("codex_cli", ("mock",), "test-version", "--output-schema"))
    monkeypatch.setattr(cli_smoke, "probe_cli", probe)
    results = cli_smoke.smoke_cli(load_config(), provider="codex_cli", limit=1, dry_run=True)
    assert [row["provider"] for row in results] == ["codex_cli"]
    probe.assert_called_once_with("codex_cli", resolve_default=False)


def test_smoke_honors_binary_override_and_does_not_probe_a_default_model(monkeypatch, tmp_path):
    probe = Mock(return_value=CLISpec("codex_cli", ("mock",), "test-version", "--output-schema"))
    monkeypatch.setattr(cli_smoke, "probe_cli", probe)
    config = load_config()
    config.llm.codex_bin = tmp_path / "configured.exe"
    config.llm.model = "requested-model"
    cli_smoke.smoke_cli(config, provider="codex_cli", dry_run=True)
    probe.assert_called_once_with("codex_cli", resolve_default=False, codex_bin=config.llm.codex_bin)

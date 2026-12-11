from pathlib import Path

import pytest
from pydantic import ValidationError

from p2c.config import AppConfig, load_config, project_root


def test_checkout_defaults_and_absolute_paths(monkeypatch, tmp_path: Path):
    root = project_root()
    monkeypatch.chdir(tmp_path)
    config = load_config()
    assert config.extract.n_runs == 3
    assert config.text.max_chars == 300000
    assert config.evidence.min_ratio == 90
    assert config.paths.raw_pdfs == root / "data/raw/pdfs"
    assert config.paths.llm_cache == root / "cache/llm"
    assert all(path.is_absolute() for _, path in config.paths)


def test_example_matches_active_config():
    root = project_root()
    assert load_config(root / "configs/config.example.yaml") == load_config()


def test_relative_config_path_uses_project_not_cwd(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert load_config(Path("configs/config.yaml")) == load_config()


def test_explicit_custom_root(tmp_path: Path):
    directory = tmp_path / "configs"
    directory.mkdir()
    path = directory / "custom.yaml"
    path.write_text("llm:\n  provider: anthropic\n  model: test\npaths:\n  kb: local_kb\n", encoding="utf-8")
    config = load_config(path, root=tmp_path)
    assert config.llm.provider == "anthropic"
    assert config.paths.kb == tmp_path / "local_kb"


@pytest.mark.parametrize("payload", [
    {"llm": {"provider": "unknown"}},
    {"extract": {"n_runs": 0}},
    {"text": {"max_chars": 0}},
    {"evidence": {"min_ratio": 101}},
    {"llm": {"api_key": "do-not-store-keys-in-config"}},
])
def test_invalid_config_rejected(payload):
    with pytest.raises(ValidationError):
        AppConfig.model_validate(payload)


def test_yaml_must_be_mapping(tmp_path: Path):
    path = tmp_path / "config.yaml"
    path.write_text("[]\n", encoding="utf-8")
    with pytest.raises(ValueError, match="mapping"):
        load_config(path, root=tmp_path)


def test_per_stage_defaults_and_validation():
    llm = AppConfig().llm
    assert llm.for_stage("design").temperature == 0
    assert llm.for_stage("critique").max_tokens == 8192
    assert llm.for_stage("threats").temperature == 0.7
    assert llm.for_stage("threats").max_tokens == 16000
    config = AppConfig.model_validate({"llm": {"stages": {"design": {"temperature": None}}}})
    assert config.llm.for_stage("design").temperature is None
    with pytest.raises(ValidationError):
        AppConfig.model_validate({"llm": {"stages": {"threats": {"max_tokens": 8192}}}})
    with pytest.raises(ValueError, match="stage"):
        llm.for_stage("invalid")


def test_cli_backend_defaults_and_bounds():
    config = AppConfig()
    assert config.llm.provider == "auto"
    assert config.llm.model == ""
    assert config.llm.max_concurrency == 2
    assert config.llm.cli_timeout_seconds == 300
    assert config.llm.codex_bin is None
    for payload in [{"max_concurrency": 0}, {"cli_timeout_seconds": 0}]:
        with pytest.raises(ValidationError):
            AppConfig.model_validate({"llm": payload})


def test_deepseek_configuration_is_optional_and_has_no_default_model():
    config = AppConfig.model_validate({"llm":{"provider":"deepseek"}})
    assert config.llm.model == "" and config.llm.thinking is False
    assert config.llm.base_url == "https://api.deepseek.com/beta"
    assert AppConfig().llm.provider == "auto"
    with pytest.raises(ValidationError):
        AppConfig.model_validate({"llm":{"base_url":""}})


def test_codex_binary_path_is_relative_to_project_not_cwd(tmp_path, monkeypatch):
    root = tmp_path / "project"
    (root / "configs").mkdir(parents=True)
    path = root / "configs/config.yaml"
    path.write_text("llm:\n  codex_bin: tools/codex.exe\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert load_config(path, root=root).llm.codex_bin == root / "tools/codex.exe"


def test_stata_executable_path_is_project_relative(tmp_path):
    (tmp_path/"configs").mkdir()
    path=tmp_path/"configs/config.yaml"
    path.write_text("stata:\n  exe: tools/stata.exe\n  timeout_seconds: 75\n",encoding="utf-8")
    config=load_config(path,root=tmp_path)
    assert config.stata.exe==tmp_path/"tools/stata.exe" and config.stata.timeout_seconds==75

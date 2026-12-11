import pytest
from typer.testing import CliRunner

from p2c.__main__ import app
from p2c.config import AppConfig, PathsConfig

runner = CliRunner()


def test_top_level_help_lists_all_commands():
    result = runner.invoke(app, ["--help"], color=False)
    assert result.exit_code == 0
    for command in ("schemas", "ccie", "text", "extract", "kb", "serve", "eval"):
        assert command in result.output


def test_eval_limit_dry_run_and_review_gate(tmp_path,monkeypatch):
    config=AppConfig(paths=PathsConfig(eval=tmp_path))
    monkeypatch.setattr("p2c.__main__.load_config",lambda:config)
    preview = runner.invoke(app, ["eval", "--limit", "10", "--dry-run"])
    assert preview.exit_code == 0
    assert '"cases": []' in preview.output
    assert runner.invoke(app, ["eval"]).exit_code == 2
    assert runner.invoke(app, ["eval", "--limit", "-1", "--dry-run"]).exit_code == 2


def test_smoke_cli_failure_is_not_a_success_exit(monkeypatch):
    from unittest.mock import Mock
    smoke=Mock(return_value={"outcomes":[{"status":"failed"}]})
    monkeypatch.setattr("p2c.evaluation.smoke.run_smoke",smoke)
    assert runner.invoke(app,["eval","--mode","smoke","--runtime","claude","--limit","1"]).exit_code==1
    assert smoke.call_args.kwargs=={"runtime":"claude","limit":1,"dry_run":False}


def test_schema_cli_supports_limit_and_dry_run(tmp_path, monkeypatch):
    config = AppConfig(paths=PathsConfig(schemas=tmp_path / "schemas"))
    monkeypatch.setattr("p2c.__main__.load_config", lambda: config)
    preview = runner.invoke(app, ["schemas", "export", "--limit", "2", "--dry-run"])
    assert preview.exit_code == 0
    assert preview.output.count("Would export") == 2
    assert not config.paths.schemas.exists()
    exported = runner.invoke(app, ["schemas", "export", "--limit", "2"])
    assert exported.exit_code == 0
    assert len(list(config.paths.schemas.glob("*.json"))) == 2


def test_ccie_cli_routes_limit_and_dry_run(monkeypatch):
    from unittest.mock import Mock

    importer = Mock(return_value={"dry_run": True, "limit": 10})
    monkeypatch.setattr("p2c.ingest.ccie.run_import", importer)
    result = runner.invoke(app, ["ccie", "--limit", "10", "--dry-run"])
    assert result.exit_code == 0
    assert importer.call_args.kwargs == {"limit": 10, "dry_run": True, "inspect_only": False}
    assert runner.invoke(app, ["ccie", "--limit", "-1", "--dry-run"]).exit_code == 2


def test_llm_smoke_cli_routes_limit_and_dry_run(monkeypatch):
    from unittest.mock import Mock

    smoke = Mock(return_value=[{"provider": "claude_cli", "status": "dry_run"}])
    monkeypatch.setattr("p2c.cli_smoke.smoke_cli", smoke)
    result = runner.invoke(app, ["llm", "smoke", "--limit", "1", "--dry-run"])
    assert result.exit_code == 0
    assert smoke.call_args.kwargs == {"limit": 1, "dry_run": True, "provider": "all"}


def test_llm_doctor_routes_config_and_limit_without_model_calls(monkeypatch, tmp_path):
    from unittest.mock import Mock

    config = AppConfig()
    config.llm.codex_bin = tmp_path / "configured.exe"
    doctor = Mock(return_value={"binaries": [], "warnings": ["upgrade suggestion"], "resolution_error": None})
    monkeypatch.setattr("p2c.__main__.load_config", lambda: config)
    monkeypatch.setattr("p2c.llm_cli.codex_binary_diagnostics", doctor)
    result = runner.invoke(app, ["llm", "doctor", "--limit", "2", "--dry-run"])
    assert result.exit_code == 0 and "upgrade suggestion" in result.output
    doctor.assert_called_once_with(codex_bin=config.llm.codex_bin, limit=2)
    doctor.return_value["resolution_error"] = "explicit binary missing"
    assert runner.invoke(app, ["llm", "doctor"]).exit_code == 1


def test_text_and_design_cli_route_limit_dry_run_and_pilot_ids(monkeypatch):
    from unittest.mock import Mock

    converter = Mock(return_value={"dry_run": True})
    extractor = Mock(return_value={"dry_run": True})
    monkeypatch.setattr("p2c.ingest.pdf2text.run_text", converter)
    monkeypatch.setattr("p2c.extract.design.run_design", extractor)
    assert runner.invoke(app, ["text", "--limit", "10", "--dry-run"]).exit_code == 0
    converter.assert_called_once()
    assert converter.call_args.kwargs == {"limit": 10, "dry_run": True}
    assert runner.invoke(app, ["extract", "--limit", "6", "--dry-run", "--paper-id", "first2020", "--paper-id", "second2020"]).exit_code == 0
    assert extractor.call_args.kwargs == {"limit": 6, "dry_run": True, "paper_ids": ["first2020", "second2020"]}


def test_stata_cli_run_timeout_limit_and_dry_run(monkeypatch,tmp_path):
    from unittest.mock import Mock

    backend=Mock(return_value={"status":"dry_run"})
    monkeypatch.setattr("p2c.stata.runner.run_do",backend)
    path=tmp_path/"analysis.do"
    result=runner.invoke(app,["stata","run",str(path),"--timeout","3","--limit","1","--dry-run"])
    assert result.exit_code==0
    assert backend.call_args.args==(path,)
    assert backend.call_args.kwargs=={"exe":None,"timeout":3.0,"limit":1,"dry_run":True}


def test_stata_setup_and_validation_cli_previews(monkeypatch):
    from unittest.mock import Mock

    setup=Mock(return_value={"status":"dry_run"})
    validation=Mock(return_value={"failed":0,"dry_run":True})
    monkeypatch.setattr("p2c.stata.packages.setup_packages",setup)
    monkeypatch.setattr("p2c.stata.validation.run_validation",validation)
    assert runner.invoke(app,["stata","setup","--limit","2","--dry-run"]).exit_code==0
    assert setup.call_args.kwargs=={"limit":2,"dry_run":True}
    assert runner.invoke(app,["stata","validate","--limit","2","--dry-run"]).exit_code==0
    assert validation.call_args.kwargs=={"limit":2,"dry_run":True}


def test_root_doctor_routes_installation_health(monkeypatch):
    from unittest.mock import Mock
    probe=Mock(return_value={"ok":True,"stata":{"status":"passed"}})
    monkeypatch.setattr("p2c.install.doctor",probe)
    result=runner.invoke(app,["doctor","--limit","1","--dry-run"])
    assert result.exit_code==0 and '"stata"' in result.output
    assert probe.call_args.kwargs=={"limit":1,"dry_run":True}


def test_threats_cli_exits_nonzero_when_gen_other_gate_fails(monkeypatch):
    from unittest.mock import Mock
    backend=Mock(return_value={"hard_gates_passed":False,"gen_other_accepted_share":.15})
    monkeypatch.setattr("p2c.extract.threats.run_threats",backend)
    assert runner.invoke(app,["threats","--limit","16"]).exit_code==1
    backend.return_value={"dry_run":True}
    assert runner.invoke(app,["threats","--dry-run"]).exit_code==0

def test_critique_and_kb_cli_route_limit_and_dry_run(monkeypatch):
    from unittest.mock import Mock
    critique=Mock(return_value={"dry_run":True})
    build=Mock(return_value={"dry_run":True})
    stats=Mock(return_value={"dry_run":True})
    monkeypatch.setattr("p2c.extract.critique.run_critique",critique)
    monkeypatch.setattr("p2c.kb.build.build_kb",build)
    monkeypatch.setattr("p2c.kb.build.kb_stats",stats)
    assert runner.invoke(app,["critique","--limit","2","--dry-run"]).exit_code==0
    assert critique.call_args.kwargs=={"limit":2,"dry_run":True}
    assert runner.invoke(app,["kb","build","--limit","2","--dry-run"]).exit_code==0
    assert build.call_args.kwargs=={"limit":2,"dry_run":True}
    assert runner.invoke(app,["kb","stats","--limit","2","--dry-run"]).exit_code==0
    assert stats.call_args.kwargs=={"limit":2,"dry_run":True}


def test_serve_preview_and_install_cli(monkeypatch):
    from unittest.mock import Mock
    action=Mock(return_value={"dry_run":True})
    monkeypatch.setattr("p2c.install.install",action)
    result=runner.invoke(app,["install","--target","both","--scope","user","--dry-run"])
    assert result.exit_code==0
    assert action.call_args.kwargs=={"target":"both","scope":"user","limit":None,"dry_run":True}
    assert runner.invoke(app,["install","--target","unknown"]).exit_code==2
    result=runner.invoke(app,["serve","--limit","2","--dry-run"])
    assert result.exit_code==0 and "search_same_question" in result.output
    assert "get_base_rates" not in result.output

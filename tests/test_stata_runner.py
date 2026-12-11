import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest

from p2c.stata import runner


def test_binary_precedence_and_invalid_explicit_override(tmp_path, monkeypatch):
    explicit,common,on_path=[tmp_path / name for name in ("explicit.exe", "common.exe", "path.exe")]
    for path in (explicit,common,on_path): path.write_bytes(b"synthetic")
    monkeypatch.setattr(runner,"common_stata_paths",lambda:[common])
    which=Mock(return_value=str(on_path));monkeypatch.setattr(runner.shutil,"which",which)
    assert runner.find_stata(explicit)==(explicit,"config")
    assert runner.find_stata()==(common,"common_directory")
    which.assert_not_called()
    common.unlink()
    assert runner.find_stata()==(on_path,"PATH")
    with pytest.raises(FileNotFoundError,match="Configured"):
        runner.find_stata(tmp_path/"missing.exe")


def test_log_error_code_overrides_zero_native_exit_and_tail_is_limited():
    parsed=runner.parse_log("\n".join(["noise"]*60+["bad command", "r(198);", "P2C_STATA_VERSION 18"]))
    assert parsed["errors"][0]["code"]==198 and len(parsed["log_tail"])==50
    assert parsed["version"]=="18"
    assert runner.parse_log('display "r(198);"')["errors"]==[]


@pytest.mark.parametrize("failure", [False,True])
def test_native_argv_cwd_quoted_paths_and_error_log(tmp_path,monkeypatch,failure):
    directory=tmp_path/"space in folder";directory.mkdir()
    script=directory/"analysis.do";script.write_text("version 17\n",encoding="utf-8")
    monkeypatch.setattr(runner,"find_stata",lambda exe:(Path("synthetic.exe"),"config"))
    def run(command,**kwargs):
        assert command[-2:]==["do",str(script)] and kwargs["cwd"]==directory
        assert kwargs["shell"] is False and kwargs["timeout"]==2
        script.with_suffix(".log").write_text("r(198);\n" if failure else "end of do-file\n",encoding="utf-8")
        return subprocess.CompletedProcess(command,0,b"",b"")
    mocked=Mock(side_effect=run);monkeypatch.setattr(runner.subprocess,"run",mocked)
    assert runner.run_do(script,timeout=2)["status"]==("failed" if failure else "passed")


def test_dry_run_and_limit_zero_never_start_process(tmp_path,monkeypatch):
    script=tmp_path/"analysis.do";script.write_text("version 17\n",encoding="utf-8")
    monkeypatch.setattr(runner,"find_stata",lambda exe:(Path("synthetic.exe"),"config"))
    process=Mock(side_effect=AssertionError("Must not start"));monkeypatch.setattr(runner.subprocess,"run",process)
    assert runner.run_do(script,dry_run=True)["status"]=="dry_run"
    assert runner.run_do(script,limit=0)["status"]=="skipped"
    process.assert_not_called();assert not script.with_suffix(".log").exists()


def test_stale_logs_and_timeout_cannot_be_reported_as_success(tmp_path,monkeypatch):
    script=tmp_path/"analysis.do";script.write_text("version 17\n",encoding="utf-8")
    script.with_suffix(".log").write_text("old success\n",encoding="utf-8")
    monkeypatch.setattr(runner,"find_stata",lambda exe:(Path("synthetic.exe"),"config"))
    process=Mock(return_value=subprocess.CompletedProcess([],0,b"",b""));monkeypatch.setattr(runner.subprocess,"run",process)
    assert runner.run_do(script)["status"]=="failed"
    process.side_effect=subprocess.TimeoutExpired("synthetic",1)
    assert runner.run_do(script,timeout=1)["status"]=="timeout"

"""Exercise the new tool pipeline with native Stata and known simulation truth."""

import json
import shutil
from pathlib import Path

import pytest

from p2c.config import load_config, project_root
from p2c.stata import execution as ex
from p2c.stata.runner import find_stata


@pytest.mark.stata
def test_ssiv_tools_execute_backfill_and_resume_without_touching_originals(tmp_path):
    root = project_root()
    try:
        find_stata()
    except FileNotFoundError:
        pytest.skip("Stata not installed")
    fixture = root/"cache/stata/fixtures"
    if not (fixture/"ssiv.csv").exists() or not (root/"cache/stata/ado/plus/s/ssaggregate.ado").exists():
        pytest.skip("Prepare T08 fixtures and packages first")
    directory = tmp_path/"paper2case_outputs/study"
    (directory/"data").mkdir(parents=True)
    for filename in ("ssiv.csv", "shares.csv", "shocks.csv"):
        shutil.copyfile(fixture/filename, directory/"data"/filename)
    parameters = {"shock_period": 3, "industry_id": "shock", "share_var": "share", "shock_var": "g"}
    plan = {"slug": "study", "design": "SSIV", "design_subtype": "bartik", "estimand": "Simulated beta",
            "roles": {"unit": "unit", "time": "time", "outcome": ["y"], "endog": "d", "cluster": "cluster",
                      "controls": ["x0"], "shares_file": "shares.csv", "shocks_file": "shocks.csv"},
            "main": {"template_id": "ssiv_shock_level", "params": parameters},
            "diagnostics": [
                {"diag_id": "ssiv_rotemberg", "motif_ids": ["SSIV-SHARES"], "params": parameters, "why": "weights"},
                {"diag_id": "ssiv_shock_balance", "motif_ids": ["SSIV-SHOCKS"],
                 "params": parameters | {"predetermined_vars": ["x0"]}, "why": "balance"}],
            "data_requirements": []}
    ex.write_json(directory/"plan.json", plan)
    ledger = "| 母题 | 层 | 威胁 | 机制 | 严重度 | 基率 | 来源 | 应对 | 数据 | 状态 |\n|---|---|---|---|---|---|---|---|---|---|\n"
    for motif in ("SSIV-SHARES", "SSIV-SHOCKS", "SSIV-INFERENCE", "SSIV-INCOMPLETE-SHARES"):
        ledger += f"| {motif} | identification | simulation | unknown | medium | n/a | n/a | template | synthetic | 待检验 |\n"
    (directory/"ledger.md").write_text(ledger, encoding="utf-8")
    originals = {p: ex.digest(p) for p in (directory/"data").iterdir()}
    rendered = ex.render_do_files(directory/"plan.json")
    for job in rendered["jobs"]:
        result = ex.run_stata(directory/job["do"], timeout=180, exe=load_config().stata.exe)
        assert result["status"] == "passed", result
    checked = ex.check_results(directory)
    main = next(c for c in checked["checks"] if c["kind"] == "main")
    assert main["values"]["beta"] == pytest.approx(1.8, abs=1e-6)
    assert main["values"]["eff_n_shocks"] == pytest.approx(29.76343585875203, abs=1e-6)
    assert "1.80000000" in (directory/"results/main_y.md").read_text(encoding="utf-8")
    assert "esttab" in (directory/"report.md").read_text(encoding="utf-8")
    assert checked["statuses"]["SSIV-SHOCKS"].startswith("通过")
    assert checked["statuses"]["SSIV-SHARES"].startswith("待定")  # descriptive weights have no pass rule
    assert all(checked["statuses"][motif].startswith("已处理（估计量或设定）")
               for motif in ("SSIV-INFERENCE","SSIV-INCOMPLETE-SHARES"))
    assert all(ex.digest(path) == value for path,value in originals.items())
    job = next(j for j in rendered["jobs"] if j["diag_id"] == "ssiv_shock_level")
    assert ex.run_stata(directory/job["do"], exe=load_config().stata.exe)["resumed"]
    (directory/job["do"]).write_text("changed", encoding="utf-8")
    assert ex.check_results(directory)["statuses"]["SSIV-SHOCKS"].startswith("待定")

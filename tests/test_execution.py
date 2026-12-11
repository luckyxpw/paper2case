import csv
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from p2c.schemas import AnalysisPlan
from p2c.stata import execution as ex
from p2c.stata.rules import COLUMNS


def plan_payload():
    return {"slug": "study", "design": "DID", "design_subtype": "staggered", "estimand": "ATT",
            "roles": {"unit": "unit", "time": "time", "outcome": ["y"], "first_treat": "g", "cluster": "unit"},
            "main": {"template_id": "did_cs", "params": {}},
            "diagnostics": [{"diag_id": "did_honest", "motif_ids": ["DID-PT-TREND"], "params": {}, "why": "sensitivity"}],
            "data_requirements": [{"role": "outcome", "description": "y, annual", "level": "unit-year", "required": True}]}


LEDGER = "\n".join(["# Ledger", "| 母题 | 层 | 威胁 | 机制 | 严重度 | 基率 | 来源 | 应对 | 数据 | 状态 |",
    "|---|---|---|---|---|---|---|---|---|---|",
    "| DID-PT-TREND | identification | trend | unknown | high | n/a | source | honest | y | 待检验 |",
    "| DID-CONCURRENT | identification | confounding | unknown | high | n/a | source | none | x | 未解决 |", ""])


@pytest.fixture
def study(tmp_path):
    directory = tmp_path/"paper2case_outputs/study"
    (directory/"data").mkdir(parents=True)
    (directory/"plan.json").write_text(json.dumps(plan_payload()), encoding="utf-8")
    (directory/"ledger.md").write_text(LEDGER, encoding="utf-8")
    (directory/"data/panel.csv").write_text("unit,time,y,g\n1,1,0,2\n1,2,1,2\n", encoding="utf-8")
    return directory


def test_plan_requires_actual_ledger_context_and_covered_motifs():
    payload = plan_payload()
    with pytest.raises(ValidationError, match="ledger_motifs"):
        AnalysisPlan.model_validate(payload)
    with pytest.raises(ValidationError, match="appear in the ledger"):
        AnalysisPlan.model_validate(payload, context={"ledger_motifs": {"DID-CONCURRENT"}})
    payload["diagnostics"][0]["motif_ids"] = ["DID-CONCURRENT"]
    with pytest.raises(ValidationError, match="does not cover"):
        AnalysisPlan.model_validate(payload, context={"ledger_motifs": {"DID-CONCURRENT"}})
    assert ex.ledger_motifs(LEDGER+"\nDID-ANTICIPATION in prose\n") == {"DID-PT-TREND", "DID-CONCURRENT"}


@pytest.mark.parametrize("change,message", [
    (lambda p: p["roles"].pop("cluster"), "Missing roles"),
    (lambda p: p.update(design="IV"), "does not match"),
    (lambda p: p["main"].update(template_id="did_sunab"), "main kind"),
    (lambda p: p["roles"].update(weight="w"), "Weighted"),
    (lambda p: p["roles"].update(unit="_p2c_x"), "plain Stata"),
])
def test_invalid_plan_rejected(change, message):
    payload = plan_payload(); change(payload)
    with pytest.raises(ValidationError, match=message):
        AnalysisPlan.model_validate(payload, context={"ledger_motifs": {"DID-PT-TREND"}})


def test_dry_run_no_writes_and_rendering_never_modifies_data(study):
    original = (study/"data/panel.csv").read_bytes()
    preview = ex.render_do_files(study/"plan.json", dry_run=True)
    assert len(preview["jobs"]) == 4 and not (study/"do").exists()
    result = ex.render_do_files(study/"plan.json")
    assert all((study/job["do"]).is_file() for job in result["jobs"])
    assert original == (study/"data/panel.csv").read_bytes()
    assert "10_main.do" in result["jobs"][2]["do"]


def test_missing_stata_is_nonfatal_and_preserves_do_files(study, monkeypatch):
    ex.render_do_files(study/"plan.json")
    monkeypatch.setattr(ex, "run_do", lambda *a, **k: (_ for _ in ()).throw(FileNotFoundError("missing")))
    result = ex.run_stata(study/"do/00_setup.do")
    assert result["status"] == "unavailable" and result["message"] == ex.UNAVAILABLE
    assert (study/"do/10_main.do").is_file()


def test_changed_input_or_script_cannot_run_or_pass(study):
    ex.render_do_files(study/"plan.json")
    path = study/"do/10_main.do"
    path.write_text(path.read_text(encoding="utf-8")+"\nexit\n", encoding="utf-8")
    with pytest.raises(ValueError, match="unchanged"):
        ex.run_stata(path)
    (study/"data/panel.csv").write_text("changed", encoding="utf-8")
    with pytest.raises(ValueError, match="Input changed"):
        ex.check_results(study)


def result_csv(path, diag, values):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS); writer.writeheader()
        for stat, value in values.items():
            writer.writerow({"diag_id": diag, "stat": stat, "value": value})


def accept_job(study, diag, values):
    manifest = ex._manifest(study)
    job = next(j for j in manifest["jobs"] if j["diag_id"] == diag)
    path = study/job["result"]
    result_csv(path, diag, values)
    table_record = {}
    if job.get("table"):
        table = study/job["table"]
        table.write_text("controlled esttab fixture",encoding="utf-8")
        table_record["table_sha256"] = ex.digest(table)
    ex.write_json(study/"logs"/(Path(job["do"]).stem+".json"),
                  {"signature": ex._signature(manifest, job), "status": "passed", "result_sha256": ex.digest(path), **table_record})


def test_backfill_aggregates_diagnostics_and_does_not_prove_identification(study):
    ex.render_do_files(study/"plan.json")
    accept_job(study, "did_cs", {"att": -.04, "pretrend_joint_p": .6})
    accept_job(study, "did_honest", {"breakdown_mbar": .25})
    result = ex.check_results(study)
    assert result["statuses"]["DID-PT-TREND"].startswith("未通过")
    assert result["statuses"]["DID-CONCURRENT"].startswith("待定")
    assert "breakdown_mbar=0.25" in (study/"ledger.md").read_text(encoding="utf-8")
    assert "诊断通过 ≠ 识别成立" in (study/"report.md").read_text(encoding="utf-8")
    assert (study/"work/ledger_before_execution.md").read_text(encoding="utf-8") == LEDGER
    # A modified CSV does not inherit a prior successful run's status.
    result_csv(study/"results/did_honest.csv", "did_honest", {"breakdown_mbar": 2})
    assert ex.check_results(study)["statuses"]["DID-PT-TREND"].startswith("待定")


def test_unexecuted_csv_never_passes_and_check_dry_run_preserves_ledger(study):
    ex.render_do_files(study/"plan.json")
    result_csv(study/"results/did_cs.csv", "did_cs", {"pretrend_joint_p": 1})
    checked = ex.check_results(study, dry_run=True)
    assert all(v.startswith("待定") for v in checked["statuses"].values())
    assert not (study/"report.md").exists()
    assert (study/"ledger.md").read_text(encoding="utf-8") == LEDGER


def test_multiple_outcomes_have_distinct_scripts_results_and_statuses(study):
    payload = plan_payload(); payload["roles"]["outcome"] = ["y", "y2"]
    (study/"plan.json").write_text(json.dumps(payload), encoding="utf-8")
    rendered = ex.render_do_files(study/"plan.json")
    results = [j["result"] for j in rendered["jobs"] if j["result"]]
    assert len(results) == len(set(results)) == 6
    assert "results/did_cs__y2.csv" in results


def test_ssiv_requires_explicit_period_and_data_paths_stay_inside_data(study):
    payload = plan_payload()
    payload.update(design="SSIV", main={"template_id": "ssiv_shock_level", "params": {}}, diagnostics=[])
    payload["roles"].update(endog="d", shares_file="../outside.csv", shocks_file="data/shocks.csv")
    with pytest.raises(ValidationError, match="shock_period"):
        AnalysisPlan.model_validate(payload)
    payload["main"]["params"] = {"shock_period": 3, "industry_id": "industry", "share_var": "s", "shock_var": "g"}
    (study/"plan.json").write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="inside data"):
        ex.render_do_files(study/"plan.json")


def test_catalog_flags_unimplemented_optional_templates():
    rows = ex.list_diagnostics("DID", ["DID-ES-CONTAMINATION"])["templates"]
    assert next(row for row in rows if row["id"] == "did_sunab")["implemented"] is False
    with pytest.raises(ValueError): ex.list_diagnostics("IV", ["DID-PT-TREND"])


def test_template_schema_is_available_without_runtime_file_reading():
    listed = ex.list_diagnostics("DID")
    assert "slug" in listed["plan_schema"]["required"]
    assert listed["plan_schema"]["$defs"]["AnalysisRoles"]["properties"]["outcome"]["type"] == "array"
    assert "pretrends" in next(row for row in listed["templates"] if row["id"] == "did_bjs")["accepted_params"]


def test_plan_only_repair_still_rejects_motifs_absent_from_ledger():
    from p2c.evaluation.execution import repair_response_model
    model = repair_response_model({"DID-PT-TREND"})
    assert model.model_validate({"plan_json": json.dumps(plan_payload())}).plan_json
    with pytest.raises(ValidationError):
        repair_response_model(set()).model_validate({"plan_json": json.dumps(plan_payload())})


def test_plan_rejects_unsupported_parameters_instead_of_ignoring_them():
    payload = plan_payload(); payload["diagnostics"][0]["params"]["mbar_grid"] = [0,1,2]
    with pytest.raises(ValidationError, match="Unsupported parameters"):
        AnalysisPlan.model_validate(payload, context={"ledger_motifs": {"DID-PT-TREND"}})


def test_resume_measurement_uses_actual_tool_return_and_ignores_non_tool_text(tmp_path):
    from p2c.evaluation.execution import execution_runs
    returned = {"signature":"sha","key":"did_cs","status":"passed","do_path":"main.do","resumed":True}
    fake = returned | {"key":"unobserved"}
    trace = tmp_path/"trace.jsonl"
    records = [{"type":"item.completed","item":{"type":"agent_message","text":json.dumps(fake)}},
               {"type":"item.completed","item":{"type":"mcp_tool_call","tool":"run_stata","status":"completed",
                "result":{"content":[{"type":"text","text":json.dumps(returned)}]}}}]
    trace.write_text("\n".join(json.dumps(r) for r in records),encoding="utf-8")
    assert execution_runs(trace)=={"did_cs":returned}


def append_motif(study, motif):
    path=study/"ledger.md"
    path.write_text(path.read_text(encoding="utf-8")+
                    f"| {motif} | estimation | bias | unknown | high | n/a | source | estimator | y | 待检验 |\n",encoding="utf-8")


def test_rule_targets_default_to_motifs_but_explicit_empty_stays_empty():
    from p2c.stata.catalog import Diagnostic,load_diagnostics
    catalog=load_diagnostics()
    payload=catalog["iv_balance"].model_dump(exclude={"rule_tests","handled_by_estimator"})
    assert Diagnostic.model_validate(payload).rule_tests==payload["motifs"]
    assert Diagnostic.model_validate(payload|{"rule_tests":[]}).rule_tests==[]
    assert catalog["did_cs"].handled_by_estimator==["DID-TWFE-STAGGERED"]
    assert catalog["ssiv_shock_level"].rule_tests==["SSIV-SHOCKS"]


def test_main_estimator_handling_is_independent_of_failed_pretrend(study):
    append_motif(study,"DID-TWFE-STAGGERED")
    ex.render_do_files(study/"plan.json")
    accept_job(study,"did_cs",{"att":-.04,"pretrend_joint_p":.01})
    result=ex.check_results(study)
    assert result["statuses"]["DID-PT-TREND"].startswith("未通过")
    status=result["statuses"]["DID-TWFE-STAGGERED"]
    assert status.startswith("已处理（估计量或设定）") and "did_cs" in status
    assert "pretrend_joint_p" not in status
    assert "替代交错处理 TWFE" in status and "联合检验" not in status
    assert status in (study/"report.md").read_text(encoding="utf-8")
    # A selected estimator without valid executed results cannot claim handling.
    (study/"results/did_cs.csv").unlink()
    assert ex.check_results(study)["statuses"]["DID-TWFE-STAGGERED"].startswith("待定")


def test_diagnostic_estimator_does_not_handle_another_main(study):
    append_motif(study,"DID-TWFE-STAGGERED")
    payload=plan_payload()
    payload["roles"]["treat"]="treat"
    payload["main"]={"template_id":"did_twfe","params":{}}
    payload["diagnostics"]=[{"diag_id":"did_bjs","motif_ids":["DID-TWFE-STAGGERED"],"params":{},"why":"comparison"}]
    (study/"plan.json").write_text(json.dumps(payload),encoding="utf-8")
    ex.render_do_files(study/"plan.json")
    accept_job(study,"did_twfe",{"beta":.1})
    accept_job(study,"did_bjs",{"att":.1,"pretrend_joint_p":1})
    result=ex.check_results(study)
    assert result["statuses"]["DID-TWFE-STAGGERED"].startswith("待定")
    assert not next(c for c in result["checks"] if c["diag_id"]=="did_bjs")["handled_by_estimator"]


def test_rule_tests_can_add_a_valid_explicit_diagnostic_target(study):
    payload=plan_payload()
    payload["diagnostics"]=[{"diag_id":"did_bjs","motif_ids":["DID-PT-TREND"],"params":{},"why":"pretrend"}]
    (study/"plan.json").write_text(json.dumps(payload),encoding="utf-8")
    listed=ex.list_diagnostics("DID",["DID-PT-TREND"])
    assert "did_bjs" in {row["id"] for row in listed["templates"]}
    ex.render_do_files(study/"plan.json")
    accept_job(study,"did_cs",{"att":.1,"pretrend_joint_p":1})
    accept_job(study,"did_bjs",{"att":.1,"pretrend_joint_p":.01})
    assert ex.check_results(study)["statuses"]["DID-PT-TREND"].startswith("未通过")


@pytest.mark.parametrize("value",[2,"0 1",[]])
def test_invalid_bjs_horizons_rejected_when_validating_the_plan(value):
    payload=plan_payload()
    payload["diagnostics"]=[{"diag_id":"did_bjs","motif_ids":["DID-PT-TREND"],"params":{"horizons":value},"why":"comparison"}]
    with pytest.raises(ValidationError,match="horizons must be a nonempty array"):
        AnalysisPlan.model_validate(payload,context={"ledger_motifs":{"DID-PT-TREND"}})


def test_execution_completion_requires_all_three_real_tools_as_a_boolean():
    from p2c.evaluation.execution import has_execution_tools
    calls=["mcp__paper2case__render_do_files","mcp__paper2case__run_stata","mcp__paper2case__check_results"]
    assert has_execution_tools(calls) is True
    assert has_execution_tools(calls[:2]) is False
    assert has_execution_tools(["mcp__paper2case__run_stata"]*3) is False

"""Resumable, deterministic T08 validation; simulated and real cases are distinct."""

import hashlib
import importlib.util
import json
from pathlib import Path

from p2c.stata.catalog import load_diagnostics
from p2c.stata.render import render_do, render_text
from p2c.stata.rules import read_result
from p2c.stata.runner import run_do


def cases() -> list[dict]:
    specifications = [
        ("did_clean", "did_twfe", "na"), ("did_clean", "did_cs", "passed"),
        ("did_clean", "did_bjs", "passed"), ("did_clean", "did_bacon", "failed"),
        ("did_clean", "did_honest", "passed"), ("did_clean", "did_placebo_time", "passed"),
        ("did_few", "did_wildboot", "passed"),
        ("did_clean", "did_wildboot", "passed"),
        ("did_pretrend", "did_cs", "failed"), ("did_pretrend", "did_honest", "failed"),
        ("did_pretrend", "did_placebo_time", "failed"), ("did_unbalanced", "did_bacon", "na"),
        ("iv_strong", "iv_2sls", "na"), ("iv_strong", "iv_effective_f", "passed"),
        ("iv_weak", "iv_effective_f", "failed"), ("iv_strong", "iv_ar", "passed"),
        ("iv_weak", "iv_ar", "failed"), ("iv_strong", "iv_balance", "passed"),
        ("iv_balance_joint", "iv_balance", "failed"),
        ("iv_exclusion", "iv_plausexog", "failed"),
        ("iv_exclusion_robust", "iv_plausexog", "passed"),
        ("ssiv", "ssiv_rotemberg", "na"), ("ssiv", "ssiv_shock_level", "passed"),
        ("ssiv", "ssiv_shock_balance", "passed"), ("ssiv_panel", "ssiv_pretrend", "passed"),
        ("ssiv_balance_joint", "ssiv_shock_balance", "failed"),
        ("mpdta", "did_cs", None), ("mpdta", "did_bjs", None), ("mpdta", "did_honest", None),
    ]
    return [{"case_id": dataset+"__"+diag, "dataset": dataset, "diag_id": diag, "expected_rule": expected,
             "real_data": dataset == "mpdta"} for dataset,diag,expected in specifications]


def generate_fixtures(root: Path) -> dict:
    path = root / "tests/stata_fixtures/generate.py"
    module_spec = importlib.util.spec_from_file_location("p2c_stata_fixture_generator", path)
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    return module.generate(root / "cache/stata/fixtures")


def case_specification(case: dict, root: Path) -> dict:
    directory = root / "cache/stata/fixtures"
    dataset, diag = case["dataset"], case["diag_id"]
    roles = {"unit": "unit", "time": "time", "outcome": "y", "treat": "treat",
             "first_treat": "first_treat", "cluster": "unit"}
    params = {}
    if dataset.startswith("iv_"):
        roles = {"outcome": "y", "endog": "d", "instrument": ["z"], "cluster": "cluster"}
        params = {"predetermined_vars": ["x0"]}
    elif dataset.startswith("ssiv"):
        roles.update({"endog": "d", "instrument": ["z"], "cluster": "cluster",
                      "shares_file": str(directory/"shares.csv"), "shocks_file": str(directory/"shocks.csv")})
        params = {"predetermined_vars": ["x0"], "pre_period": 2, "exposure_period": 3,
                  "shock_period": 3, "industry_id": "shock", "share_var": "share", "shock_var": "g"}
    elif dataset == "mpdta":
        roles = {"unit": "countyreal", "time": "year", "outcome": "lemp", "first_treat": "first_treat", "cluster": "countyreal"}
        params = {"pretrends": 2, "post_periods": 2}
    if dataset.endswith("balance_joint"):
        params["predetermined_vars"]=["x0","x_bad"]
    return {"data_file": str(directory/(dataset+(".dta" if dataset=="mpdta" else ".csv"))), "roles": roles, "params": params}


def assess(case: dict, result: dict, truth: dict) -> tuple[bool, list[str]]:
    values, diagnostic = result["values"], case["diag_id"]
    checks=[]
    required_outputs=set(load_diagnostics()[diagnostic].outputs)
    if required_outputs-set(values):
        checks.append("Missing registered outputs: "+", ".join(sorted(required_outputs-set(values))))
    expected=case["expected_rule"]
    if expected is not None and result["status"] != expected:
        checks.append(f"rule {result['status']} != expected {expected}")
    if not case["real_data"]:
        data_truth=truth.get(case["dataset"],truth.get("ssiv",{}))
        if diagnostic in {"did_cs", "did_bjs"}:
            if values.get("att") is None or abs(values["att"]-data_truth["att"])>.1:
                checks.append("ATT differs from finite-sample truth by more than .1")
        if diagnostic == "did_twfe" and abs(values["beta"]-data_truth["att"])<1:
            checks.append("designed TWFE bias was not recovered")
        if diagnostic == "did_bacon" and case["dataset"] == "did_clean" and values["weight_late_vs_early"]<=.2:
            checks.append("bad-comparison weight did not exceed .2")
        if diagnostic in {"iv_2sls", "ssiv_shock_level"}:
            key = "beta_2sls" if diagnostic == "iv_2sls" else "beta"
            if values.get(key) is None or abs(values[key]-data_truth["beta"])>.1:
                checks.append("IV estimate differs from truth by more than .1")
        if diagnostic == "ssiv_shock_level" and abs(values["eff_n_shocks"]-truth["ssiv"]["eff_n_shocks"])>1e-6:
            checks.append("effective shock count differs from direct HHI")
        if diagnostic == "ssiv_pretrend" and (abs(values["pre_coef"])>1e-10 or values["pre_p"]<.999999):
            checks.append("Centered pretrend coefficient/p-value identity failed")
        if diagnostic == "ssiv_rotemberg":
            if abs(values.get("alpha_sum",0)-1)>1e-8 or abs(values.get("weighted_iv_beta",0)-truth["ssiv"]["beta"])>.1:
                checks.append("Rotemberg weight identity or weighted IV truth failed")
        if diagnostic == "iv_ar" and case["dataset"]=="iv_weak" and values.get("ar_ci_bounded")!=0:
            checks.append("weak-IV AR set is not unbounded")
        if diagnostic == "iv_ar" and case["dataset"] in {"iv_strong","iv_weak"}:
            a,b,c=(values.get(name) for name in ("ar_quad_a","ar_quad_b","ar_quad_c"))
            if any(value is None for value in (a,b,c)):
                checks.append("Missing analytic AR quadratic")
            elif case["dataset"]=="iv_strong":
                low,high=values["ar_ci_lo"],values["ar_ci_hi"]
                if low is None or high is None or not low<=data_truth["beta"]<=high:
                    checks.append("Strong-IV AR interval does not cover truth")
                elif max(abs(a*value**2+b*value+c) for value in (low,high))>1e-7:
                    checks.append("Reported AR endpoints do not solve the acceptance quadratic")
            elif a>=0 or any(a*value**2+b*value+c>0 for value in (-1e8,1e8)):
                checks.append("Unbounded AR result is not certified by both tails")
    return not checks, checks


def validate_case(case: dict, config, truth: dict, *, resume=True) -> dict:
    root = config.paths.taxonomy.parent.parent
    work = root / "cache/stata/validation" / case["case_id"]
    spec = case_specification(case, root)
    rendered = render_text(case["diag_id"], spec, work, root=root)
    source_paths = [Path(spec["data_file"])] + [Path(value) for key,value in spec["roles"].items() if key.endswith("_file")]
    inputs = {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in source_paths}
    fingerprint = hashlib.sha256((rendered+json.dumps(inputs, sort_keys=True)).encode("utf-8")).hexdigest()
    state = work / "validation_state.json"
    output = work / "results" / (case["diag_id"]+".csv")
    catalog = load_diagnostics(root/"specs/diagnostics_v1.yaml")
    if resume and state.exists() and output.exists():
        try:
            stored = json.loads(state.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            stored = {}
        if stored.get("fingerprint") == fingerprint and stored.get("validation_status") == "passed":
            try:
                result = read_result(output, catalog[case["diag_id"]].pass_rule)
                valid, failures = assess(case, result, truth)
                if valid:
                    return stored | {"resumed": True}
            except (ValueError, OSError):
                pass  # Regenerate a corrupt result rather than treating it as success.
    path = render_do(case["diag_id"], spec, work, root=root)
    process = run_do(path, exe=config.stata.exe, timeout=config.stata.timeout_seconds)
    record = {**case, "fingerprint": fingerprint, "resumed": False, "process": process,
              "validation_status": "failed", "result": None, "failures": []}
    if process["status"] == "passed" and output.exists():
        result = read_result(output, catalog[case["diag_id"]].pass_rule)
        valid, failures = assess(case, result, truth)
        record.update({"result": result, "validation_status": "passed" if valid else "failed", "failures": failures})
    else:
        record["failures"] = ["Stata failed or did not produce its standardized result CSV"]
    record["inputs_unchanged"] = all(hashlib.sha256(path.read_bytes()).hexdigest()==digest for path,digest in ((Path(name),digest) for name,digest in inputs.items()))
    if not record["inputs_unchanged"]:
        record["validation_status"] = "failed"
        record["failures"].append("Source data changed")
    pending=state.with_suffix(".json.part")
    try:
        pending.write_text(json.dumps(record, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        pending.replace(state)
    finally:
        pending.unlink(missing_ok=True)
    return record


def run_validation(config, *, limit: int | None = None, dry_run=False) -> dict:
    if limit is not None and limit<0:
        raise ValueError("limit must be nonnegative")
    selected=cases()[:limit]
    if dry_run or not selected:
        return {"dry_run": dry_run, "cases": selected, "failed": 0}
    root=config.paths.taxonomy.parent.parent
    fixture=generate_fixtures(root)
    results=[]
    report_path=config.paths.reports/'T08_validation.json'
    for case in selected:
        record=validate_case(case,config,fixture['truth'])
        results.append(record)
        config.paths.reports.mkdir(parents=True,exist_ok=True)
        report_path.write_text(json.dumps({'cases':results},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(f"Stata validation {case['case_id']}: {record['validation_status']}",flush=True)
    report={'cases':results,'failed':sum(item['validation_status']!='passed' for item in results),'passed':sum(item['validation_status']=='passed' for item in results)}
    report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return {'report':str(report_path),'passed':report['passed'],'failed':report['failed'],'cases':len(results)}

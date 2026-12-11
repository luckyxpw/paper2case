"""Execution tools: validated plans, registered templates and audited results.

No inference is performed here. Only files declared by a generated manifest can
be run; every accepted CSV is bound to the script, plan and input fingerprints.
"""

import hashlib
import contextlib
import io
import json
import re
import shutil
from pathlib import Path

from p2c.config import project_root
from p2c.schemas import AnalysisPlan
from p2c.stata.catalog import load_diagnostics
from p2c.stata.render import names, path_string, render_text, PLAN_PARAMS, COMMON_PARAMS
from p2c.stata.rules import read_result
from p2c.stata.runner import run_do
from p2c.stata.packages import SOURCES, prepare_sources
from p2c.taxonomy import load_taxonomy

NOTICE = "诊断通过 ≠ 识别成立。规则仅检查所列统计量，不证明平行趋势、排他性或冲击外生性。"
UNAVAILABLE = "未检测到 Stata：已生成 do-file，可以手动运行"
ESTIMATOR_HANDLING = {
    ("did_cs", "DID-TWFE-STAGGERED"): "用 csdid 分组—时期 ATT 替代交错处理 TWFE 的比较与加权",
    ("ssiv_shock_level", "SSIV-INFERENCE"): "使用 BHJ 冲击层面的 robust 标准误；以冲击近似独立为条件",
    ("ssiv_shock_level", "SSIV-INCOMPLETE-SHARES"): "在 ssaggregate 残差化时控制各地区的基期份额和",
}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value) -> None:
    text = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n"
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_suffix(path.suffix+".part")
    pending.write_text(text, encoding="utf-8")
    pending.replace(path)


def ledger_motifs(markdown: str) -> set[str]:
    """Only actual ledger table rows count, never surrounding prose or sources."""
    valid = {m.id for m in load_taxonomy().motifs}
    return {cells[0].strip(" `*") for line in markdown.splitlines() if line.lstrip().startswith("|")
            and len(cells := line.strip().strip("|").split("|")) >= 10
            and cells[0].strip(" `*") in valid}


def list_diagnostics(design: str, motif_ids: list[str] | None = None) -> dict:
    if design not in {"DID", "IV", "SSIV"}:
        raise ValueError("design must be DID, IV or SSIV")
    allowed = {m.id for m in load_taxonomy().motifs_for(design)}
    if set(motif_ids or []) - allowed:
        raise ValueError("Unknown or incompatible motifs")
    rows = []
    for template in load_diagnostics().values():
        if template.design != design:
            continue
        if motif_ids and template.kind != "main" and not template.covered_motifs & set(motif_ids):
            continue
        rows.append(template.model_dump() | {
            "accepted_params": sorted(PLAN_PARAMS.get(template.id,set()) | COMMON_PARAMS),
            "param_types": {"horizons":"nonempty array of integer event times, e.g. [0, 1]; omit for all retained treated observations"} if template.id=="did_bjs" else {},
            "implemented": (project_root()/"templates/stata"/(template.id+".do")).is_file()})
    return {"design": design, "templates": rows,
            "plan_schema": AnalysisPlan.model_json_schema(),
            "notes": [NOTICE, "未实现的 optional 模板不可自动执行。一次 outcome 一个模板实例。",
                      "角色文件须位于研究目录 data/；主数据为排除份额/冲击表后的唯一 CSV/DTA。",
                      "params_required 之外：balance 模板需 predetermined_vars；仅支持单期冲击、数值行业 ID。",
                      "DID control_group 枚举为 nevertreated / notyettreated；main.params 与每个 diagnostic.params 分别填写。",
                      "多工具情形未做全局 AR 判定；有限网格不认证无界性。"]}


def load_plan(plan_path: Path) -> tuple[AnalysisPlan, Path]:
    path = Path(plan_path).resolve()
    workdir = path.parent
    if path.name != "plan.json" or workdir.parent.name != "paper2case_outputs":
        raise ValueError("Use paper2case_outputs/<slug>/plan.json")
    ledger = workdir/"ledger.md"
    plan = AnalysisPlan.model_validate(json.loads(path.read_text(encoding="utf-8-sig")),
                                      context={"ledger_motifs": ledger_motifs(ledger.read_text(encoding="utf-8-sig"))})
    if workdir.name != plan.slug:
        raise ValueError("Plan slug must match its directory")
    return plan, workdir


def data_files(plan: AnalysisPlan, workdir: Path) -> tuple[Path, dict]:
    directory = (workdir/"data").resolve()
    roles = plan.roles.model_dump(exclude_none=True)
    auxiliary = set()
    for key in ("shares_file", "shocks_file"):
        if not roles.get(key):
            continue
        supplied = Path(roles[key])
        path = (supplied if supplied.is_absolute() else
                directory/supplied if len(supplied.parts)==1 else workdir/supplied).resolve()
        if not path.is_relative_to(directory) or path.suffix.lower() not in {".csv", ".dta"}:
            raise ValueError(f"{key} must be a CSV/DTA inside data/")
        if not path.is_file():
            raise ValueError(f"Missing data: {path}")
        auxiliary.add(path)
        roles[key] = str(path)
    candidates = [p.resolve() for p in directory.iterdir()
                  if p.is_file() and p.suffix.lower() in {".csv", ".dta"} and p.resolve() not in auxiliary]
    if len(candidates) != 1 or not candidates[0].is_relative_to(directory):
        raise ValueError("data/ must contain exactly one main CSV/DTA besides the declared auxiliary tables")
    return candidates[0], roles


def _validate_inputs(record: dict, workdir: Path) -> None:
    if digest(workdir/"plan.json") != record["plan_sha256"]:
        raise ValueError("Plan changed; render_do_files again")
    for name, expected in record["inputs"].items():
        path = Path(name)
        if not path.is_file() or digest(path) != expected:
            raise ValueError("Input changed; render_do_files again")


def _ssiv_checks(roles: dict, params: dict, workdir: Path) -> str:
    """Validate the long-share contract without changing originals."""
    unit = names(roles["unit"], multiple=False)
    industry = names(params["industry_id"], multiple=False)
    share = names(params["share_var"], multiple=False)
    shock = names(params["shock_var"], multiple=False)
    commands = ["preserve"]
    for role, filename in (("shares_file", "datacheck_shares"), ("shocks_file", "datacheck_shocks")):
        source = Path(roles[role]); copy = workdir/"work"/(filename+source.suffix)
        commands += [f'copy "{path_string(source)}" "{path_string(copy)}", replace',
                     (f'import delimited using "{path_string(copy)}", clear varnames(1) asdouble'
                      if copy.suffix.lower() == ".csv" else f'use "{path_string(copy)}", clear')]
        if role == "shares_file":
            commands += [f"isid {unit} {industry}", f"confirm numeric variable {industry}",
                         f"assert {share}>=0 & {share}<."]
        else:
            commands += [f"isid {industry}", f"confirm numeric variable {industry}", f"assert {shock}<."]
    return "\n".join(commands+["restore"])


def _esttab_commands(diag: str, outcome: str, source: Path, table: Path) -> str:
    # Matrix mode formats the original CSV statistics, preserving the template's
    # p value and CI instead of recomputing an approximation from b and V.
    stat = {"did_cs":"att", "did_twfe":"beta", "iv_2sls":"beta_2sls", "ssiv_shock_level":"beta"}[diag]
    return f'''\npreserve
import delimited using "{path_string(source)}", clear varnames(1) asdouble
keep if stat=="{stat}"
assert _N==1
mkmat value se p ci_lo ci_hi n, matrix(_p2c_main_table)
matrix colnames _p2c_main_table = estimate se p ci_lo ci_hi N
matrix rownames _p2c_main_table = {names(outcome, multiple=False)}
esttab matrix(_p2c_main_table, fmt(8)) using "{path_string(table)}", replace md nonumbers nomtitles
restore
'''


def render_do_files(plan_path: str | Path, *, limit: int | None = None, dry_run=False) -> dict:
    if limit is not None and limit < 0:
        raise ValueError("limit must be nonnegative")
    if limit == 0:
        return {"status": "skipped", "jobs": []}
    plan, workdir = load_plan(Path(plan_path))
    data, roles = data_files(plan, workdir)
    files = [data]+[Path(roles[k]) for k in ("shares_file", "shocks_file") if roles.get(k)]
    inputs = {str(path): digest(path) for path in files}
    jobs = []; texts = {}
    selections = [(plan.main.template_id, plan.main.params, "main", [])]+[
        (d.diag_id, d.params, "diagnostic", [m.value for m in d.motif_ids]) for d in plan.diagnostics]
    # Render all texts before mutating the output directory, including dry runs.
    setup = render_text("00_setup", {"params": {}}, workdir)
    jobs.append({"key": "setup", "diag_id": "00_setup", "do": "do/00_setup.do", "result": None, "motif_ids": []})
    texts["do/00_setup.do"] = setup
    for number, outcome in enumerate(plan.roles.outcome):
        suffix = "" if len(plan.roles.outcome) == 1 else "__"+outcome
        spec_roles = dict(roles, outcome=outcome)
        params = plan.main.params
        check = render_text("01_datacheck", {"data_file": str(data), "roles": spec_roles, "params": params}, workdir)
        if plan.design == "SSIV":
            check = check.replace("describe\n", _ssiv_checks(roles, params, workdir)+"\ndescribe\n", 1)
        path = f"do/01_datacheck{suffix}.do"
        result = f"results/01_datacheck{suffix}.csv"
        check = check.replace("/01_datacheck.csv", f"/01_datacheck{suffix}.csv")
        jobs.append({"key": "datacheck"+suffix, "diag_id": "01_datacheck", "do": path, "result": result, "outcome": outcome, "motif_ids": []})
        texts[path] = check
        for i, (diag, params, kind, motifs) in enumerate(selections):
            path = f"do/10_main{suffix}.do" if kind == "main" else f"do/{20+i:02d}_diag_{diag}{suffix}.do"
            result = f"results/{diag}{suffix}.csv"
            text = render_text(diag, {"data_file": str(data), "roles": spec_roles, "params": params}, workdir)
            text = text.replace(f"/{diag}.csv", f"/{diag}{suffix}.csv")
            job = {"key": diag+suffix, "diag_id": diag, "do": path, "result": result,
                   "kind": kind, "outcome": outcome, "motif_ids": motifs}
            if kind == "main":
                job["table"] = "results/main_"+outcome+".md"
                text += _esttab_commands(diag,outcome,workdir/result,workdir/job["table"])
            jobs.append(job)
            texts[path] = text
    selected = jobs if limit is None else jobs[:limit]
    for job in selected:
        job["do_sha256"] = hashlib.sha256(texts[job["do"]].encode("utf-8")).hexdigest()
    manifest = {"version": 1, "plan_sha256": digest(workdir/"plan.json"), "inputs": inputs, "jobs": selected}
    if not dry_run:
        for folder in ("do", "work", "results", "logs"):
            (workdir/folder).mkdir(parents=True, exist_ok=True)
        for job in selected:
            target = workdir/job["do"]
            if not target.exists() or digest(target) != job["do_sha256"]:
                target.write_text(texts[job["do"]], encoding="utf-8", newline="")
        write_json(workdir/"work/execution_manifest.json", manifest)
    return {"status": "dry_run" if dry_run else "rendered", "workdir": str(workdir), "jobs": selected,
            "roles": roles, "data_file": str(data), "notice": NOTICE}


def _manifest(workdir: Path) -> dict:
    record = json.loads((workdir/"work/execution_manifest.json").read_text(encoding="utf-8"))
    _validate_inputs(record, workdir)
    return record


def _prepare_missing_packages(workdir: Path, exe, timeout: float) -> list[str]:
    """Probe Stata's real ado path; fetch only missing verified package sources."""
    root = project_root()
    (root/"cache/stata/ado/plus").mkdir(parents=True, exist_ok=True)
    commands = ["version 17", f'sysdir set PLUS "{path_string(root/"cache/stata/ado/plus")}"']
    for name in SOURCES:
        check = "findfile lmoremata.mlib" if name == "moremata" else "which "+("mvnormalden" if name == "mvtnorm" else name)
        commands += ["capture "+check, f'display "P2C_PACKAGE {name} " _rc']
    probe = workdir/"work/package_probe.do"
    probe.write_text("\n".join(commands)+"\n", encoding="utf-8")
    result = run_do(probe, exe=exe, timeout=timeout)
    if result["status"] != "passed":
        raise ValueError("Stata package probe failed; inspect work/package_probe.log")
    log = probe.with_suffix(".log").read_text(encoding="utf-8", errors="replace")
    found = {m.group(1) for m in re.finditer(r"(?m)^P2C_PACKAGE (\w+)\s+0\s*$", log)}
    missing = [name for name in SOURCES if name not in found]
    # MCP stdout is a protocol stream, not a progress console.
    with contextlib.redirect_stdout(io.StringIO()):
        prepare_sources(root/"cache/stata/sources", packages=missing)
    return missing


def _signature(record: dict, job: dict) -> str:
    return hashlib.sha256(json.dumps({"inputs": record["inputs"], "plan": record["plan_sha256"],
                                     "job": job}, sort_keys=True).encode("utf-8")).hexdigest()


def run_stata(do_path: str | Path, timeout: float = 600, *, exe: Path | None = None,
              limit: int | None = None, dry_run=False) -> dict:
    path = Path(do_path).resolve()
    workdir = path.parent.parent
    record = _manifest(workdir)
    job = next((j for j in record["jobs"] if (workdir/j["do"]).resolve() == path), None)
    if not job or path.parent != workdir/"do" or digest(path) != job["do_sha256"]:
        raise ValueError("Only unchanged do-files from render_do_files can run automatically; mark custom code [非模板]")
    state_path = workdir/"logs"/(path.stem+".json")
    signature = _signature(record, job)
    output = workdir/job["result"] if job["result"] else None
    if not dry_run and state_path.exists():
        state = json.loads(state_path.read_text(encoding="utf-8"))
        table = workdir/job["table"] if job.get("table") else None
        table_ok = table is None or table.is_file() and digest(table) == state.get("table_sha256")
        if output and table_ok and state.get("signature") == signature and state.get("status") == "passed" and output.is_file() and digest(output) == state.get("result_sha256"):
            return state | {"resumed": True}
    if job.get("kind") in {"main", "diagnostic"} and not dry_run and limit != 0:
        for prerequisite in (j for j in record["jobs"] if j["diag_id"] in {"00_setup", "01_datacheck"}):
            state = workdir/"logs"/(Path(prerequisite["do"]).stem+".json")
            previous = json.loads(state.read_text(encoding="utf-8")) if state.exists() else {}
            if previous.get("status") != "passed" or previous.get("signature") != _signature(record, prerequisite):
                raise ValueError("Run successful data checks and 00_setup before main/diagnostics")
    if output and not dry_run and limit != 0:
        output.unlink(missing_ok=True)
    try:
        missing = (_prepare_missing_packages(workdir, exe, timeout)
                   if job["diag_id"] == "00_setup" and not dry_run and limit != 0 else None)
        result = run_do(path, exe=exe, timeout=timeout, limit=limit, dry_run=dry_run)
    except FileNotFoundError:
        return {"status": "unavailable", "message": UNAVAILABLE, "do_path": str(path)}
    result.update(signature=signature, key=job["key"], resumed=False)
    if missing is not None:
        result["missing_packages_before"] = missing
    if not dry_run and limit != 0:
        _validate_inputs(record, workdir)
        if result["status"] == "passed" and output and not output.is_file():
            result.update(status="failed", message="Stata did not produce the registered CSV")
        result["result_sha256"] = digest(output) if output and output.is_file() and result["status"] == "passed" else None
        if job.get("table"):
            table = workdir/job["table"]
            result["table_sha256"] = digest(table) if table.is_file() and result["status"] == "passed" else None
            if not result["table_sha256"]:
                result.update(status="failed",message="Main esttab table missing")
        log = path.with_suffix(".log")
        if log.is_file():
            shutil.copyfile(log, workdir/"logs"/log.name)
        write_json(state_path, result)
    return result


def _accepted_result(workdir: Path, record: dict, job: dict, rule) -> dict:
    output = workdir/job["result"]
    state = workdir/"logs"/(Path(job["do"]).stem+".json")
    script = workdir/job["do"]
    if not script.is_file() or digest(script) != job["do_sha256"]:
        return {"status": "na", "values": {}, "rows": [], "reason": "脚本已变化，须重新生成并执行"}
    if not output.is_file() or not state.is_file():
        return {"status": "na", "values": {}, "rows": [], "reason": "未执行或缺少结果"}
    audit = json.loads(state.read_text(encoding="utf-8"))
    if audit.get("signature") != _signature(record, job) or audit.get("status") != "passed" or audit.get("result_sha256") != digest(output):
        return {"status": "na", "values": {}, "rows": [], "reason": "结果未通过执行指纹核验"}
    if job.get("table") and (not (workdir/job["table"]).is_file() or audit.get("table_sha256") != digest(workdir/job["table"])):
        return {"status": "na", "values": {}, "rows": [], "reason": "esttab 主表缺失或已修改"}
    parsed = read_result(output, rule)
    if not parsed["rows"] or any(row["diag_id"] != job["diag_id"] for row in parsed["rows"]):
        raise ValueError("Result diagnostic does not match its registered job")
    return parsed


def check_results(workdir: str | Path, *, limit: int | None = None, dry_run=False) -> dict:
    if limit == 0:
        return {"status": "skipped", "checks": []}
    directory = Path(workdir).resolve()
    plan, _ = load_plan(directory/"plan.json")
    record = _manifest(directory)
    catalog = load_diagnostics()
    jobs = [j for j in record["jobs"] if j["diag_id"] in catalog]
    if limit is not None:
        if limit < 0:
            raise ValueError("limit must be nonnegative")
        jobs = jobs[:limit]
    checks = [{**job, **_accepted_result(directory, record, job, catalog[job["diag_id"]].pass_rule),
               "pass_rule": catalog[job["diag_id"]].pass_rule,
               "rule_tests": catalog[job["diag_id"]].rule_tests,
               "handled_by_estimator": catalog[job["diag_id"]].handled_by_estimator if job.get("kind") == "main" else []}
              for job in jobs]
    mapped = {}
    handled = {}
    # Main templates can diagnose motifs too, but never invent a mapping for a
    # motif the ledger does not contain. The plan diagnostics have explicit links.
    present = ledger_motifs((directory/"ledger.md").read_text(encoding="utf-8-sig"))
    for item in checks:
        template = catalog[item["diag_id"]]
        requested = set(item["motif_ids"]) if item.get("kind") == "diagnostic" else present
        motifs = requested & set(template.rule_tests) & present
        for motif in motifs:
            mapped.setdefault(motif, []).append(item)
        if item.get("kind") == "main":
            for motif in set(template.handled_by_estimator) & present:
                handled.setdefault(motif, []).append(item)
    statuses = {}
    for motif in present:
        if motif in handled:
            main_items = handled[motif]
            complete = ({i["outcome"] for i in main_items} == set(plan.roles.outcome)
                        and all(i["rows"] for i in main_items))
            methods = "; ".join(dict.fromkeys(i["diag_id"]+"："+ESTIMATOR_HANDLING.get(
                (i["diag_id"],motif),catalog[i["diag_id"]].method) for i in main_items))
            statuses[motif] = ("已处理（估计量或设定）；"+methods+"；不以 pass_rule 判定，不证明识别假设"
                               if complete else "待定；主估计尚无完整有效结果："+methods)
            continue
        items = mapped.get(motif, [])
        label = ("未通过" if any(i["status"] == "failed" for i in items) else
                 "通过" if items and all(i["status"] == "passed" for i in items) else "待定")
        detail = "; ".join(i["diag_id"]+"["+i["outcome"]+"] "+i["status"]+" "+
                           ", ".join(f"{k}={v:.8g}" if isinstance(v, (float,int)) else f"{k}=na"
                                     for k,v in i["values"].items()) for i in items)
        statuses[motif] = label+("；"+detail if detail else "；无可自动判定的模板结果")
    ledger_path = directory/"ledger.md"
    before = ledger_path.read_text(encoding="utf-8-sig")
    lines = []
    for line in before.splitlines():
        cells = line.strip().strip("|").split("|")
        motif = cells[0].strip(" `*")
        if line.lstrip().startswith("|") and len(cells) >= 10 and motif in statuses:
            cells[-1] = " "+statuses[motif]+" "
            line = "|"+"|".join(cells)+"|"
        lines.append(line)
    after = "\n".join(lines)+"\n"
    report = ["# 分析执行报告", "", plan.estimand, "", NOTICE, "", "## 主结果", "",
              "| 模板 | 结果变量 | 统计量 | 数值 | 标准误 | p | 置信区间 | N |", "|---|---|---|---|---|---|---|---|"]
    for item in checks:
        if item.get("kind") == "main":
            report += [f"| {item['diag_id']} | {item['outcome']} | {row['stat']} | {row['value']} | {row['se']} | {row['p']} | [{row['ci_lo']}, {row['ci_hi']}] | {row['n']} |" for row in item["rows"]]
    for item in checks:
        if item.get("kind") == "main" and item.get("table") and item["rows"]:
            report += ["", "### esttab 主表："+item["outcome"], "", (directory/item["table"]).read_text(encoding="utf-8").strip()]
    report += ["", "## 诊断与自动规则", "", "| 模板 | 结果变量 | 规则 | 判定 | 规则检验的母题 | 数值 |", "|---|---|---|---|---|---|"]
    for item in checks:
        report += [f"| {item['diag_id']} | {item['outcome']} | {item['pass_rule'] or '仅报告'} | {item['status']} | {', '.join(item['rule_tests']) or '无'} | "+
                   "; ".join(f"{k}={v}" for k,v in item["values"].items())+" |"]
    report += ["", "## 台账状态与仍需判断的威胁", "", *[f"- {motif}: {statuses[motif]}" for motif in sorted(statuses)], "",
               "通过只指上述统计诊断；未检验的识别假设仍需论证。待定包含缺少数据、未运行、描述性输出或无法判定。",
               "已处理（估计量或设定）只表示已实际运行的主估计量/设定处理了对应问题，处理方式列在各母题状态中；该状态不由 pass_rule 判定，不等于统计检验通过或识别成立。诊断模板的 handled_by_estimator 不生效。",
               "主结果和诊断可能针对不同 estimand（如总体 ATT 与事件时间 0）；不要直接混作同一个效应。",
               "SSIV 单期冲击推断依赖冲击近似独立；有效冲击数通过不证明冲击外生。多工具情形未做全局 AR 判定。",
               "数据检查和数值计算只在 work/ 副本进行，data/ 原件已核对 SHA-256。",
               "平衡检验不把被检验的处理前变量同时作为自身控制变量；其他控制和份额和控制照常保留。",
               "主表由 esttab 的矩阵模式导出，逐项使用模板标准化 CSV 的原始估计、se、p、CI、N；不重新近似计算显著性。完整数值和运行记录见 results/、logs/。", ""]
    markdown = "\n".join(report)
    if not dry_run:
        snapshot = directory/"work/ledger_before_execution.md"
        if not snapshot.exists():
            snapshot.write_text(before, encoding="utf-8")
        ledger_path.write_text(after, encoding="utf-8")
        (directory/"report.md").write_text(markdown, encoding="utf-8")
        write_json(directory/"results/checks.json", {"checks": checks, "statuses": statuses, "notice": NOTICE})
    return {"status": "checked", "checks": checks, "statuses": statuses, "report_path": str(directory/"report.md"),
            "ledger_path": str(ledger_path), "notice": NOTICE, "inputs_unchanged": True}

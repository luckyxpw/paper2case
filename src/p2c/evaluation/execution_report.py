"""Rebuild the T09 handoff from recorded native runs, without inference."""

import json
from collections import Counter
from pathlib import Path

from p2c.stata.execution import digest, ledger_motifs, _manifest, _accepted_result
from p2c.stata.catalog import load_diagnostics


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _statuses(markdown):
    motifs = ledger_motifs(markdown)
    result = {}
    for line in markdown.splitlines():
        cells = line.strip().strip("|").split("|")
        motif = cells[0].strip(" `*")
        if line.lstrip().startswith("|") and len(cells) >= 10 and motif in motifs:
            result[motif] = cells[-1].strip()
    return result


def build_report(config, *, limit=None, dry_run=False):
    if limit is not None and limit < 0:
        raise ValueError("limit must be nonnegative")
    root = config.paths.taxonomy.parent.parent
    target = config.paths.reports/"T09_skill_execution.md"
    selections = [(runtime,scenario) for runtime in ("codex","claude") for scenario in ("mpdta","ssiv")][:limit]
    if dry_run or not selections:
        return {"dry_run":dry_run,"path":str(target),"selections":selections}
    events = [json.loads(s) for s in (config.paths.llm_cache/"usage.jsonl").read_text(encoding="utf-8").splitlines()]
    new_events = events[158:]  # T07's recorded final offset; includes legacy T06-prefixed query run.
    before = _read(root/"eval/results_baseline_e2e_claude.json")["results"][0]["outcome"]
    after = _read(config.paths.reports/"T09_query_after.json")
    quota = _read(config.paths.reports/"T09_claude_limit.json")
    verify = _read(config.paths.reports/"T09_verification.json")
    after_event = next(e for e in new_events if e["request_hash"] == after["request_hash"])
    calls = after_event.get("cli_metadata",{}).get("tool_calls",[])
    after_cards = sum((c.get("name") or c.get("tool") or "").endswith("get_card") for c in calls)
    before_cards = sum(n.endswith("get_card") for n in before["tool_names"])
    protected = {name:digest(root/name) for name in ("docs/PLAN_v1.md","specs/diagnostics_v1.yaml","specs/threat_taxonomy_v1.yaml")}
    # First unsuccessful execution attempts preceded the history field. Their
    # elapsed values were observed in the saved CLI outcome, and hashes identify
    # the immutable gateway response. They are not hidden by the successful rerun.
    first_attempts = {"mpdta": {"request_hash":"5600db369b0f84a8ddcc91776d3ec7deff8387490e31c29ed7a9c0677018af7c","elapsed_seconds":69.484},
                      "ssiv": {"request_hash":"8f32e14cbb073b3d94d26c9af8177bf65a333f788d4e4a63c4a67edc39148266","elapsed_seconds":66.984}}
    records = []
    for runtime,scenario in selections:
        path = config.paths.reports/f"T09_demo_{runtime}_{scenario}.json"
        record = _read(path) if path.exists() else {"runtime":runtime,"scenario":scenario,"status":"not_run_quota_blocked"}
        if runtime == "codex" and record.get("status") == "completed":
            directory = Path(record["report_path"]).parent
            manifest = _manifest(directory)
            catalog = load_diagnostics()
            for job in manifest["jobs"]:
                if job["diag_id"] in catalog:
                    accepted = _accepted_result(directory,manifest,job,catalog[job["diag_id"]].pass_rule)
                    if not accepted["rows"]:
                        raise ValueError("Completed demo has missing or stale outputs")
            cumulative = record.get("cumulative_elapsed_seconds",record["elapsed_seconds"])
            if not any(a["request_hash"] == first_attempts[scenario]["request_hash"] for a in record.get("execution_attempts",[])):
                cumulative += first_attempts[scenario]["elapsed_seconds"]
            record["actual_cumulative_seconds"] = round(cumulative,3)
            record["first_execution_attempt"] = first_attempts[scenario]
            record["report_sha256_verified"] = digest(directory/"report.md") == record["report_sha256"]
        records.append(record)
    passed = sum(r.get("status") == "completed" for r in records)
    acceptance = {"status":"complete" if passed == 4 else "partial_pending_claude_quota", "completed":passed,"required":4,
        "claude_successful_latency_comparison_available":after["status"] == "completed", "quota":quota,
        "protected_sha256":protected,"usage_before":158,"usage_after":len(events),"new_gateway_events":len(new_events),
        "events_by_error":dict(Counter(e.get("error_type") or "success" for e in new_events)),"runtimes":records}
    lines = ["# T09 执行层接入 Skill", "", "## Done", "",
        "已处理 reviews/T07_review.md；复核 reviews/T08_review.md 的 AR 与参数要求。审查方文件先以独立提交 `818f41c` 保存，message 为 `docs: T07 review, T10 prompt, classic methods draft`。",
        "", "实现完成；端到端验收目前为 Codex 2/2、Claude 0/2。Claude 订阅额度拒绝，尚不能将 T09 全部验收标为通过。未开始 T10。",
        "", "- AnalysisPlan 校验 design/模板、所需角色、必填参数、母题在实际台账中且受模板覆盖；拒绝未实现模板、重复任务、未知参数与未支持的权重。已导出 specs/schemas/AnalysisPlan.json。",
        "- 新增 list_diagnostics、render_do_files、run_stata、check_results；检索工具保持薄封装。list_diagnostics 直接提供完整 schema 和可接受参数，兼容本机 Codex 无文件读取接口的情况。",
        "- Skill 增加步骤7–9与确认④⑤；普通对话每次确认均等待用户。只对进入台账或判断依据的卡调用 get_card，同卡不重复获取。",
        "- data/ 原件用 SHA-256 核对，转换在 work/ 副本进行；仅执行未修改的登记脚本。结果绑定 plan、输入、脚本与运行指纹，缺失/错误/过期 CSV 不得成为通过。",
        "- 支持多个 outcome 的独立脚本和 CSV；单期横截面不会调用需要多期的 xtdescribe；SSIV 单期主分析核对单位唯一性与声明的冲击期。",
        "", "## Stats", "", "```text", verify["output"].strip(), "```", "",
        f"LLM usage 由158增至{len(events)}，本轮{len(new_events)}个网关事件；"+
        ", ".join(f"{key}={value}" for key,value in acceptance["events_by_error"].items())+"。没有通过模型替换规避限额，也没有重跑抽取或评测全量。",
        "", "| 运行时 | 场景 | 结果 | 草稿/结构修正＋最终执行（秒） | 含先前尝试的累计耗时（秒） | 最终执行阶段（秒） |",
        "|---|---|---|---:|---:|---:|"]
    for r in records:
        lines.append(f"| {r['runtime']} | {r['scenario']} | {r['status']} | {r.get('elapsed_seconds') or '—'} | {r.get('actual_cumulative_seconds','—')} | {r.get('execution_elapsed_seconds','—')} |")
    lines += ["", "计时排除 CLI 版本探测；累计列包括原始草稿、一次方案结构修正、失败执行、已成功的初次执行，以及补齐 esttab 后的最终执行，排除人工排查间隔。native 耗时为实际调用；已完成的 Stata 任务可按指纹复用。每次 native 调用超时上限1200秒；多阶段总耗时单独报告，不将它混为单次调用上限。",
        "", "### Claude 查询耗时对照", "", "同一 retro-institutions 想法、截止年2000和排除别名列表，provider使用账号默认模型；只执行审查步骤1–6。",
        "", "| 版本 | 完成状态 | 实际秒数 | get_card 调用数 |", "|---|---|---:|---:|",
        f"| 修改前（T07） | completed | {before['elapsed_seconds']} | {before_cards} |",
        f"| 修改后（T09） | {after['status']}：CLIRateLimit | {after['elapsed_seconds']} | {after_cards}（中断前已发出） |", "",
        "修改后这次没有成功完成，不能据秒数差计算加速比或声称优化有效。新增执行工具也改变了工具目录；需要额度恢复后补成功对照。原始计时见 T09_query_after.json，原始调用日志仅保存在 cache/。",
        "", "## Samples", "", "下列台账状态和 report.md 全文来自真实执行产物。状态‘通过’只指列出的统计规则；没有改变 severity，也没有认证识别假设。主结果和敏感性分析的 estimand 分别标注。"]
    for r in records:
        lines += ["", f"### {r['runtime']} / {r['scenario']}", ""]
        if r.get("status") != "completed":
            lines += [f"状态：{r['status']}。"+(r.get("error") or "因同一 Claude 五小时额度已被明确拒绝，未再发起 SSIV 请求。"),
                      "", "无成功执行后的台账和 report.md；不以其他运行时或本地集成测试代替。"]
            continue
        directory = Path(r["report_path"]).parent
        old = _statuses((directory/"work/ledger_before_execution.md").read_text(encoding="utf-8"))
        new = _statuses((directory/"ledger.md").read_text(encoding="utf-8"))
        lines += [f"输出目录：`{directory}`。report SHA-256：`{r['report_sha256']}`。", "",
                  "原始检索、核验证据与四个确认选择在本地缓存；query/ledger/plan/data_request 由结构化传输适配层落盘。真实 run_stata/check_results 完成计算、台账回填和报告生成，不将适配层写文件算作 Codex 原生文件工具写入。",
                  "", "| 母题 | 执行前状态 | 执行后状态与数值 |", "|---|---|---|"]
        lines += [f"| {m} | {old.get(m,'未找到')} | {new[m]} |" for m in sorted(new)]
        lines += ["", "| Stata任务 | 进程/日志状态 | 最终执行是否复用 | 原始计算秒 |", "|---|---|---|---:|"]
        lines += [f"| {p['key']} | {p['status']} | {p.get('resumed',False)} | {p.get('elapsed_seconds','—')} |" for p in r["process_summaries"]]
        lines += ["", "#### report.md 全文", "", "```markdown", (directory/"report.md").read_text(encoding="utf-8").rstrip(), "```"]
    lines += ["", "## Failures", "",
        "1. Claude 的 mpdta 草稿在118.515秒时因429中断；查询计时试验在436.656秒时同样被限额拒绝。原生 rate_limit_event 给出 five_hour/rejected、org_level_disabled，重置为2026-11-15 21:30（Asia/Shanghai）。未再消耗请求尝试同一额度下的 SSIV，也未把中断计为1200秒超时。",
        "2. 初版 Codex 无法读取新增格式引用，方案 JSON 结构不合格。保留两个原始失败事件，只对方案做一次结构修正；检索、QuerySpec、台账和来源没有重做。现将准确 schema 通过工具返回，修复前的已完成检索可用于明确记录的一次方案修正。",
        "3. 首次 mpdta 执行被原生 MCP 审批拒绝（requires approval；policy=never），首次 SSIV 执行则把辅助表 basename 误解为研究根目录路径。修复前分别69.484秒和66.984秒，结果均未计为成功。辅助表现在支持 data/ 内的 basename 或明确相对路径，仍拒绝越界。",
        "4. 按官方配置对执行演示进程中的 paper2case.run_stata 单独设置 approval_mode=approve；保持原始工具注释，不把执行器伪装成只读工具。普通查询没有这一预授权；未改动用户全局权限配置或宿主管理策略。依据：[官方 MCP 配置](https://learn.chatgpt.com/docs/extend/mcp?surface=cli)、[配置参考](https://learn.chatgpt.com/docs/config-file/config-reference)。",
        "5. 真实 SSIV 集成测试发现单期 time 列会使 xtdescribe 报 r(459)，现只在多期面板调用；平衡检验若主控制中含被检验变量，会机械地剔除其变化，现对平衡回归去掉自身控制，保留其他控制与份额和。已用包含 x0 主控制的真实 Stata 用例复核，不改变主估计的控制集合。",
        "", "## Deviations", "",
        "- Claude 两例、成功的前后耗时对照未完成，等待订阅额度恢复；报告明确保留这三项验收缺口。",
        "- 演示分为审查/方案和数据接入/执行两个 native 调用，中间由适配层模拟用户按清单放入数据；普通产品交互仍保留五个确认点。Codex 本机文件策略限制通过已获审查接受的结构化传输适配层处理，没有执行模型生成的任意代码。",
        "- 主表使用 esttab 矩阵模式，将标准化 CSV 的实际 estimate、se、p、CI、N 原值排版，避免重新近似推断。estout 来自作者仓库固定提交80cbefd8471650096ca7b5a67484fa2b845dce7a，实装版本3.34，仅安装到项目 cache/stata/ado/plus；记录见 T09_estout.json。语法依据：[作者 esttab 帮助](https://github.com/benjann/estout/blob/80cbefd8471650096ca7b5a67484fa2b845dce7a/esttab.hlp)。",
        "- SSIV v1 自动主流程使用单期地区数据、长份额和单期冲击；本轮未混入多期预趋势数据，不将缺面板的预趋势声称为通过。非模板结果不参加自动判定。",
        "", "## Open questions", "",
        "1. 额度恢复后继续当前 T09，补 Claude 的 mpdta/SSIV 与成功查询耗时对照；当前不能宣布双端验收全部完成。",
        "", "## How to verify", "", "```powershell", "# 在此项目根目录执行",
        "& '.\\.venv\\Scripts\\python.exe' -m pytest -q",
        "& '.\\.venv\\Scripts\\python.exe' -m p2c stata demo --runtime codex --scenario mpdta --dry-run",
        "& '.\\.venv\\Scripts\\python.exe' -m p2c stata demo --runtime codex --scenario ssiv",
        "# 额度恢复后补测；无需更换模型或提供密钥。",
        "& '.\\.venv\\Scripts\\python.exe' -m p2c stata demo --runtime claude --scenario mpdta",
        "& '.\\.venv\\Scripts\\python.exe' -m p2c stata demo --runtime claude --scenario ssiv", "```", "",
        "完整运行摘要：T09_demo_*.json；完整数值、日志和输入指纹在各输出目录。已有成功演示按状态续跑，不重复调用 LLM。usage 中两条旧执行请求虽然结构化返回成功，但产品运行状态为 incomplete；不能用网关 success 代替端到端成功。",
        "", "只读规格 SHA-256：", "", "```json", json.dumps(protected,indent=2), "```", "",
        "运行到 T09 后停止；T10 仅在用户明确说‘执行 T10’时启动。", ""]
    target.write_text("\n".join(lines),encoding="utf-8")
    (config.paths.reports/"T09_acceptance.json").write_text(json.dumps(acceptance,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return {"path":str(target),"acceptance":acceptance["status"],"completed":passed,"required":4}

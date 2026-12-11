"""Assemble the T06 handoff from real local artifacts, without inference calls."""

import hashlib
import json

from p2c.config import project_root
from p2c.evaluation.cases import read_jsonl,write_json,make_cases
from p2c.evaluation.runner import run_eval,ledger_motifs
from p2c.retrieval.common import load_store
from p2c.retrieval.b_isomorphic import search_isomorphic_threats


def generate_report(config,*,pytest_summary):
    root=project_root()
    cases=read_jsonl(config.paths.eval/"cases_v1.jsonl")
    usage_path=config.paths.llm_cache/"usage.jsonl"
    usage=read_jsonl(usage_path)
    events=[r for r in usage if str(r.get("run_id","")).startswith("T06")]
    gate={}
    for mode,runtime in (("retrieval",None),("e2e","codex"),("e2e","claude")):
        name=mode+("_"+runtime if runtime else "")
        try:run_eval(config,mode=mode,runtime=runtime,limit=3)
        except ValueError as exc:gate[name]=str(exc)
        else:raise AssertionError("Review GATE failed to stop evaluation")
    before=len(read_jsonl(usage_path))
    resume=make_cases(config,limit=3)
    after=len(read_jsonl(usage_path))
    assert before==after and all(c["status"]=="skipped_existing" for c in resume["cases"])
    assert len(cases)==3 and all(c["needs_review"] and c["alias_needs_review"] for c in cases)
    assert "ccie-dp7081" in next(c for c in cases if c["case_id"]=="retro-rainfall")["exclude_paper_ids"]
    store=load_store(config)
    result=search_isomorphic_threats(store,"IV",motif_ids=["IV-EXCLUSION"],threat_text="rainfall income conflict",k=10)
    by_id={c["card_id"]:c for c in store.threat}
    generics=[{"card_id":r["card_id"],"source_design":by_id[r["card_id"]]["design"],"motif_id":r["motif_id"]}
              for r in result["results"] if by_id[r["card_id"]]["card_kind"]=="generic"]
    protected={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in
               [root/"docs/PLAN_v1.md",root/"specs/threat_taxonomy_v1.yaml",root/"specs/diagnostics_v1.yaml"]}
    smokes={}
    for runtime in ("codex","claude"):
        path=config.paths.reports/("T06_smoke_"+runtime+".json")
        smokes[runtime]=json.loads(path.read_text(encoding="utf-8"))
    stats={"pytest":pytest_summary,"usage_lines_before":141,"usage_lines_after":len(usage),
           "new_gateway_events":len(events),"success_events":sum(r["success"] for r in events),
           "failed_events":sum(not r["success"] for r in events),
           "known_usage_sums":{k:sum(r.get(k) or 0 for r in events) for k in
              ("input_tokens","output_tokens","cache_read_input_tokens","cache_creation_input_tokens")},
           "usage_warning":"Sums cover reported values only; timeout usage may be unknown; CLI provider counters have different cache semantics.",
           "case_count":len(cases),"case_resume":resume,"resume_usage_unchanged":before==after,
           "gate":gate,"generic_IV_exclusion":generics,"protected_sha256":protected,"smokes":smokes}
    write_json(config.paths.reports/"T06_verification.json",stats)

    review=["# T06 回溯用例草稿（GATE：待人工核对）","",
            "三条均为 needs_review=true、alias_needs_review=true，尚未跑正式评测。请核对研究计划、gold QuerySpec、gold_motifs、版本年份及别名；核对通过后再将对应标记改为 false。",
            "原文和回复的稳定 paper_id 包含的年份可能晚于本地 PDF 版本年，cutoff 使用已核验的原文版本年。CCIE 完整候选标题/作者保留在本地 alias_evidence_path，不随库分发。",
            "LLM 原稿经执行方删去结果、扩展诊断和现代估计方法建议；原始响应仍在各 request_hash 对应的本地缓存中，post_edit 字段已记录。",""]
    for case in cases:
        review += ["## "+case["case_id"],"",case["idea_text"],"",
                   "- as_of_year："+str(case["as_of_year"]),
                   "- gold_critique_card_id：`"+case["gold_critique_card_id"]+"`",
                   "- gold_motifs："+", ".join(case["gold_motifs"]),
                   "- exclude_paper_ids："+", ".join(case["exclude_paper_ids"]),
                   "- 原文物理页："+str(case["generation"]["physical_pages"]),
                   "- 输入分段说明："+case["generation"].get("opening_selection_note","按分段器选取摘要/引言"),
                   "- CCIE 别名候选明细（本地）：`"+case["alias_evidence_path"]+"`","",
                   "```json",json.dumps(case["gold_query_spec"],ensure_ascii=False,indent=2),"```",""]
    review += ["## 需重点核对","",
               "rainfall 的 gold_motifs 仅有 IV-INSTRUMENT-SPEC，这是现有 CritiqueCard 的实际标签；ANY-DYNAMICS 虽在 Comment ThreatCard 中出现，但没有擅自补进 gold。",
               "机构与堕胎案例 cutoff=2000，来自已核验的工作论文版本；是否希望改用正式发表年属于评测口径决定。",
               "模糊别名会保守包含同一作者、相近标题的其他版本，也可能误匹配；不要仅凭自动分数确认。",""]
    (config.paths.reports/"T06_cases_review.md").write_text("\n".join(review),encoding="utf-8")

    report=["# T06 查询 Skill 与评测框架","",
            "## Done","",
            "已处理 reviews/T05_review.md。审查方文档已先单独提交：3bd5255（含待下载论文清单 DOCX 与审查记录）。本任务在用例核对 GATE 停下，未进入 T07。","",
            "- 单一来源 agent/skills/paper2case/SKILL.md：运行时无关的六步流程、三个普通对话确认点、必填双侧 JEL、A/B/D 与 grep 兜底、按 layer 判断、引用约束、小样本警告、固定台账目录。frontmatter 只有 name 与 description。",
            "- install 支持用户/项目两种 Skill 分发、内容幂等、覆盖前备份；doctor 检查内容与源文件是否一致。已真实安装到两端用户级目录。",
            "- B 的 generic 卡只按本次查询匹配母题和 taxonomy 适用性选择，不受来源论文 design 限制；instance 仍按设计过滤，年份与排除条件继续生效。",
            "- eval/make_cases.py 只给 LLM 原文摘要/引言；批评、预期母题和 gold 标签不进入改写输入。gold 标签随后取实际 CritiqueCard。3 组 verified pairs 已生成。",
            "- original/comment/reply 标题去除版本措辞后进行 token-sort/token-set 模糊匹配，并要求共享作者姓氏或显式清单别名；命中加入排除列表并待人工核对。完整 CCIE 元数据留在 cache/eval_aliases。",
            "- eval/run_eval.py 支持 gold/自动 QuerySpec 的 B-recall@10 与两端 e2e；每次强制案例过滤条件。e2e 从台账表格读取 medium/high 行，不能用正文提及充数；按配置、输入与 KB 指纹断点续跑。",
            "- 所有推理均通过 p2c.llm.LLMClient；新增工具可用的 CLI provider 与抽取 provider 分开，抽取仍禁止工具。运行目录位于仓库外。失败不会自动重复执行有副作用的 agent 回合。",""]
    report += ["## Stats","",f"pytest：`{pytest_summary}`；Skill quick_validate 通过（Windows 以 -X utf8 执行）。",
               f"usage.jsonl：141 → {len(usage)}；本任务 {len(events)} 条网关事件，其中成功 {stats['success_events']}、失败 {stats['failed_events']}。",
               "已知计数合计：`"+json.dumps(stats["known_usage_sums"],ensure_ascii=False)+"`。超时调用的用量可能未知，不把未知写成零；两个 CLI 的 input/cache 口径不作跨端成本换算。订阅调用，无 API key；实际费用未作美元估算。",
               "3 条草稿全部待审；三种正式评测入口均被 GATE 拦截。重跑 make_cases 三条均跳过，usage 行数不变。",""]
    report += ["## Samples","","### 仓库外单例查询","",
               "同一人工构造 DID 想法：2010—2020 年地区分批采用职业培训补贴，拟用 TWFE 估计企业就业，关注趋势、提前反应与异质性。该单例用于安装/运行检查，不计入回溯评测成绩。",""]
    for runtime,row in smokes.items():
        report += ["#### "+runtime,"",f"状态：**{row['status']}**；耗时 {row['elapsed_seconds']} 秒；工作目录 `{row['workspace']}`。",
                   "原始机器摘要：`reports/T06_smoke_"+runtime+".json`；首次尝试摘要另见同名前缀 `_initial.json`。"]
        initial_path=config.paths.reports/("T06_smoke_"+runtime+"_initial.json")
        if initial_path.exists():
            initial=json.loads(initial_path.read_text(encoding="utf-8"))
            report += [f"首次真实 CLI 回合耗时 {initial['elapsed_seconds']} 秒，状态 {initial['status']}；上面的本轮耗时保留缓存回放/重试的实际口径。"]
        if row.get("status")=="completed":
            report += ["artifact_writer=`"+row.get("artifact_writer","runtime")+"`，原生文件创建="+str(row.get("ledger_created_by_runtime"))+"，cache="+str(row.get("cached"))+"。",
                       "实际必需 MCP 调用齐全="+str(row.get("required_mcp_calls_observed"))+"；过滤违规="+str(row.get("filter_violations",[]))+"；JEL 传参违规="+str(row.get("jel_violations",[]))+"。",
                       "provider/selector/actual_model 分开报告：`"+json.dumps({k:row.get(k) for k in ("provenance","default_model_selector","actual_model")},ensure_ascii=False)+"`。"]
            cached=config.paths.llm_cache.parent/"T06_smoke"/(runtime+".json")
            full=json.loads(cached.read_text(encoding="utf-8"))
            report += ["对话结果摘要："+full.get("result",{}).get("conclusion",""),
                       "三个确认点："+"；".join(full.get("result",{}).get("confirmation_choices",[])),
                       "台账 medium/high 母题（仅检查解析，不计算正式成绩）："+", ".join(sorted(ledger_motifs(full.get("ledger_markdown","")))),
                       "实际台账：`"+row["ledger_path"]+"`。原始工具记录和完整输出仅存本机 cache/，避免分发 CCIE 行级返回。"]
        else:report += ["失败原因：`"+row.get("error","")+"`；未宣称端到端通过。原始回合记录保留在 `"+row.get("trace_dir","")+"`。"]
        report += [""]
    report += ["### 跨设计方法卡","","IV / IV-EXCLUSION 查询实际召回：","```json",json.dumps(generics,ensure_ascii=False,indent=2),"```","",
               "### 待审用例","","详见 reports/T06_cases_review.md 与 eval/cases_v1.jsonl。rainfall 排除列表明确包含 ccie-dp7081 及其元数据版本 ID。",""]
    report += ["## Failures","",
               "- rainfall 改写的第一次 CLI 返回被现有解析器分类为 CLIRateLimit，随后第二次成功。失败记录缺少具体诊断文本，因此不能进一步断言服务端原因。",
               "- 原始改写篇幅过长，并扩展出诊断讨论；执行方删减为研究计划，保留 raw hash 与 post_edit 审计。生成 prompt 已收紧为短计划，不加入诊断或现代估计器。",
               "- 初次引言分段器将编号列表/长脚注误作第二节，三条初稿实际输入只覆盖引言前段（物理页已如实保留）。已修正为短的单行章节标题并加入回归测试；对本地三篇重新选段的结束位置分别为物理第8、4、7页。现有计划经删改后仍待人工核对，没有冒充为用修正后的完整引言重新生成，也未追加推理调用。",
               "- Codex 首轮完成真实 A/B/D、get_card 与台账 JSON，但未创建文件。模型将其解释为只读；独立写入探针实际返回的是命令在执行前被策略拒绝（blocked by policy），没有文件系统错误。未把模型解释当作操作系统只读的事实。",
               "- 安全替代是由适配层把 Pydantic 校验后的数据序列化到固定三个文件，不执行模型生成代码；记录 artifact_writer。Codex 缓存回放验证了该路径，没有重跑已完成的检索。原生文件写入限制仍存在。",
               "- Claude 首轮在 300 秒预算后超时，实际耗时 311.75 秒（包含结束进程树）；已读取 Skill、检索 A/B/D、核验卡片，并尝试归档大型 JSON。后续提示改用适配层直接归档真实工具返回，减少重复抄写。每轮实际结果见上述机器摘要，超时不计作通过。",""]
    report += ["Claude 第二轮仍在 300 秒预算后超时（301.875 秒），未取得完整结构化终答，不计为端到端通过。两轮均只跑人工单例，未触碰待审用例的正式评测。",
               "重复试跑时首轮 Claude 原始 trace 被旧的固定文件名覆盖；首次机器摘要与工作目录保留，完整首轮 stdout 无法恢复。日志文件现改为唯一名称，后续回合不会覆盖已有记录。Codex 成功回合的完整 raw_output 仍在其网关缓存中。",""]
    report += ["## Deviations","",
               "PLAN §8 的旧 outputs 路径按 §1.5(c) 与审查意见统一为 ./paper2case_outputs/<slug>/。仅做 §8 的六步，未提前接入 T09 执行层。",
               "回溯用例目前为已核验的三组，而非目标八组。没有自造其余论文用例或用户自有想法。",
               "原生文件工具受限时采用结构化数据落盘，原生执行与适配层写入分别报告。跨运行时全流程实测的失败/超时如实保留。",
               "当前 Codex 0.167.0-alpha.4.1 已验证支持用户级 .agents/skills，未更改全局 AGENTS.md。旧版不支持 skills 的替代安装仍未验证；本次安装对象不触发该退路。",""]
    report += ["## Open questions","",
               "GATE：请核对三个研究计划、gold QuerySpec、gold_motifs、工作论文年份以及 CCIE 别名。rainfall 的 gold 缺 ANY-DYNAMICS 是上游 CritiqueCard 的现状，未擅自增加。",
               "Codex 原生写入策略与 Claude 运行时完成情况需结合上述记录判断；不能仅凭 MCP 连通性视为产品端到端全部通过。",
               "本次不处理 T05 已列出的跨阶段抽取 checkpoint 指纹问题，也未修改 taxonomy 的测量有效性边界。",""]
    report += ["## How to verify","","```powershell",
               ".\\.venv\\Scripts\\python.exe -m pytest -q",
               ".\\.venv\\Scripts\\python.exe -m p2c install --target both --dry-run",
               ".\\.venv\\Scripts\\python.exe -m p2c doctor",
               ".\\.venv\\Scripts\\python.exe eval/make_cases.py --limit 3",
               ".\\.venv\\Scripts\\python.exe eval/run_eval.py --mode retrieval --dry-run",
               ".\\.venv\\Scripts\\python.exe eval/run_eval.py --mode e2e --runtime codex --dry-run",
               "# 当前正式调用会被 GATE 拦截；仅在人工核对后移除 needs_review / alias_needs_review 标记。",
               "# 冒烟会执行订阅 CLI；不要把未完成回合的重复调用当作免费重放。",
               ".\\.venv\\Scripts\\python.exe -m p2c eval --mode smoke --runtime codex --limit 1 --dry-run",
               "```","","### CLI 与官方依据","",
               "本机 codex exec --help / claude --help 先于实现核对：结构化输出、无头模式、工具限制、权限与用户设置来源均来自实际帮助；两端实际版本记录见 T06_install.json。",
               "[Codex Skills](https://learn.chatgpt.com/docs/build-skills) 的用户 .agents/skills 与项目 .agents/skills；[Codex 非交互模式](https://learn.chatgpt.com/docs/non-interactive-mode) 的 JSON Schema 与 workspace-write；[Codex 权限](https://learn.chatgpt.com/docs/permissions)。",
               "[Claude Skills](https://code.claude.com/docs/en/skills) 的用户/项目目录；[Claude 无头运行](https://code.claude.com/docs/en/headless) 的 -p、工具授权与结构化输出。本机版本的参数以 --help 为准，未启用需要 API key 的 bare 模式。",
               "Skill 创建应用了 skill-creator；OpenAI 相关目录与参数查证应用了 openai-docs。","",
               "### 只读规格 SHA-256","","```json",json.dumps(protected,ensure_ascii=False,indent=2),"```",""]
    (config.paths.reports/"T06_skill_eval.md").write_text("\n".join(report),encoding="utf-8")
    return stats

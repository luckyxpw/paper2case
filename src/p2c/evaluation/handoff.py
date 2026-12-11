"""T07 comparison and failure attribution from completed, review-approved runs."""

from collections import Counter
import hashlib
import json
from pathlib import Path

from p2c.config import project_root
from p2c.evaluation.cases import read_jsonl,write_json
from p2c.evaluation.diagnostics import eligible_threats,attribute_misses,trace_retrieved
from p2c.evaluation.runner import ledger_motifs,ledger_entries
from p2c.retrieval.common import load_store


def table(headers,rows):
    def clean(x):return str(x).replace("|","/").replace("\n"," ")
    return ["| "+" | ".join(headers)+" |","|"+"|".join("---" for _ in headers)+"|"]+[
        "| "+" | ".join(clean(x) for x in row)+" |" for row in rows]


def percent(value):return "NA" if value is None else f"{value:.1%}"


def write_handoff(config,*,pytest_summary):
    cases={c["case_id"]:c for c in read_jsonl(config.paths.eval/"cases_v1.jsonl")}
    if len(cases)!=3 or any(c["needs_review"] or c["alias_needs_review"] for c in cases.values()):
        raise ValueError("T07 handoff requires the three reviewed cases")
    store=load_store(config)
    runs={}
    for phase in ("baseline","repaired"):
        runs[phase]={}
        for name in ("retrieval","e2e_codex","e2e_claude"):
            path=config.paths.eval/("results_"+phase+"_"+name+".json")
            runs[phase][name]=json.loads(path.read_text(encoding="utf-8"))
            if {r["case_id"] for r in runs[phase][name]["results"]}!=set(cases):raise ValueError("Incomplete case coverage")
    coverage=[]
    for case in cases.values():
        eligible=eligible_threats(store,case)
        motifs={c["motif_id"] for c in eligible}
        coverage.append({"case_id":case["case_id"],"as_of_year":case["as_of_year"],"eligible_cards":len(eligible),
            "union_ceiling":len(motifs&set(case["gold_motifs"]))/len(case["gold_motifs"]),
            "primary_ceiling":len(motifs&set(case["gold_primary"]))/len(case["gold_primary"]),
            "unavailable_gold_motifs":sorted(set(case["gold_motifs"])-motifs)})
    diagnostics=[];support=[]
    for phase,phase_runs in runs.items():
        for row in phase_runs["retrieval"]["results"]:
            case=cases[row["case_id"]]
            for condition,variant in row["retrieval"].items():
                misses=attribute_misses(store,case,variant["union"]["found_motifs"])
                diagnostics += [dict(d,phase=phase,mode="retrieval",condition=condition,case_id=row["case_id"]) for d in misses]
        for runtime in ("codex","claude"):
            for row in phase_runs["e2e_"+runtime]["results"]:
                case=cases[row["case_id"]]
                retrieved=trace_retrieved(row["outcome"],config)
                found=row["e2e"]["union"]["found_motifs"]
                misses=attribute_misses(store,case,found,retrieved=retrieved,runtime_status=row["status"],scope="all_tools")
                path=row["outcome"].get("ledger_path")
                markdown=Path(path).read_text(encoding="utf-8") if path and Path(path).exists() else ""
                fixed=ledger_motifs(markdown,version=2)
                severities={m:level for motifs,level in ledger_entries(markdown) for m in motifs}
                for miss in misses:
                    miss["ledger_severity"]=severities.get(miss["motif_id"])
                    if phase=="baseline" and row["status"]=="completed" and miss["motif_id"] in fixed:
                        miss.update(category="metric_parser",reason="Mixed severity above threshold was rejected by baseline parser v1; repaired parser v2 counts it.")
                diagnostics += [dict(d,phase=phase,mode="e2e",runtime=runtime,case_id=row["case_id"]) for d in misses]
                if row["status"]!="completed":
                    diagnostics.append({"phase":phase,"mode":"e2e","runtime":runtime,"case_id":row["case_id"],
                        "motif_id":"[回合未完成]","primary":False,"category":"runtime_failure",
                        "reason":row["outcome"].get("error") or "Tool/filter/JEL protocol audit incomplete"})
                hits=set(row["e2e"]["union"]["hits"])
                observed=set(retrieved.values())
                support.append({"phase":phase,"runtime":runtime,"case_id":row["case_id"],"runtime_status":row["status"],"retrieved_threat_cards":retrieved,
                                "hit_motifs_observed_in_tools":sorted(hits&observed),
                                "hit_motifs_not_observed_in_tools":sorted(hits-observed)})
    usage=read_jsonl(config.paths.llm_cache/"usage.jsonl")
    events=usage[149:]
    protected={p:hashlib.sha256((project_root()/p).read_bytes()).hexdigest() for p in
               ("docs/PLAN_v1.md","specs/threat_taxonomy_v1.yaml","specs/diagnostics_v1.yaml")}
    comparison={"pytest":pytest_summary,"case_count":3,"baseline_usage_lines":149,"usage_lines":len(usage),
                "new_gateway_events":len(events),"events_success":sum(e["success"] for e in events),
                "events_failed":sum(not e["success"] for e in events),
                "reported_usage_sums":{k:sum(e.get(k) or 0 for e in events) for k in
                    ("input_tokens","output_tokens","cache_read_input_tokens","cache_creation_input_tokens")},
                "coverage":coverage,"protected_sha256":protected,
                "summaries":{phase:{name:r["summary"] for name,r in values.items()} for phase,values in runs.items()},
                "artifact_writes":{phase:{name:r.get("artifact_writes") for name,r in values.items() if name.startswith("e2e")} for phase,values in runs.items()},
                "attribution_counts":dict(Counter(d["category"] for d in diagnostics)),
                "attribution_count_unit":"case x condition/runtime x phase x missed motif, not unique failed cases",
                "after_e2e_all_cached":all(r["outcome"].get("cached") for name,run in runs["repaired"].items() if name.startswith("e2e") for r in run["results"])}
    write_json(config.paths.reports/"T07_verification.json",comparison)
    write_json(config.paths.eval/"failure_attribution_v1.json",diagnostics)
    write_json(config.paths.eval/"evidence_support_v1.json",support)

    lines=["# T07 三条回溯用例评测","",
           "用例与别名由审查方按 reviews/T06_review.md 代用户核对。联合标签是 critique ∪ 保留的 comment 威胁卡，主标签 gold_primary 只取 critique。`gold_query_spec` 是兼容存储键，下文统一称人工核对 QuerySpec。",
           "三个 cutoff 分别为 2000 / 2004 / 2000，原文、comment、reply 和已核对 CCIE 别名始终排除。仅三个回溯组，没有用户自有用例，不能据此推断全领域质量。","",
           "## 检索：人工核对 / 自动 QuerySpec × 母题原样 / 清空","",
           "recall@10 按唯一目标母题计算，分别宏平均联合标签与主标签；any/all 是三条案例中至少一个/全部目标母题命中的数量。清空母题后只保留文本与 JEL，不使用答案加分。",""]
    rows=[]
    names={"reviewed_as_is":"人工核对 / 原样","reviewed_no_motifs":"人工核对 / 清空母题",
           "automatic_as_is":"自动 / 原样","automatic_no_motifs":"自动 / 清空母题"}
    for phase in runs:
        for key,summary in runs[phase]["retrieval"]["summary"].items():
            rows.append([phase,names[key],percent(summary["union"]["macro_recall_at_10"]),
                         percent(summary["primary"]["macro_recall_at_10"]),f"{summary['union']['any_hit_cases']}/3",f"{summary['union']['all_hit_cases']}/3"])
    lines+=table(["轮次","QuerySpec / 母题设置","联合 recall@10","主标签 recall@10","联合 any","联合 all"],rows)+[""]
    lines += ["### 逐案例与可达上限","",
              "可达上限只看当前保留卡中、经过设计/年份/排除过滤后还能提供多少目标母题，未放松任何防泄漏条件。",""]
    lines+=table(["案例","cutoff","可用 B 卡","联合上限","主标签上限","无可用先例的标签"],[
        [r["case_id"],r["as_of_year"],r["eligible_cards"],percent(r["union_ceiling"]),percent(r["primary_ceiling"]),", ".join(r["unavailable_gold_motifs"])] for r in coverage])+[""]
    rows=[]
    for phase in runs:
        for r in runs[phase]["retrieval"]["results"]:
            for condition,v in r["retrieval"].items():rows.append([phase,r["case_id"],names[condition],percent(v["union"]["recall_at_10"]),percent(v["primary"]["recall_at_10"])])
    lines+=table(["轮次","案例","设置","联合","主标签"],rows)+[""]
    lines += ["基线四种条件都达到当前语料的可达上限：联合宏平均 33.3%，主标签 53.3%。机构案例只有 6 张可用 B 卡；堕胎案例在 2000 年 cutoff 和排除原文后没有可用 DID 先例。消融结果相同在这一小候选池中不能证明母题提示对大库没有作用。",
              "本轮未发现有可用卡却落在 top10 之外的目标母题。因此没有证据支持用调权重或改抽取 prompt 来提高当前分数；诊断后的复测保持检索实现和输入不变。补足时间上合格的独立先例属于后续扩库工作。","",
              "## 两端端到端","",
              "统计台账中严重度至少 medium 的行。baseline 固定使用旧解析器 v1；repaired 使用 v2，兼容 high/medium 与 medium/high，仍不计 low/medium 等跨阈值区间。失败或协议未完成的回合在总体宏平均和 any/all 计数中按未完成处理，同时保留 completed-only 指标。原始语料缺口不会阻止模型给出 [推断]，故端到端高于检索召回并不代表找到了更多原文证据。",""]
    rows=[]
    for phase in runs:
        for runtime in ("codex","claude"):
            run=runs[phase]["e2e_"+runtime];s=run["summary"]["e2e"]
            writes=run["artifact_writes"]
            rows.append([phase,runtime,percent(s["union"]["macro_motif_recall_medium_plus"]),percent(s["primary"]["macro_motif_recall_medium_plus"]),
                         f"{s['union']['completed']}/3",f"{s['union']['any_hit_cases']}/3",f"{s['union']['all_hit_cases']}/3",
                         writes["native_model"],writes["adapter"],writes["not_written"]])
    lines+=table(["轮次","运行时","联合","主标签","完成","联合 any","联合 all","原生写入","适配层写入","未写入"],rows)+[""]
    lines += ["原生写入统计的是该次评测工作目录中由模型文件工具实际创建的台账。缓存回放会由适配层在新目录恢复文件，不能当成一次新的原生写入成功或失败。baseline 行记录真实首次回合；repaired 行记录同一响应的诊断后复测。",""]
    rows=[]
    for phase in runs:
        for runtime in ("codex","claude"):
            for r in runs[phase]["e2e_"+runtime]["results"]:
                o=r["outcome"]
                rows.append([phase,runtime,r["case_id"],r["status"],percent(r["e2e"]["union"]["motif_recall_medium_plus"]),percent(r["e2e"]["primary"]["motif_recall_medium_plus"]),o.get("elapsed_seconds"),o.get("cached",False),o.get("artifact_writer","none")])
    lines+=table(["轮次","端","案例","状态","联合","主标签","回合秒数","缓存","落盘方"],rows)+[""]
    lines += ["回合耗时来自 run_skill 的 elapsed_seconds，不含调用前的客户端探测；缓存回放耗时单独标记，不能替代真实推理耗时。端到端超时独立为 1200 秒，抽取 CLI 仍为 300 秒。",""]
    lines += ["### 工具证据支持的命中与未在工具中观察到的命中","",
              "此表是附加审计，不改变既定主指标。未在工具返回中观察到的标签可能来自设计推理或模型先验；不能据此宣称完成了文献先例检索。",""]
    lines+=table(["轮次","端","案例","状态","工具中观察到的命中","未在工具中观察到的命中"],[
        [r["phase"],r["runtime"],r["case_id"],r["runtime_status"],", ".join(r["hit_motifs_observed_in_tools"]),", ".join(r["hit_motifs_not_observed_in_tools"])] for r in support])+[""]
    lines += ["## 逐条失败归因","",
              "完整逐标签明细见 failure_attribution_v1.json。B 召回的可达上限按 B 的设计 facet 计算；端到端归因另考虑 grep/get_card 可跨设计取得的适用母题，避免把可回退取得的证据误归为缺库。抽取/语料覆盖一类进一步区分“库内没有保留卡”和“卡存在但被过滤”；后者不是已证实的抽取错误。运行时未完成也单列，不冒充为研究判断错误。",""]
    labels={"extraction_coverage":"抽取/语料覆盖","retrieval_miss":"检索未召回","judgment_or_reranking":"重排或判断","runtime_failure":"运行时未完成","metric_parser":"指标解析漏计"}
    # Compact table groups repeated conditions, while retaining every motif in JSON.
    grouped={}
    for d in diagnostics:
        key=(d["phase"],d["mode"],d.get("runtime",d.get("condition")),d["case_id"],d["category"])
        grouped.setdefault(key,[]).append(d["motif_id"])
    lines+=table(["轮次","模式","端/条件","案例","分类","未命中标签"],[[*key[:4],labels[key[4]],", ".join(sorted(set(values)))] for key,values in grouped.items()])+[""]
    lines += ["## 修复与限制","",
              "已完成的修复包括联合/主标签口径、无母题消融、独立端到端超时、模型写入与适配层写入统计、按输入/检索实现指纹续跑，以及缺失先例的归因。最小修复来自真实 Claude 台账：兼容高于阈值的复合严重度，修正漏计；这属于测量修正，不是模型能力提升。检索上限诊断支持保持现有排序；修复后复测复用相同 QuerySpec 和结构化响应，未通过重复推理挑选有利结果。",
              "未追加论文抽取、未调整已审年份和排除集、未修改 taxonomy。GEN-OTHER 是宽泛的 unknown 标签，其命中不等价于同一具体机制。",
              "过滤限制的是工具检索；预训练记忆、经典论文签名以及排除列表中的论文 ID 仍可能提示案例。当前端到端分数不能解释为严格的未来批评预测准确率。后续可采用隐藏映射 ID、新论文/自有计划与独立人工判断。",
              "本指标衡量目标母题覆盖，不能单独衡量建议准确性或误报。gold 标签并非穷尽所有合理风险，不能自动把非 gold 母题算作错误；后续应独立人工核对精确率、严重度校准与引用支持。",
              "完整工具记录和台账路径保留在各运行结果中，原始 CCIE 返回仅保留本机缓存。",""]
    (config.paths.eval/"results_v1.md").write_text("\n".join(lines),encoding="utf-8")

    report=["# T07 评测、归因与使用文档","","## Done","",
            "已处理 reviews/T06_review.md，审查文件先单独提交为 6a333bc。已按授权修订三条计划、合并保留 Comment 标签、保留 gold_primary，并清除用例/别名待审标记。","",
            "- 3 案例 × 2 QuerySpec 来源 × 2 母题设置，报告联合/主标签的检索指标。",
            "- Codex 与 Claude 各运行三个真实端到端回合，逐项记录运行状态、耗时、来源与落盘方。",
            "- 完成失败归因与可达上限核查，诊断后复测与基线分文件保存。",
            "- README 已分使用者与扩库者两部分，说明安装、自己的研究目录、写入模式、缓存/限流及扩库命令。","",
            "详细评测全文见 [eval/results_v1.md](../eval/results_v1.md)。T07 完成后停下，按审查意见暂不打 v1.0 tag，T09 未执行。","",
            "## Stats","",pytest_summary+"。",
            f"知识库仍为 {len(store.threat)} 张保留威胁卡、{len(store.critique)} 张批评卡；未增加抽取调用。",
            f"usage.jsonl：149 → {len(usage)}，新增 {len(events)} 条事件（成功 {comparison['events_success']} / 失败 {comparison['events_failed']}）。",
            "已报告 token 计数合计：`"+json.dumps(comparison["reported_usage_sums"])+"`；不同 CLI 的 input/cache 口径不同，未知值不视为零，不换算订阅美元费用。",
            "诊断后两端回放均命中网关缓存="+str(comparison["after_e2e_all_cached"])+"；复测未重复计费的证据见 T07_replay_proof.json。","",
            "## Samples","",
            "固定样例集为审查通过的 institutions / rainfall / abortion 三组，不另从结果中挑样本。逐案例分数、实际回合耗时、写入方和工具证据支持情况都列在 eval/results_v1.md。",
            "rainfall 联合标签包含 ANY-DYNAMICS；primary 仅 IV-INSTRUMENT-SPEC。abortion 的计划已去掉“原文提出的”并使用“刑事司法与经济环境控制变量”。","",
            "## Failures","",
            "Claude 真实台账使用 high/medium、medium/high，旧指标解析器漏计；已修复为两端都达到 medium 才计入，low/medium 仍不计。基线 v1 与复测 v2 使用同一原始响应，因此分数变化属于测量修正。",
            "检索未命中的目标母题均没有经过过滤后仍可用的保留卡，当前检索已达到该语料上限。这里不能靠排序修复制造不存在的独立历史先例。",
            "端到端的运行失败、未召回与判断遗漏逐条见 eval/failure_attribution_v1.json；成功命中但没有工具证据支持的标签另列，避免把推断当成检索成果。",
            "Codex 原生写入受策略限制时采用已获接受的适配层落盘；是否完成实际写入由 artifact_writer 与 ledger_created_by_runtime 分开记录。","",
            "## Deviations","",
            "审查意见优先于 CODEX_PROMPTS：不打 v1.0 tag。语料维持 19 篇，未替用户添加自有研究计划。",
            "本轮最小修复集中在评测与运行时。基线已经召回全部可用目标母题，缺少合理的抽取/排序改动；诊断后复测明确保留同一检索实现，不能解读为通过调参提升了召回。","",
            "## Open questions","",
            "v2 建议：补充 2000 年前、且不属于被评组的 DID/IV 威胁先例；扩大独立 Comment 组与用户自有案例；将 GEN-OTHER 细分为可比机制；评测隐藏论文身份映射，并增加精确率、严重度校准、引用准确性/判断合理性的独立人工评分。",
            "是否扩大语料、补充方法母题或进入 T09，留给人类/审查方决定。本轮到此停下。","",
            "## How to verify","","```powershell",
            ".\\.venv\\Scripts\\python.exe -m pytest -q",
            ".\\.venv\\Scripts\\python.exe eval/run_eval.py --mode retrieval --phase baseline --dry-run",
            ".\\.venv\\Scripts\\python.exe eval/run_eval.py --mode retrieval --phase repaired",
            ".\\.venv\\Scripts\\python.exe eval/run_eval.py --mode e2e --runtime codex --phase repaired",
            ".\\.venv\\Scripts\\python.exe eval/run_eval.py --mode e2e --runtime claude --phase repaired",
            ".\\.venv\\Scripts\\python.exe -m p2c doctor","```","",
            "已完成的同指纹结果会跳过；改变输入、实现或配置会改变断点指纹，可能产生新调用。README 中 Codex 工作区写入与 Skill 位置依据官方文档，并沿用本机已核验参数，不更换账号模型。","",
            "只读规格 SHA-256：","```json",json.dumps(protected,ensure_ascii=False,indent=2),"```",""]
    (config.paths.reports/"T07_eval_docs.md").write_text("\n".join(report),encoding="utf-8")
    return comparison

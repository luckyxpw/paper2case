"""Deterministic taxonomy-v3 revision report, without model calls."""

import hashlib
import json
import random
from collections import Counter
from datetime import datetime

from p2c.extract.threats import write_json
from p2c.config import project_root


def build_fix_report(config, *, limit=None, dry_run=False):
    from p2c.extract.threat_report import comment_comparison, table
    if limit is not None and limit < 0:
        raise ValueError("limit must be nonnegative")
    folder = config.paths.reports
    before = json.loads((folder/"T03_fix_before.json").read_text(encoding="utf-8"))
    audit = json.loads((folder/"T03_threats_audit.json").read_text(encoding="utf-8"))
    exported = json.loads((folder/"T03_threat_cards.json").read_text(encoding="utf-8"))
    prov = {p["card_id"]:p for p in json.loads((config.paths.kb/"cards_threat_provenance.json").read_text(encoding="utf-8"))}
    high, low = exported["accepted"], exported["lowconf"]
    cards = high+low
    assert all(prov[c["card_id"]]["retained"] and any(e["verified"] for e in c["evidence"]) for c in high)
    assert not any(prov[c["card_id"]]["retained"] for c in low)
    share = sum(c["motif_id"]=="GEN-OTHER" for c in high)/len(high) if high else 0
    stats = {"accepted_cards":len(high),"lowconf_cards":len(low),"gen_other_accepted_share":share,
             "hard_gates_passed":audit["hard_gates_passed"],"by_source":{},"gen_other":[],
             "aggregation_policy":audit["aggregation_policy"],
             "retention_reasons":dict(Counter(p["selection_reason"] for p in prov.values())),
             "motif_agreement":dict(Counter(f"{round(c['agreement']*3)}/3" for c in cards)),
             "statement_support":dict(Counter(len(p["statement_support_runs"]) for p in prov.values()))}
    initial_path = folder/"T03_fix_initial_batch.json"
    initial = json.loads(initial_path.read_text(encoding="utf-8")) if initial_path.exists() else {}
    failed_seconds = {p["source_paper_id"]:sum(r.get("elapsed_seconds",0) for r in p["runs"] if r["status"]=="failed")
                      for p in initial.get("papers", [])}
    stats["failed_initial_request_seconds"] = failed_seconds
    rows, timings = [], []
    describe = lambda d: "; ".join(f"{k}×{v}" for k,v in sorted(d.items())) or "无"
    for p in audit["papers"]:
        source = p["source_paper_id"]
        pool = [c for c in cards if prov[c["card_id"]]["source_paper_id"]==source]
        kept = [c for c in pool if prov[c["card_id"]]["retained"]]
        evidence = [e for c in pool for e in c["evidence"]]
        item = {"accepted":len(kept),"lowconf":len(pool)-len(kept),
                "motifs_all":dict(Counter(c["motif_id"] for c in pool)),
                "motifs_retained":dict(Counter(c["motif_id"] for c in kept)),
                "evidence_passed":sum(e["verified"] for e in evidence),"evidence_total":len(evidence)}
        stats["by_source"][source] = item
        rows.append([source,describe(before["accepted"]["by_source"].get(source,{})),describe(item["motifs_retained"]),
                     len(kept),len(pool)-len(kept),f"{item['evidence_passed']}/{len(evidence)}"])
        starts = [datetime.fromisoformat(r["started_at"]) for r in p["runs"] if r.get("started_at")]
        ends = [datetime.fromisoformat(r["completed_at"]) for r in p["runs"] if r.get("completed_at")]
        timings.append([source,round(p["elapsed_seconds"]+failed_seconds.get(source,0),3),round((max(ends)-min(starts)).total_seconds(),3) if starts and ends else "未完成"])
    for c in cards:
        if c["motif_id"]=="GEN-OTHER":
            stats["gen_other"].append({"card_id":c["card_id"],"source":prov[c["card_id"]]["source_paper_id"],
                "retained":prov[c["card_id"]]["retained"],"label":c["motif_other_label"],"mechanism":c["mechanism"]})
    events = [json.loads(x) for x in (config.paths.llm_cache/"usage.jsonl").read_text(encoding="utf-8").splitlines()][before["usage_lines"]:]
    events = [e for e in events if e.get("stage")=="threats"]
    attempts = [{**{k:e.get(k) for k in ("created_at","provider","request_hash","success","error_type","attempt","stage","run_id",
                    "input_tokens","output_tokens","cache_read_input_tokens")},
                 **{k:e.get("cli_metadata",{}).get(k) for k in ("tools_used","actual_model","selected_default_model")}} for e in events]
    providers = {}
    for e in attempts:
        d = providers.setdefault(e["provider"],Counter())
        d["attempts"]+=1; d["success"]+=bool(e["success"]); d["failed"]+=not e["success"]
        d["unknown_usage_events"]+=e.get("input_tokens") is None or e.get("output_tokens") is None
        for k in ("input_tokens","output_tokens","cache_read_input_tokens"):d[k]+=e.get(k) or 0
    stats["providers"] = {k:dict(v) for k,v in providers.items()}
    protected = {"docs/PLAN_v1.md":project_root()/"docs/PLAN_v1.md",
                 "specs/threat_taxonomy_v1.yaml":config.paths.taxonomy,
                 "specs/diagnostics_v1.yaml":project_root()/"specs/diagnostics_v1.yaml"}
    stats["protected_sha256"] = {name:hashlib.sha256(p.read_bytes()).hexdigest() for name,p in protected.items()}
    if dry_run:return stats
    lines = ["# T03-fix：taxonomy v3 与混合聚合","",
        "**两项硬门槛通过，按审查授权进入 T04。**" if audit["hard_gates_passed"] else "**GATE：STOP。硬门槛未全部满足，不进入 T04。**","",
        "## Done","",
        "已处理 reviews/T03_review.md。审查方文件先提交为 760bc53；未改动 PLAN、taxonomy 和 reviews。42 个母题进入动态枚举与导出 schema；diagnostics 没有旧 ID。",
        "prompt 仅加入通用方法例子，没有加入 S2 论文的具体内容。GEN-OTHER 必须在 mechanism 中另述最近母题及不适用理由；expected_motifs 不进入模型输入。",
        "按母题出现轮数计算 agreement；重复语句簇各成卡，无重复簇时仅保留证据最好的一个。每张保留卡至少有一条核验引文。两个支持度、retained 和 selection_reason 都在 provenance。",
        "低置信度集可有母题 agreement≥2/3 的单轮语句簇，后续构库以实际保留集为准。","",
        "## Stats","",table(["指标","修正前","修正后"],[
            ["保留卡",before["accepted"]["count"],len(high)],["低置信度卡",before["lowconf"]["count"],len(low)],
            ["保留 GEN-OTHER 占比",f'{100*before["accepted"]["gen_other_count"]/before["accepted"]["count"]:.2f}%',f"{100*share:.2f}%"]]),"",
        "此次同时变更 taxonomy、prompt、输入上限和聚合规则，整体前后差异不能单独归因于某一项。历史 ID 未静默改名，原始分布见 T03_fix_before.json。","",
        "### 每篇母题与证据","",table(["来源","原保留母题","新保留母题","保留","低置信","所选引文通过/总数"],rows),"",
        "证据硬门槛对每篇保留与低置信度所选卡的全部引文统计，详细计数见 T03_fix_stats.json。","",
        "### 输入与耗时","",
        "threats 上限 500000。AJR 可用正文与附录 458297 字符全部输入，第 58–69 页已纳入，乱码第 1–2 页仍排除。没有字符截断。",
        f"本轮首次完整批次墙钟 {audit.get('first_complete_run_seconds')} 秒，2 并发。请求秒数为三轮之和，跨度包含并行及排队，不能相加作为批次墙钟。","",
        table(["来源","三轮请求总秒数","本篇起止跨度秒"],timings),"",
        "### 后端与用量","",table(["provider","尝试","成功","失败","input","其中缓存读取","output"],
            [[k]+[v.get(x,0) for x in ("attempts","success","failed","input_tokens","cache_read_input_tokens","output_tokens")] for k,v in providers.items()]),"",
        "所有调用经过 llm.py。CLI 忽略 temperature/max_tokens，配置仍为 0.7/16000。Codex 缓存读取为 input 子集，不重复相加。没有换模型试探，实际模型名与默认选择器区分记录。详见 T03_fix_provider_attempts.json。","",
        "两次 Claude 首请求在 300 秒后超时；随后两次无响应重试被中断，用量未知并以 CLICancelled 单独记账。"
        "Codex 曾遇到路由发现/请求超时：Autor 在同次网关调用的第 3 次尝试成功，Dobbie 第 3 轮耗尽尝试，"
        "在明确观察到后续请求恢复后，用相同模型选择器断点补跑。首次批次明细见 T03_fix_initial_batch.json；中断说明见 T03_fix_provider_interruption.json。"
        "逐篇总秒数包含首次失败调用的耗时；未知用量没有当作零 token 事实。","",
        "### 母题与语句支持度","",table(["母题 agreement","卡数"],sorted(stats["motif_agreement"].items())),"",
        table(["语句支持轮数","卡数"],sorted(stats["statement_support"].items())),""]
    if (folder.parent/"figures/T03_fix_agreement.png").exists():
        lines += ["![混合聚合下的母题支持度](../figures/T03_fix_agreement.png)","",
                  "[SVG](../figures/T03_fix_agreement.svg) · [PDF](../figures/T03_fix_agreement.pdf) · "
                  "[绘图代码与复现](../figures/T03_fix_agreement.py) · [QA](../figures/T03_fix_agreement_QA.md)",""]
    for key in ("response_type","severity","layer"):
        all_counts, accepted_counts = Counter(c[key] for c in cards),Counter(c[key] for c in high)
        lines += [table([key,"全部","保留"],[[k,all_counts[k],accepted_counts[k]] for k in sorted(all_counts)]),""]
    lines += ["### 全部新的 GEN-OTHER 标签","",table(["来源","卡 ID","保留","label","机制与最近母题不适用理由"],
        [[x[k] for k in ("source","card_id","retained","label","mechanism")] for x in stats["gen_other"]]),"",
        "### Comment 对照","",comment_comparison(config,cards,prov,audit["papers"]),"","## Samples",""]
    samples = random.Random(20261112).sample(sorted(high,key=lambda c:c["card_id"]),min(10 if limit is None else limit,len(high)))
    for c in samples:
        lines += ["### "+c["card_id"],"","来源 PDF："+prov[c["card_id"]]["source_paper_id"],"","~~~json",json.dumps(c,ensure_ascii=False,indent=2),"~~~",""]
    lines += ["## Failures","",f"当前批次失败 {audit['failed']}，取消 {audit['cancelled']}；未完成 {audit['incomplete_papers']}；逐篇引文不足 90%：{audit['quality_failed']}。",
        "原始三轮证据与失败分数见 T03_threats_audit.json。数学符号引文依审查决定接受，未改写原句。","",
        "## Deviations","","实施审查指定混合规则；GEN-OTHER 与逐篇引文硬门槛按实际输出核验。","",
        "## Open questions","","所有新的 GEN-OTHER 及最近母题解释完整列出供审查，本轮不扩展 taxonomy。","",
        "## How to verify","","运行 python -m pytest -q；python -m p2c threats --limit 16 应全部 skipped，usage 不增加；python -m p2c threats-report 可重建报告。复跑与测试记录见 T03_fix_verification.json。","",
        "受保护文件 SHA-256：","","~~~json",json.dumps(stats["protected_sha256"],indent=2),"~~~",""]
    write_json(folder/"T03_fix_stats.json",stats)
    write_json(folder/"T03_fix_provider_attempts.json",attempts)
    (folder/"T03_fix.md").write_text("\n".join(lines),encoding="utf-8")
    return {"report":str(folder/"T03_fix.md"),"hard_gates_passed":audit["hard_gates_passed"],
            "accepted_cards":len(high),"lowconf_cards":len(low)}

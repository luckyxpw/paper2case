"""Deterministic T03 pilot reporting from audited local artifacts (no model calls)."""

import json
import random
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from statistics import mean

from p2c.config import AppConfig
from p2c.extract.threats import RUN_ID, write_json


def table(headers, rows):
    def cell(value):
        return str(value).replace("|", r"\|").replace("\n", "<br>")
    lines=["| "+" | ".join(map(cell,headers))+" |","|"+"|".join("---" for _ in headers)+"|"]
    lines.extend("| "+" | ".join(cell(value) for value in row)+" |" for row in rows)
    return "\n".join(lines)



def comment_comparison(config: AppConfig, cards: list[dict], provenance: dict, papers: list[dict]) -> str:
    from p2c.ingest.candidates import read_csv
    _,pairs=read_csv(config.paths.manifest/"comment_pairs_v1.csv",require_paper_id=False)
    sources={p["source_paper_id"]:p for p in papers}
    annotations_path=config.paths.reports/"T03_comment_annotations.json"
    annotations=json.loads(annotations_path.read_text(encoding="utf-8")) if annotations_path.exists() else {}
    from p2c.taxonomy import load_taxonomy
    if annotations.get("taxonomy_version") != load_taxonomy(config.paths.taxonomy).version:
        annotations = {}
    else:
        annotations = annotations.get("annotations", {})
    records=[]
    intro=["预期母题仅作审查对照，从未送入抽取 prompt。表中的未抽出是三轮结果观察，不等于证明原文没有该威胁。引用页均为 comment PDF 的物理页。",""]
    for pair in pairs:
        source=pair["comment_paper_id"]
        if pair["verified_by_user"].strip().lower()!="true" or source not in sources:
            continue
        expected=set(x.strip() for x in pair["expected_motifs"].split(";") if x.strip())
        pool=[c for c in cards if provenance[c["card_id"]]["source_paper_id"]==source]
        accepted={c["motif_id"] for c in pool if provenance[c["card_id"]].get("retained", c["agreement"]>=2/3)}
        low={c["motif_id"] for c in pool if not provenance[c["card_id"]].get("retained", c["agreement"]>=2/3)}
        complete=sources[source]["complete"]
        observed=accepted|low
        record={"pair_id":pair["pair_id"],"source_paper_id":source,
                "target_paper_id":pair["original_paper_id"],"complete":complete,
                "expected":sorted(expected),"accepted":sorted(accepted),"lowconf":sorted(low-accepted),"lowconf_all_variants":sorted(low),
                "missing":sorted(expected-observed) if complete else [],"differences":[]}
        if complete:
            changes=[(m,"新增（保留）" if m in accepted else "新增（仅低置信）") for m in sorted(observed-expected)]
            changes += [(m,"预期但三轮均未抽出") for m in sorted(expected-observed)]
            changes += [(m,"预期但仅低置信") for m in sorted(expected&low-accepted)]
            for motif,kind in changes:
                candidates=[c for c in pool if c["motif_id"]==motif]
                if motif in accepted:
                    candidates=[c for c in candidates if provenance[c["card_id"]].get("retained", c["agreement"]>=2/3)]
                annotation=annotations.get(source+":"+motif,{})
                if annotation.get("basis_card_ids"):
                    candidates=[c for c in pool if c["card_id"] in annotation["basis_card_ids"]]
                missing=motif not in observed
                if missing and not candidates:
                    candidates=pool
                evidence=[]
                for card in candidates:
                    for quote in card["evidence"]:
                        if quote["verified"]:
                            evidence.append(quote | {"card_id":card["card_id"],
                                "basis_motif":card["motif_id"],"source_paper_id":source})
                evidence.sort(key=lambda e:(
                    bool(re.search(r"[\u03b1-\u03c9\u2211\u222b\u2264\u2265]",e["quote"])),
                    abs(len(e["quote"])-220),e["page"],e["card_id"]))
                unique=[]
                for item in evidence:
                    if not any((e["quote"],e["page"])==(item["quote"],item["page"]) for e in unique):
                        unique.append(item)
                    if len(unique)==2:break
                note=annotation.get("note") or (
                    "该 ID 未在三轮出现。下列引用说明本轮实际抽出内容的依据，仅供比较焦点，不能据此证明预期威胁不存在。"
                    if missing else
                    "该预期母题在原始结果中出现，但其语句簇均未达到 2/3 支持，故仅低置信度保留；下列原句说明抽出的内容。"
                    if motif in expected and motif not in accepted else
                    "该母题为本轮抽出的额外分类；下列引用是对应评论卡的原文依据，分类解释待审查。")
                record["differences"].append({"motif_id":motif,"kind":kind,"note":note,"basis":unique,
                                               "has_verified_basis":bool(unique)})
        records.append(record)
    intro += [table(["pair / comment","预期","保留","仅低置信","三轮未抽出"],[
        [r["pair_id"]+" / "+r["source_paper_id"],"; ".join(r["expected"]),
         "; ".join(r["accepted"]) if r["complete"] else "未完成",
         "; ".join(r["lowconf"]) if r["complete"] else "未完成",
         "; ".join(r["missing"]) if r["complete"] else "不作缺失判断"] for r in records]),""]
    for r in records:
        intro += ["#### "+r["pair_id"]+"："+r["source_paper_id"],"",
                  "目标原文："+r["target_paper_id"]+"。来源版本与年份见 S2 PDF 元数据及清单 notes。",""]
        if not r["complete"]:
            intro += ["三轮尚未完成，本组不作缺失或新增判定。",""]
        elif not r["differences"]:
            intro += ["三轮抽出与预期母题集合一致。",""]
        for d in r["differences"]:
            intro += ["**"+d["motif_id"]+" — "+d["kind"]+"**。"+d["note"],""]
            for e in d["basis"]:
                intro += [f"来源 {e['source_paper_id']}，物理第 {e['page']} 页；对应卡 {e['card_id']}：","",
                          "> "+" ".join(e["quote"].split()),""]
            if not d["basis"]:
                intro += ["没有可核验原文依据，当前差异不能视为已满足证据要求。",""]
    write_json(config.paths.reports/"T03_comment_motif_comparison.json",records)
    contents="\n".join(intro)
    (config.paths.reports/"T03_comment_motif_comparison.md").write_text(contents,encoding="utf-8")
    return contents


def build_report(config: AppConfig, *, limit: int | None = None, dry_run=False) -> dict:
    if limit is not None and limit<0:
        raise ValueError("limit must be nonnegative")
    audit=json.loads((config.paths.reports/"T03_threats_audit.json").read_text(encoding="utf-8"))
    if audit.get("aggregation_policy", {}).get("version", 0) >= 4:
        from p2c.extract.threat_fix_report import build_fix_report
        return build_fix_report(config, limit=limit, dry_run=dry_run)
    exported=json.loads((config.paths.reports/"T03_threat_cards.json").read_text(encoding="utf-8"))
    provenance=json.loads((config.paths.kb/"cards_threat_provenance.json").read_text(encoding="utf-8"))
    complete_pilot=audit["paper_count"]==16 and audit["n_runs"]==3 and not audit["incomplete_papers"]
    high,low=exported["accepted"],exported["lowconf"]
    cards=high+low
    selected_evidence=[e for c in cards for e in c["evidence"]]
    cards_without_verified=[c["card_id"] for c in cards if not any(e["verified"] for e in c["evidence"])]
    prov={item["card_id"]:item for item in provenance}
    assert len(prov)==len(cards)==len({card["card_id"] for card in cards})
    by_source=defaultdict(list)
    for card in cards:
        by_source[prov[card["card_id"]]["source_paper_id"]].append(card)
    counts={
        "agreement":dict(sorted(Counter(f"{round(c['agreement']*audit['n_runs'])}/{audit['n_runs']}" for c in cards).items())),
        "severity_all":dict(Counter(c["severity"] for c in cards)),
        "severity_accepted":dict(Counter(c["severity"] for c in high)),
        "response_type_all":dict(Counter(c["response_type"] for c in cards)),
        "response_type_accepted":dict(Counter(c["response_type"] for c in high)),
        "layer_all":dict(Counter(c["layer"] for c in cards)),
        "layer_accepted":dict(Counter(c["layer"] for c in high)),
    }
    events=[]
    for line in (config.paths.llm_cache/"usage.jsonl").read_text(encoding="utf-8").splitlines():
        event=json.loads(line)
        if event.get("stage")=="threats" and event.get("run_id","").startswith(RUN_ID):
            events.append(event)
    provider_stats={}
    for event in events:
        p=provider_stats.setdefault(event["provider"],{"attempts":0,"success":0,"failed":0,"input_tokens":0,
            "output_tokens":0,"cache_read_input_tokens":0,"unknown_token_events":0,"selectors":set(),"actual_models":set()})
        p["attempts"]+=1
        p["success"]+=bool(event["success"])
        p["failed"]+=not event["success"]
        for field in ("input_tokens","output_tokens","cache_read_input_tokens"):
            p[field]+=event.get(field) or 0
        p["unknown_token_events"]+=event.get("input_tokens") is None or event.get("output_tokens") is None
        metadata=event.get("cli_metadata",{})
        if metadata.get("selected_default_model"):p["selectors"].add(metadata["selected_default_model"])
        if metadata.get("actual_model") and metadata["actual_model"]!="<synthetic>":p["actual_models"].add(metadata["actual_model"])
    for p in provider_stats.values():
        p["selectors"]=sorted(p["selectors"]);p["actual_models"]=sorted(p["actual_models"])
    other=[c for c in cards if c["motif_id"]=="GEN-OTHER"]
    other_high=[c for c in high if c["motif_id"]=="GEN-OTHER"]
    labels=Counter(c["motif_other_label"] for c in other)
    samples=random.Random(20261112).sample(sorted(high,key=lambda c:c["card_id"]),min(10 if limit is None else limit,len(high)))
    stats={"pilot_complete":complete_pilot,"papers":audit["paper_count"],"incomplete_papers":audit["incomplete_papers"],
           "accepted_cards":len(high),"lowconf_cards":len(low),"distributions":counts,
           "gen_other_cards":len(other),"gen_other_share":len(other)/len(cards) if cards else 0,
           "gen_other_labels":dict(labels),"gen_other_accepted_cards":len(other_high),
           "gen_other_accepted_share":len(other_high)/len(high) if high else 0,"providers":provider_stats,"sample_seed":20261112,
           "sample_card_ids":[c["card_id"] for c in samples],
           "selected_evidence":{"passed":sum(e["verified"] for e in selected_evidence),"total":len(selected_evidence)},
           "cards_without_verified_evidence":cards_without_verified,
           "accepted_cards_without_verified_evidence":[c["card_id"] for c in high if not any(e["verified"] for e in c["evidence"])]}
    if dry_run:
        return {"dry_run":True,**stats}
    processing_seconds=audit.get("first_complete_run_seconds") or audit["last_run_seconds"]
    stats["first_complete_run_seconds"]=processing_seconds
    verification_path=config.paths.reports/"T03_verification.json"
    verification=json.loads(verification_path.read_text(encoding="utf-8")) if verification_path.exists() else {}
    resume_path=config.paths.reports/"T03_resume_verification.json"
    resume=json.loads(resume_path.read_text(encoding="utf-8")) if resume_path.exists() else {}
    attempts=[{
        **{k:event.get(k) for k in ("created_at","request_hash","provider","run_id","stage","attempt","success","error_type",
                                  "input_tokens","output_tokens","cache_read_input_tokens","cache_creation_input_tokens")},
        "cli_version":event.get("cli_version"), "tools_used":event.get("cli_metadata",{}).get("tools_used"),
        "selected_default_model":event.get("cli_metadata",{}).get("selected_default_model"),
    } for event in events]
    write_json(config.paths.reports/"T03_provider_attempts.json",attempts)
    unsupported = [
        {"card":c,"provenance":prov[c["card_id"]],
         "checks":[check for paper in audit["papers"] if paper["source_paper_id"]==prov[c["card_id"]]["source_paper_id"]
                   for run in paper["runs"] if run["run_index"]==prov[c["card_id"]]["selected_run"]
                   for check in run.get("evidence_checks",[])
                   if any(check["quote"]==e["quote"] for e in c["evidence"])]}
        for c in cards if c["card_id"] in cards_without_verified
    ]
    write_json(config.paths.reports/"T03_unverified_cards.json",unsupported)
    lines=["# T03 威胁—应对卡 pilot", "",
        "**GATE：STOP。** "+("16 篇三轮抽取已完成，提交审查，等待放行。" if complete_pilot else "pilot 尚未完成，具体失败与待运行文档见下文。"),
        "","## Done","",
        "已处理 reviews/T03_pre_review.md 的 pilot 范围与 comment 要求；已处理 reviews/T02_fix_review.md 的验收语义与停止规则；T08 的 params_required 已在独立任务完成。",
        f"本次审计来源：{dict(Counter(p['role'] for p in audit['papers']))}，共 {audit['paper_count']} 个来源，每篇 {audit['n_runs']} 次。reply 留待 T04。comment 卡的 paper_id 指向被批评原文，来源 PDF、manifest 年份和所选 run 保存在 kb/cards_threat_provenance.json。",
        "schema 按设计和来源角色约束；motif 是枚举，layer 由 taxonomy 填写。适用母题的名称和机制全文进入 prompt。原文/应用卡只抽显式讨论的内容，method 卡区分通用机制与推荐应对。",
        "逐次 checkpoint、LLM 缓存、schema 校验、证据检查与原始页码审计齐备。引用仅使用真正送入模型的可用正文；参考文献和乱码页不参与校验。",
        "","## Stats","",
        f"来源文档 {audit['paper_count']}；计划逻辑请求 {audit['planned_requests']}；保留卡 {len(high)}；低置信度卡 {len(low)}。主批次墙钟 {processing_seconds:.3f} 秒。",
        f"所选卡引文匹配 {stats['selected_evidence']['passed']}/{stats['selected_evidence']['total']}；无任何可核验引文的卡 {len(cards_without_verified)} 张，其中保留卡 {len(stats['accepted_cards_without_verified_evidence'])} 张。引文格式合规另列，不与文本匹配混为一项。",
        f"pytest：{verification.get('pytest',{}).get('summary','最终验证记录见 T03_verification.json')}。",
        "agreement 是同一 motif 内同一威胁语句簇出现在不同 run 的轮数 / 3；同一轮内重复提及不多计，不同威胁不互相投票。>=2/3 进入 cards_threat.parquet，较低的进入 cards_threat_lowconf.parquet。",
        "同母题中的不同语句先做 NFKC、大小写和标点标准化，再按 token_set_ratio 所有两两相似度 >=70 的完整链接规则聚类；语句簇支持轮次存为 statement_support_runs；母题整体频率另存 motif_support_runs / motif_agreement。两者分开，避免把稳定母题下的单轮机制误作多轮支持。",
        "","### 每篇母题与证据",""]
    paper_rows=[]
    timing_rows=[]
    role_times=defaultdict(list)
    for paper in audit["papers"]:
        source=paper["source_paper_id"]
        source_cards=by_source[source]
        motifs=Counter(c["motif_id"] for c in source_cards)
        evidence=paper["evidence_total"]
        ratio=f"{paper['evidence_passed']}/{evidence} ({100*paper['evidence_passed']/evidence:.2f}%)" if evidence else "无可统计引文"
        accepted=sum(prov[c["card_id"]].get("retained", c["agreement"]>=2/3) for c in source_cards)
        paper_rows.append([source,paper["role"],paper["design"],"; ".join(f"{m}×{n}" for m,n in sorted(motifs.items())),accepted,len(source_cards)-accepted,ratio])
        starts=[datetime.fromisoformat(r["started_at"]) for r in paper["runs"] if r.get("started_at")]
        ends=[datetime.fromisoformat(r["completed_at"]) for r in paper["runs"] if r.get("completed_at")]
        span=round((max(ends)-min(starts)).total_seconds(),3) if starts and ends else None
        timing_rows.append([source,f"{paper['elapsed_seconds']:.3f}",f"{span:.3f}" if span is not None else "未完成"])
        if paper["complete"]:role_times[paper["role"]].append(paper["elapsed_seconds"])
    lines += [table(["来源 PDF","role","design","母题分布（卡数）","保留","低置信","所选卡引文匹配"],paper_rows),
              "","### 耗时与订阅额度估算","",
              "请求总秒数是三次请求的耗时之和；本篇跨度是首次请求开始至末次完成，包含并行重叠及排队间隔，不能相加作为批次墙钟。",
              "",table(["来源 PDF","三次请求总秒数","本篇起止跨度秒"],timing_rows),""]
    if all(role_times.get(role) for role in ("method","applied","original","comment")):
        method=mean(role_times["method"]);applied=mean(role_times["applied"])
        s2=mean(role_times["original"]+role_times["comment"])
        concurrency=config.llm.max_concurrency
        lower=(25*method+80*applied+16*s2)/concurrency/3600
        upper=(25*method+80*applied+20*s2)/concurrency/3600
        stats["time_estimate"]={"method_request_seconds_mean":method,"applied_request_seconds_mean":applied,
            "s2_request_seconds_mean":s2,"concurrency":concurrency,"plan_hours":[lower,upper]}
        lines += [f"按 PLAN 的约 25 篇 method、80 篇 applied、16–20 篇 S2 原文/comment 估计，{concurrency} 并发所需纯处理墙钟约 **{lower:.2f}–{upper:.2f} 小时**。",
                  "计算使用本次各角色三次请求总秒数的均值，组间假定不重复；如原文与 S3 重复应扣除。未计订阅限流等待、人工补 PDF 和其他阶段。当前本地 16 篇适用文档已在 pilot 范围内；该估算没有触发扩库调用。",""]
    if resume:
        refresh=resume["normalization_refresh"]; proof=resume["idempotent_resume"]
        lines += ["### 本地重聚合与断点验证","",
            f"大小写/标点标准化使保留卡 {refresh['before_accepted']}→{refresh['after_accepted']}，低置信度 {refresh['before_lowconf']}→{refresh['after_lowconf']}；模型响应未重抽，usage {refresh['usage_before']}→{refresh['usage_after']}。",
            f"再次复跑：48 skipped，parquet 未改变={proof['parquet_unchanged']}，usage {proof['usage_before']}→{proof['usage_after']}，复跑墙钟 {proof['resume_seconds']:.3f} 秒。完整证据见 T03_resume_verification.json。",""]
        if resume.get("agreement_policy_refresh"):
            shift=resume["agreement_policy_refresh"]
            lines += [f"同母题内同簇支持口径进一步使保留卡 {shift['before_accepted']}→{shift['after_accepted']}、低置信度 {shift['before_lowconf']}→{shift['after_lowconf']}。checkpoint 文件和 usage 未改变；原母题频率保留供审查。",""]
    lines += ["### 一致率分布","",table(["agreement","卡片数"],sorted(counts["agreement"].items())),""]
    if not audit["incomplete_papers"] and (config.paths.reports.parent/"figures/T03_agreement.png").exists():
        lines += ["![三轮抽取一致率分布](../figures/T03_agreement.png)","",
                  "[SVG](../figures/T03_agreement.svg) · [PDF](../figures/T03_agreement.pdf) · [PNG](../figures/T03_agreement.png) · [绘图代码](../figures/T03_agreement.py) · [QA 与绘图工作流来源](../figures/T03_agreement_QA.md)。PNG 为 600 DPI，SVG 保留文字，PDF 嵌入字体。",""]
    for key,title in (("response_type","应对方式"),("severity","严重度"),("layer","taxonomy layer")):
        all_counts=counts[key+"_all"];accepted_counts=counts[key+"_accepted"]
        lines += ["### "+title,"",table([key,"全部卡","保留卡"],[(k,all_counts.get(k,0),accepted_counts.get(k,0)) for k in sorted(set(all_counts)|set(accepted_counts))]),""]
    lines += ["### GEN-OTHER","",f"全部卡 {len(other)}/{len(cards)}（{100*stats['gen_other_share']:.2f}%）；保留卡 {len(other_high)}/{len(high)}（{100*stats['gen_other_accepted_share']:.2f}%）。标签按原始模型输出保留，不在抽取中扩展 taxonomy。",
              "",table(["label","卡数","来源 PDF"],[(label,n,", ".join(sorted({prov[c["card_id"]]["source_paper_id"] for c in other if c["motif_other_label"]==label}))) for label,n in sorted(labels.items())]),"","### Token 用量与实际后端",""]
    token_rows=[]
    for provider,p in provider_stats.items():
        token_rows.append([provider,p["attempts"],p["success"],p["failed"],p["input_tokens"],
                           p["cache_read_input_tokens"],p["output_tokens"],p["unknown_token_events"],
                           ", ".join(p["selectors"]) or "未回传",", ".join(p["actual_models"]) or "未回传"])
    lines += [table(["provider","网关尝试","成功","失败","input","其中缓存读取","output","用量未知事件","本机模型选择器","CLI 实际模型名"],token_rows),
              "","Codex input_tokens 已包含缓存输入，cache_read 为其中子集，没有再次相加。用量未知事件保留为未知，表内总数只累计可取得值。CLI 的 temperature/max_tokens 控制按既有后端限制忽略，config threats 仍为 0.7 / 16000。",
              "Claude 在首批请求遇到明确订阅限流后，各请求按上限重试，停发剩余排队项；auto 随后使用桌面版 Codex CLI 和本机默认选择器。Codex 有一次 CLIProcessError（日志显示内部网络重连超时），网关重试后成功。表内次数为网关 provider 调用，不是 CLI 内部 HTTP 重连次数；用量以 CLI 汇总为准。细节与官方依据见 T03_auto_provider.md，逐次安全记录见 T03_provider_attempts.json。所有调用均经 llm.py。",
              "","### Comment 对照",""]
    comparison=comment_comparison(config,cards,prov,audit["papers"])
    lines += [comparison,"",
              "## Samples","",f"固定 seed=20261112，从保留卡抽取 {len(samples)} 张全文。所有卡全文另见 T03_threat_cards.json。",""]
    for card in samples:
        p=prov[card["card_id"]]
        lines += ["### "+card["card_id"],"",f"来源：{p['source_paper_id']}，manifest 年份：{p.get('source_year')}；所选 run：{p['selected_run']+1}。",
                  "","~~~json",json.dumps(card,ensure_ascii=False,indent=2),"~~~",""]
    raw_checks=[c for p in audit["papers"] for r in p["runs"] for c in r.get("evidence_checks",[])]
    failures=[c for c in raw_checks if not c.get("verified",False)]
    math_pattern = re.compile(r"[\u03b1-\u03c9\u2211\u222b\u2264\u2265]")
    raw_format_flags = [
        {"source_paper_id":p["source_paper_id"], "run_index":r["run_index"], **c}
        for p in audit["papers"] for r in p["runs"] for c in r.get("evidence_checks", [])
        if math_pattern.search(c["quote"])
    ]
    selected_format_flags = [
        {"card_id":c["card_id"], "source_paper_id":prov[c["card_id"]]["source_paper_id"], **e}
        for c in cards for e in c["evidence"] if math_pattern.search(e["quote"])
    ]
    stats["quote_format_symbols"]={"raw":len(raw_format_flags),"selected":len(selected_format_flags)}
    write_json(config.paths.reports/"T03_quote_format_flags.json",
               {"raw":raw_format_flags,"selected":selected_format_flags})
    relocations=[c for c in raw_checks if c.get("relocated",False)]
    stats["raw_evidence"]={"passed":sum(c.get("verified",False) for c in raw_checks),"total":len(raw_checks),
                           "failed":len(failures),"relocated":len(relocations)}
    unstable=[p["card_id"] for p in provenance if len(p["statement_support_runs"])<2 and len(p["motif_support_runs"])>=2]
    stats["single_statement_support_under_stable_motif"]=unstable
    lines += ["## Failures","",
        f"当前批次失败请求 {audit['failed']}，取消 {audit['cancelled']}。未完成文档：{', '.join(audit['incomplete_papers']) or '无'}。所选卡逐篇证据不足 90%：{', '.join(audit['quality_failed']) or '无'}。",
        f"无通过核验引文的卡：{', '.join(cards_without_verified) or '无'}；其中保留集 {len(stats['accepted_cards_without_verified_evidence'])} 张。其原始引文、分数与支持轮次见 T03_unverified_cards.json，不能当作已核验引文使用。",
        f"全部原始三轮引文通过 {stats['raw_evidence']['passed']}/{len(raw_checks)}；失败 {len(failures)}；唯一规范化精确匹配修正页码 {len(relocations)}。详细失败和修正轨迹保留在 T03_threats_audit.json，不把失败证据标为通过。",
        f"原始三轮中 {len(raw_format_flags)} 条、所选卡中 {len(selected_format_flags)} 条引文含希腊字母或数学运算/不等式符号，未完全遵守纯文字引文规则。文本匹配 verified 不等于格式合规。完整来源、页码与原句见 T03_quote_format_flags.json；未擅自删改原始模型结果。",
        "","### 输入截断与排除",""]
    trunc=[]
    for p in audit["papers"]:
        s=p["input_stats"]
        if s["truncated"]:
            partial=[n for n in s["truncated_pages"] if n in s["included_pages"]]
            omitted=[n for n in s["truncated_pages"] if n not in s["included_pages"]]
            trunc.append(f"- {p['source_paper_id']}：{s['input_characters']}/{s['available_characters']} 字符；部分输入页 {partial}，未输入页 {omitted}。")
        if s.get("excluded_pages"):
            lines.append(f"- {p['source_paper_id']}：乱码页 {s['excluded_pages']} 已排除。")
    lines += trunc or ["- 没有文档因字符上限截断。"]
    lines += ["","## Deviations","",
        "页码重定位是本轮继续修复中新增的保守元数据修正，依据为唯一、长、连续、规范化精确匹配；原引用页与原失败结果完整保留，原有 ±1 页模糊匹配规则不变。见 T03_page_relocation.md。",
        "PLAN 对同一 motif 内存在多条不同威胁时的频率口径未细化。初稿按母题整体频率会让不同威胁互投，甚至使唯一引文不通过的单轮卡获 2/3。按 reviews/T02_fix_review.md 对语义边界采用合理解释的指示，本轮保守地改为同母题内同一语句簇支持轮数；原母题频率仍完整保留，供审查回退。母题多轮出现但语句仅单轮的 "+str(len(unstable))+" 张卡均不进入保留集。",
        "订阅限流时补充批处理级 auto 后端选择，未改变用户模型选择器。CLI 忽略温度使 agreement 不是受控温度实验的置信概率。",
        "","## Open questions","",
        "请审查 GEN-OTHER 标签、comment 与预期母题差异、细分语句稳定性，以及页码修正政策。sidecar.source_year 当前记录 manifest 年份。T04/T05 对原文/应用论文还应联结 DesignCard.year 与 extraction_meta.manifest_year 取较早者；comment 的 manifest 已记录所用 WP/正式版本年。引用页属于来源 PDF，get_card 也应使用 source_paper_id 映射原文件，避免依据目标原文 ID 取错页。",
        "","## How to verify","",
        "~~~powershell",
        "& '.\\.venv\\Scripts\\python.exe' -m pytest -q",
        "& '.\\.venv\\Scripts\\python.exe' -m p2c threats --dry-run --limit 16",
        "& '.\\.venv\\Scripts\\python.exe' -m p2c threats --limit 16",
        "& '.\\.venv\\Scripts\\python.exe' -m p2c threats-report",
        "~~~","",
        "输入和配置不变时，抽取复跑应 48 skipped，usage 不增加，parquet 内容不变。图件使用已配置的绘图 Python 环境运行 figures/T03_agreement.py。",
        "","已在 GATE 停下。未运行 reply critique、扩库抽取、T04 或后续任务。",""]
    write_json(config.paths.reports/"T03_pilot_stats.json",stats)
    (config.paths.reports/"T03_pilot.md").write_text("\n".join(lines),encoding="utf-8")
    return {"report":str(config.paths.reports/"T03_pilot.md"),"papers":stats["papers"],
            "accepted_cards":len(high),"lowconf_cards":len(low),"samples":len(samples),
            "incomplete_papers":audit["incomplete_papers"]}

"""Rebuild the T04 delivery report from local, audited artifacts only."""

import hashlib
import json
from collections import Counter

import pyarrow.parquet as pq

from p2c.extract.threat_report import table
from p2c.ingest.candidates import read_csv


def build_report(config, *, limit=None, dry_run=False):
    if limit is not None and limit<0:raise ValueError("limit must be nonnegative")
    folder=config.paths.reports
    audit=json.loads((folder/"T04_critique_initial_audit.json").read_text(encoding="utf-8"))
    verification=json.loads((folder/"T04_verification.json").read_text(encoding="utf-8"))
    stats=json.loads((folder/"T04_kb_stats.json").read_text(encoding="utf-8"))
    cards=pq.read_table(config.paths.kb/"cards_critique.parquet").to_pylist()
    provenance={p["card_id"]:p for p in json.loads((config.paths.kb/"cards_critique_provenance.json").read_text(encoding="utf-8"))}
    _,pairs=read_csv(config.paths.manifest/"comment_pairs_v1.csv",require_paper_id=False)
    pairs=[p for p in pairs if p["verified_by_user"].lower()=="true"]
    threats=pq.read_table(config.paths.kb/"cards_threat.parquet").to_pylist()
    tprov={p["card_id"]:p for p in json.loads((config.paths.kb/"cards_threat_provenance.json").read_text(encoding="utf-8"))}
    rates=pq.read_table(config.paths.kb/"base_rates.parquet").to_pylist()
    truncations=[]
    for state in audit["pairs"]:
        for source,item in state["input_stats"].items():
            if item["truncated"]:
                truncations.append({"pair_id":state["pair_id"],"source_paper_id":source,
                    "input_characters":item["input_characters"],"available_characters":item["available_characters"],
                    "partial_pages":[n for n in item["truncated_pages"] if n in item["included_pages"]],
                    "omitted_pages":[n for n in item["truncated_pages"] if n not in item["included_pages"]]})
    comparison=[]
    for p in pairs:
        card=next(c for c in cards if c["critique_paper_id"]==p["comment_paper_id"])
        expected=set(p["expected_motifs"].split(";")); observed=set(card["motif_ids"])
        comparison.append({"pair_id":p["pair_id"],"expected":sorted(expected),"actual":sorted(observed),
            "missing":sorted(expected-observed),"extra":sorted(observed-expected),"verdict":card["verdict"]})
    if dry_run:return {"cards":len(cards),"rates":len(rates),"comparison":comparison}
    lines=["# T04：批评卡、知识库与累计基率","",
        "**T04 完成并停下，等待审查；未执行 T05 或全量扩库。**","",
        "## Done","",
        "已处理 reviews/T03_review.md 的达标后直接进入 T04 指令。T03-fix 已提交 0a4f5bd；两项硬门槛通过，详见 reports/T03_fix.md。",
        "对 3 组 verified comment/reply 成对抽取 CritiqueCard，全部 LLM 调用经过 llm.py。"
        "响应模型按设计限定母题枚举，并要求每一份输入都有引文，source_paper_id 被约束为本组文档 ID。"
        "最终 CritiqueCard 保持 PLAN 字段；每条引文的来源 PDF 与可用年份另存 cards_critique_provenance.json。",
        "comment 元数据来自已核实的所用版本，综合 verdict 仅根据给定 comment/reply；不是对文献最终共识的断言。"
        "expected_motifs 只在抽取后用于本报告，从未送入 prompt。",
        "全部当前语料入库：19 篇本地 PDF（4 method、6 applied、3 original、3 comment、3 reply）；"
        "A 合并 self 与 CCIE，并以 self 替代 5 张匹配的 CCIE 卡；B 只装入 155 张保留威胁卡，102 张低置信度卡不参与检索。","",
        "## Stats","",
        "### Critique 与预期母题","",
        table(["pair","预期","实际","未抽出","额外","verdict"],[[c["pair_id"],"; ".join(c["expected"]),"; ".join(c["actual"]),
            "; ".join(c["missing"]),"; ".join(c["extra"]),c["verdict"]] for c in comparison]),"",
        "Ciccone 的综合 CritiqueCard 仅列 IV-INSTRUMENT-SPEC，未列 ANY-DYNAMICS；T03 的评论威胁卡已保留两者。"
        "这说明一次综合抽取的覆盖范围有差异，不能据此推断评论没有动态批评，也不人工补入预期标签。",
        "Albouy 的额外 IV-INFERENCE-LEVERAGE 对应共享死亡率数据的误差相关；Foote 的额外 DID-PT-TREND 对应既有犯罪差异与后续趋势。下列原句提供差异的来源依据。",""]
    for source,motif in (("albouy2012institutions","IV-INFERENCE-LEVERAGE"),
                         ("ciccone2011conflict","ANY-DYNAMICS"),("foote2008crime","DID-PT-TREND")):
        candidates=[c for c in threats if tprov[c["card_id"]]["source_paper_id"]==source and c["motif_id"]==motif]
        quote=next(e for c in candidates for e in c["evidence"] if e["verified"])
        lines += [f"- {source}，{motif}，来源 PDF 物理第 {quote['page']} 页：","","> "+" ".join(quote["quote"].split()),""]
    lines += ["### 版本与时间可用性","",
        table(["卡","comment 元数据年","输入版本年份","综合卡可用年"],[
            [c["card_id"],c["year"],json.dumps(provenance[c["card_id"]]["source_years"],ensure_ascii=False),
             provenance[c["card_id"]]["available_year"]] for c in cards]),"",
        "Albouy 使用 2006 年工作论文、AJR reply 为 2012 正式版；reply 明确针对更新后的评论。"
        "Foote 使用 2008 修订稿，而 Donohue reply 是 2006 工作论文。因版本不完全同期，综合判断限于当前提供文本，"
        "不能解释成较早回复已回应较晚评论的所有修订。",
        "原文/应用论文的 available_year 取 DesignCard.year、extraction_meta.manifest_year 和清单年份的较早值；"
        "评论威胁卡使用评论所用版本年，并不早于目标原文。综合批评卡取所有输入版本的最晚年；"
        "基础年份保留 comment 年，额外 available_year 防止 2006 年查询泄漏 2012 年回复。"
        "数据库与两个索引都保留 available_year，T05 再实现查询过滤。","",
        "### 输入截断","",
        table(["pair","来源 PDF","输入/可用字符","部分输入页","未输入页"],[
            [t["pair_id"],t["source_paper_id"],f"{t['input_characters']}/{t['available_characters']}",
             t["partial_pages"],t["omitted_pages"]] for t in truncations]),"",
        "critique 使用当前默认 300000 字符的成对输入总预算。institutions 两文合计 303954 个可用字符；"
        "Albouy comment 全部输入，AJR reply 输入 156126/160080 字符，第 30 页尾部与第 31 页共约 3954 字符未输入。"
        "其他两组的 comment/reply 均未截断。所有证据仅对实际输入校验，综合 verdict 不覆盖未输入尾页；"
        "此限制与提供版本不同期的问题一并交审查，不声称读取了回复全文。",
        "### 运行与用量","",
        table(["pair","累计请求秒数","核验引文","provider","模型选择器","input","output","缓存读取"],[
            [s["pair_id"],s["elapsed_seconds"],f"{s['evidence_passed']}/{s['evidence_total']}",s["provider"],
             (s.get("cli_metadata") or {}).get("selected_default_model") or s["model"],
             s["usage"].get("input_tokens"),s["usage"].get("output_tokens"),s["usage"].get("cache_read_input_tokens")] for s in audit["pairs"]]),"",
        f"2 并发的实际批次墙钟 {audit['last_run_seconds']} 秒；共 3 次成功逻辑请求，19/19 引文核验通过。"
        "沿用当前语料抽取成功的 Codex 后端，没有改变模型选择器。CLI 实际模型名未回传时不从选择器冒充推断；"
        "temperature/max_tokens 对 CLI 的限制沿用 T01b，critique 配置为 0/8192。",
        "重复运行：3 组全部 skipped，usage 141→141，批评卡、数据库和基率 parquet 的 SHA-256 与修改时间均不变。"
        "详见 T04_verification.json。","",
        "### kb stats 原始输出","","~~~json",json.dumps(stats,ensure_ascii=False,indent=2),"~~~","",
        "### 威胁基率的统计口径","",
        "分母仅为当前 9 篇 self original/applied 论文，按 design、领域和累计年份取唯一 paper_id；"
        "没有抽出某母题的论文仍在分母中。CCIE 轻量卡、method 通用卡和评论文档不作为新增分母。"
        "评论提出的威胁计入目标原文，在评论可用年以后生效。相同论文同一母题的多张卡只计一次。",
        "field=None 表示总体；有值时取 x/y JEL 首字母的并集，同一论文可属于多个领域，因此不可跨领域求和。"
        "部分 self JEL 是推断值，仍保留 jel_source。",
        "share=n_papers_with_motif/n_papers_design；share_unaddressed 的分母是出现该母题的论文数，"
        "若该论文任一可用 instance 卡标为 not_addressed 或 acknowledged_not_addressed，则在分子计一次。"
        "这不是对 reply 是否彻底解决问题的最终裁决。severity_dist 取每篇最高严重度，三档合计等于母题论文数。",
        "n_critiques 按可用综合批评卡的目标与 motif_ids 去重计数。年份只在统计会变化的事件年输出，"
        "查询应取不晚于 as_of_year 的最近累计快照。n 是对应设计分母，n<10 标 small_sample。",
        "当前最大分母 DID=3、IV=4、SSIV=2；3779 行均 small_sample。它们描述这个 pilot，不能视为总体识别风险。"
        "当前最晚事件年为 2016，源于使用工作论文年份；不等于所有论文的正式发表年。",
        "method_usage 沿用 T01 已审查口径，465 行，未与 self 分母混合。5 年分箱的 as_of 查询应排除 period_end 晚于截止年的箱，具体过滤留在 T05。","",
        "### threat_rates 前 20 行","",
        table(["design","motif","field","as_of","n_design","n_motif","share","unaddressed","severity","n_critiques","source","n","small_sample"],[
            [r["design"],r["motif_id"],r["field"],r["as_of_year"],r["n_papers_design"],r["n_papers_with_motif"],
             round(r["share"],4),round(r["share_unaddressed"],4),r["severity_dist"],r["n_critiques"],r["source"],r["n"],r["small_sample"]]
            for r in rates[:20 if limit is None else limit]]),"",
        "### 产物与索引","",
        "kb/kb.duckdb 包含 design_cards、threat_cards、critique_cards、base_rates_threat、base_rates_method、papers 六表。"
        "papers 是 19 篇本地清单记录；CCIE 论文元数据在 design_cards。kb/base_rates.parquet 是威胁基率的规范文件。",
        "BM25 A：title、research_question、x/y concept 与 variable、variation_source；"
        "B：threat_statement、mechanism、response_detail。使用本机 bm25s 0.3.16 的 tokenize/index/save/load API，"
        "保存有序 card_id 映射和可用年份。已加载真实 9721/155 文档索引并完成返回文档和非负分数检查；"
        "这只是索引冒烟，不是 T05 的排序与检索质量验收。",
        "相同输入哈希及完整索引文件时构建跳过；缺失索引组件时重建。发布前在暂存目录构建，旧数据库和索引备份在 cache/kb_build_backups。"
        "数据库、索引、原始 PDF、CCIE 和缓存不进 git。","",
        "## Samples",""]
    for c in cards:
        lines += ["### "+c["card_id"],"","~~~json",json.dumps(c,ensure_ascii=False,indent=2),"~~~","",
                  "引文对应来源 PDF（与 evidence 数组顺序一致）："+", ".join(provenance[c["card_id"]]["evidence_sources"]),""] 
    lines += ["## Failures","","本次 T04 的 3 次逻辑请求均成功，19/19 引文通过；没有未完成组。"
        "未解决的覆盖差异：Ciccone CritiqueCard 缺少预期 ANY-DYNAMICS，已保留原始模型结果和原句依据供审查。","",
        "## Deviations","","按 PLAN §4.4 使用 kb/base_rates.parquet；DuckDB 中对应表名 base_rates_threat。"
        "为跨 PDF 引文和时间防泄漏新增来源 sidecar、数据库 available_year/evidence_sources 列，未改变 CritiqueCard 的规定字段。"
        "抽取响应中的来源字段与最终卡片字段分开，schemas.py 为唯一来源，JSON Schema 已重新导出。"
        "T03 报告的 usage 汇总也限定为 threats 阶段，避免后续 T04 调用被重复计入。","",
        "## Open questions","","请审查 Ciccone 综合卡是否需要补入 ANY-DYNAMICS，以及当前非同期工作论文/正式回复配对的解释边界。"
        "另请审查是否提高 critique 输入上限，以纳入 AJR reply 未输入的约 3954 字符。"
        "后续评测草稿须按 T06 GATE 人工核对；本轮没有擅自把 expected_motifs 当作抽取结果。","",
        "## How to verify","","~~~powershell",
        "& '.\\.venv\\Scripts\\python.exe' -m pytest -q",
        "& '.\\.venv\\Scripts\\python.exe' -m p2c critique --dry-run",
        "& '.\\.venv\\Scripts\\python.exe' -m p2c critique",
        "& '.\\.venv\\Scripts\\python.exe' -m p2c kb build",
        "& '.\\.venv\\Scripts\\python.exe' -m p2c kb stats","~~~","",
        "pytest："+verification.get("pytest",{}).get("summary","见 T04_verification.json")+"。"
        "复跑应 3 skipped、kb build 为 unchanged，usage 不增加。时间截断、唯一论文计数、空母题、small_sample 边界、"
        "来源证据映射、去重和真实 BM25 保存/加载的单测已通过。",
        "受保护文件 SHA-256：","","~~~json",
        json.dumps({n:hashlib.sha256((folder.parent/n).read_bytes()).hexdigest() for n in (
            "docs/PLAN_v1.md","specs/threat_taxonomy_v1.yaml","specs/diagnostics_v1.yaml")},indent=2),"~~~",""]
    (folder/"T04_knowledge_base.md").write_text("\n".join(lines),encoding="utf-8")
    (folder/"T04_comment_comparison.json").write_text(json.dumps(comparison,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return {"report":str(folder/"T04_knowledge_base.md"),"cards":len(cards),"rates":len(rates)}

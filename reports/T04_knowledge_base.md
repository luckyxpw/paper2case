# T04：批评卡、知识库与累计基率

**T04 完成并停下，等待审查；未执行 T05 或全量扩库。**

## Done

已处理 reviews/T03_review.md 的达标后直接进入 T04 指令。T03-fix 已提交 0a4f5bd；两项硬门槛通过，详见 reports/T03_fix.md。
对 3 组 verified comment/reply 成对抽取 CritiqueCard，全部 LLM 调用经过 llm.py。响应模型按设计限定母题枚举，并要求每一份输入都有引文，source_paper_id 被约束为本组文档 ID。最终 CritiqueCard 保持 PLAN 字段；每条引文的来源 PDF 与可用年份另存 cards_critique_provenance.json。
comment 元数据来自已核实的所用版本，综合 verdict 仅根据给定 comment/reply；不是对文献最终共识的断言。expected_motifs 只在抽取后用于本报告，从未送入 prompt。
全部当前语料入库：19 篇本地 PDF（4 method、6 applied、3 original、3 comment、3 reply）；A 合并 self 与 CCIE，并以 self 替代 5 张匹配的 CCIE 卡；B 只装入 155 张保留威胁卡，102 张低置信度卡不参与检索。

## Stats

### Critique 与预期母题

| pair | 预期 | 实际 | 未抽出 | 额外 | verdict |
|---|---|---|---|---|---|
| institutions | ANY-DATA-ERROR; IV-EXCLUSION; IV-INDEPENDENCE; IV-WEAK | ANY-DATA-ERROR; IV-EXCLUSION; IV-INDEPENDENCE; IV-INFERENCE-LEVERAGE; IV-WEAK |  | IV-INFERENCE-LEVERAGE | disputed |
| rainfall | ANY-DYNAMICS; IV-INSTRUMENT-SPEC | IV-INSTRUMENT-SPEC | ANY-DYNAMICS |  | disputed |
| abortion | ANY-DATA-ERROR; DID-INFERENCE; DID-MEASUREMENT | ANY-DATA-ERROR; DID-INFERENCE; DID-MEASUREMENT; DID-PT-TREND |  | DID-PT-TREND | disputed |

Ciccone 的综合 CritiqueCard 仅列 IV-INSTRUMENT-SPEC，未列 ANY-DYNAMICS；T03 的评论威胁卡已保留两者。这说明一次综合抽取的覆盖范围有差异，不能据此推断评论没有动态批评，也不人工补入预期标签。
Albouy 的额外 IV-INFERENCE-LEVERAGE 对应共享死亡率数据的误差相关；Foote 的额外 DID-PT-TREND 对应既有犯罪差异与后续趋势。下列原句提供差异的来源依据。

- albouy2012institutions，IV-INFERENCE-LEVERAGE，来源 PDF 物理第 14 页：

> Note that as mortality data are shared by some countries, any measurement error will be shared by those countries, introducing serial correlation into the residuals known as “clustering” (see Moulton, 1990).

- ciccone2011conflict，ANY-DYNAMICS，来源 PDF 物理第 8 页：

> Hence, the implicit assumption when using conflict incidence instead of conflict onset as the dependent variable is that rainfall affects conflict onset and conflict continuation in the same way.

- foote2008crime，DID-PT-TREND，来源 PDF 物理第 10 页：

> States with high abortion rates in the past would see their crime rates fall the most, because their high abortion rates would proxy for those factors that are losing their signiﬁcance in driving crime.

### 版本与时间可用性

| 卡 | comment 元数据年 | 输入版本年份 | 综合卡可用年 |
|---|---|---|---|
| C:albouy2012institutions | 2006 | {"albouy2012institutions": 2006, "acemoglu2012institutions": 2012} | 2012 |
| C:ciccone2011conflict | 2011 | {"ciccone2011conflict": 2011, "miguel2011conflict": 2011} | 2011 |
| C:foote2008crime | 2008 | {"foote2008crime": 2008, "donohue2008crime": 2006} | 2008 |

Albouy 使用 2006 年工作论文、AJR reply 为 2012 正式版；reply 明确针对更新后的评论。Foote 使用 2008 修订稿，而 Donohue reply 是 2006 工作论文。因版本不完全同期，综合判断限于当前提供文本，不能解释成较早回复已回应较晚评论的所有修订。
原文/应用论文的 available_year 取 DesignCard.year、extraction_meta.manifest_year 和清单年份的较早值；评论威胁卡使用评论所用版本年，并不早于目标原文。综合批评卡取所有输入版本的最晚年；基础年份保留 comment 年，额外 available_year 防止 2006 年查询泄漏 2012 年回复。数据库与两个索引都保留 available_year，T05 再实现查询过滤。

### 输入截断

| pair | 来源 PDF | 输入/可用字符 | 部分输入页 | 未输入页 |
|---|---|---|---|---|
| institutions | acemoglu2012institutions | 156126/160080 | [30] | [31] |

critique 使用当前默认 300000 字符的成对输入总预算。institutions 两文合计 303954 个可用字符；Albouy comment 全部输入，AJR reply 输入 156126/160080 字符，第 30 页尾部与第 31 页共约 3954 字符未输入。其他两组的 comment/reply 均未截断。所有证据仅对实际输入校验，综合 verdict 不覆盖未输入尾页；此限制与提供版本不同期的问题一并交审查，不声称读取了回复全文。
### 运行与用量

| pair | 累计请求秒数 | 核验引文 | provider | 模型选择器 | input | output | 缓存读取 |
|---|---|---|---|---|---|---|---|
| institutions | 42.586 | 8/8 | codex_cli | gpt-6.1-sol | 86949 | 918 | 0 |
| rainfall | 38.264 | 4/4 | codex_cli | gpt-6.1-sol | 29105 | 977 | 0 |
| abortion | 38.542 | 7/7 | codex_cli | gpt-6.1-sol | 43662 | 940 | 0 |

2 并发的实际批次墙钟 76.825 秒；共 3 次成功逻辑请求，19/19 引文核验通过。沿用当前语料抽取成功的 Codex 后端，没有改变模型选择器。CLI 实际模型名未回传时不从选择器冒充推断；temperature/max_tokens 对 CLI 的限制沿用 T01b，critique 配置为 0/8192。
重复运行：3 组全部 skipped，usage 141→141，批评卡、数据库和基率 parquet 的 SHA-256 与修改时间均不变。详见 T04_verification.json。

### kb stats 原始输出

~~~json
{
  "dry_run": false,
  "counts": {
    "design_cards": 9721,
    "threat_cards": 155,
    "critique_cards": 3,
    "base_rates_threat": 3779,
    "base_rates_method": 465,
    "papers": 19
  },
  "design_by_source": [
    {
      "design": "DID",
      "source": "ccie_light",
      "n": 6763
    },
    {
      "design": "DID",
      "source": "self",
      "n": 3
    },
    {
      "design": "IV",
      "source": "ccie_light",
      "n": 2903
    },
    {
      "design": "IV",
      "source": "self",
      "n": 4
    },
    {
      "design": "SSIV",
      "source": "ccie_light",
      "n": 46
    },
    {
      "design": "SSIV",
      "source": "self",
      "n": 2
    }
  ],
  "threat_by_kind": [
    {
      "design": "DID",
      "card_kind": "generic",
      "n": 26
    },
    {
      "design": "DID",
      "card_kind": "instance",
      "n": 37
    },
    {
      "design": "IV",
      "card_kind": "generic",
      "n": 11
    },
    {
      "design": "IV",
      "card_kind": "instance",
      "n": 48
    },
    {
      "design": "SSIV",
      "card_kind": "generic",
      "n": 11
    },
    {
      "design": "SSIV",
      "card_kind": "instance",
      "n": 22
    }
  ],
  "threat_rates_years": [
    1991,
    2016
  ],
  "max_threat_denominator": 4,
  "all_threat_rates_small_sample": true
}
~~~

### 威胁基率的统计口径

分母仅为当前 9 篇 self original/applied 论文，按 design、领域和累计年份取唯一 paper_id；没有抽出某母题的论文仍在分母中。CCIE 轻量卡、method 通用卡和评论文档不作为新增分母。评论提出的威胁计入目标原文，在评论可用年以后生效。相同论文同一母题的多张卡只计一次。
field=None 表示总体；有值时取 x/y JEL 首字母的并集，同一论文可属于多个领域，因此不可跨领域求和。部分 self JEL 是推断值，仍保留 jel_source。
share=n_papers_with_motif/n_papers_design；share_unaddressed 的分母是出现该母题的论文数，若该论文任一可用 instance 卡标为 not_addressed 或 acknowledged_not_addressed，则在分子计一次。这不是对 reply 是否彻底解决问题的最终裁决。severity_dist 取每篇最高严重度，三档合计等于母题论文数。
n_critiques 按可用综合批评卡的目标与 motif_ids 去重计数。年份只在统计会变化的事件年输出，查询应取不晚于 as_of_year 的最近累计快照。n 是对应设计分母，n<10 标 small_sample。
当前最大分母 DID=3、IV=4、SSIV=2；3779 行均 small_sample。它们描述这个 pilot，不能视为总体识别风险。当前最晚事件年为 2016，源于使用工作论文年份；不等于所有论文的正式发表年。
method_usage 沿用 T01 已审查口径，465 行，未与 self 分母混合。5 年分箱的 as_of 查询应排除 period_end 晚于截止年的箱，具体过滤留在 T05。

### threat_rates 前 20 行

| design | motif | field | as_of | n_design | n_motif | share | unaddressed | severity | n_critiques | source | n | small_sample |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| IV | ANY-SPILLOVER | None | 1991 | 1 | 0 | 0.0 | 0.0 | {'high': 0, 'medium': 0, 'low': 0} | 0 | self_instance_cards | 1 | True |
| IV | ANY-BAD-CONTROLS | None | 1991 | 1 | 0 | 0.0 | 0.0 | {'high': 0, 'medium': 0, 'low': 0} | 0 | self_instance_cards | 1 | True |
| IV | IV-EXCLUSION | None | 1991 | 1 | 1 | 1.0 | 0.0 | {'high': 0, 'medium': 1, 'low': 0} | 0 | self_instance_cards | 1 | True |
| IV | IV-INDEPENDENCE | None | 1991 | 1 | 1 | 1.0 | 0.0 | {'high': 0, 'medium': 1, 'low': 0} | 0 | self_instance_cards | 1 | True |
| IV | IV-REUSED | None | 1991 | 1 | 0 | 0.0 | 0.0 | {'high': 0, 'medium': 0, 'low': 0} | 0 | self_instance_cards | 1 | True |
| IV | IV-WEAK | None | 1991 | 1 | 0 | 0.0 | 0.0 | {'high': 0, 'medium': 0, 'low': 0} | 0 | self_instance_cards | 1 | True |
| IV | IV-MANY | None | 1991 | 1 | 0 | 0.0 | 0.0 | {'high': 0, 'medium': 0, 'low': 0} | 0 | self_instance_cards | 1 | True |
| IV | IV-MONOTONICITY | None | 1991 | 1 | 0 | 0.0 | 0.0 | {'high': 0, 'medium': 0, 'low': 0} | 0 | self_instance_cards | 1 | True |
| IV | IV-LATE-INTERPRETATION | None | 1991 | 1 | 1 | 1.0 | 0.0 | {'high': 0, 'medium': 1, 'low': 0} | 0 | self_instance_cards | 1 | True |
| IV | IV-COVARIATE-WEIGHTING | None | 1991 | 1 | 0 | 0.0 | 0.0 | {'high': 0, 'medium': 0, 'low': 0} | 0 | self_instance_cards | 1 | True |
| IV | IV-INFERENCE-LEVERAGE | None | 1991 | 1 | 0 | 0.0 | 0.0 | {'high': 0, 'medium': 0, 'low': 0} | 0 | self_instance_cards | 1 | True |
| IV | IV-OLS-GAP | None | 1991 | 1 | 0 | 0.0 | 0.0 | {'high': 0, 'medium': 0, 'low': 0} | 0 | self_instance_cards | 1 | True |
| IV | IV-FORBIDDEN | None | 1991 | 1 | 0 | 0.0 | 0.0 | {'high': 0, 'medium': 0, 'low': 0} | 0 | self_instance_cards | 1 | True |
| IV | ANY-DATA-ERROR | None | 1991 | 1 | 1 | 1.0 | 0.0 | {'high': 0, 'medium': 1, 'low': 0} | 0 | self_instance_cards | 1 | True |
| IV | IV-INSTRUMENT-SPEC | None | 1991 | 1 | 0 | 0.0 | 0.0 | {'high': 0, 'medium': 0, 'low': 0} | 0 | self_instance_cards | 1 | True |
| IV | IV-MECHANICAL | None | 1991 | 1 | 0 | 0.0 | 0.0 | {'high': 0, 'medium': 0, 'low': 0} | 0 | self_instance_cards | 1 | True |
| IV | IV-SPATIAL | None | 1991 | 1 | 0 | 0.0 | 0.0 | {'high': 0, 'medium': 0, 'low': 0} | 0 | self_instance_cards | 1 | True |
| IV | IV-SPECIFICATION-SEARCH | None | 1991 | 1 | 0 | 0.0 | 0.0 | {'high': 0, 'medium': 0, 'low': 0} | 0 | self_instance_cards | 1 | True |
| IV | ANY-MISSING-INTERCEPT | None | 1991 | 1 | 0 | 0.0 | 0.0 | {'high': 0, 'medium': 0, 'low': 0} | 0 | self_instance_cards | 1 | True |
| IV | ANY-SAMPLE-SELECTION | None | 1991 | 1 | 0 | 0.0 | 0.0 | {'high': 0, 'medium': 0, 'low': 0} | 0 | self_instance_cards | 1 | True |

### 产物与索引

kb/kb.duckdb 包含 design_cards、threat_cards、critique_cards、base_rates_threat、base_rates_method、papers 六表。papers 是 19 篇本地清单记录；CCIE 论文元数据在 design_cards。kb/base_rates.parquet 是威胁基率的规范文件。
BM25 A：title、research_question、x/y concept 与 variable、variation_source；B：threat_statement、mechanism、response_detail。使用本机 bm25s 0.3.16 的 tokenize/index/save/load API，保存有序 card_id 映射和可用年份。已加载真实 9721/155 文档索引并完成返回文档和非负分数检查；这只是索引冒烟，不是 T05 的排序与检索质量验收。
相同输入哈希及完整索引文件时构建跳过；缺失索引组件时重建。发布前在暂存目录构建，旧数据库和索引备份在 cache/kb_build_backups。数据库、索引、原始 PDF、CCIE 和缓存不进 git。

## Samples

### C:albouy2012institutions

~~~json
{
  "critique_type": "comment",
  "venue": "UC Berkeley CIDER Working Paper",
  "year": 2006,
  "authors": [
    "David Albouy"
  ],
  "motif_ids": [
    "ANY-DATA-ERROR",
    "IV-INDEPENDENCE",
    "IV-EXCLUSION",
    "IV-WEAK",
    "IV-INFERENCE-LEVERAGE"
  ],
  "critique_summary": "Albouy challenges inconsistent mortality-rate selection, incomparable soldier and laborer conditions, and questionable geographic assignments; his revisions, source controls, and sample restrictions weaken the first stage and often produce unbounded IV confidence regions. He also argues that prior settlement and development can affect measured mortality, compromising instrument independence, and questions whether settlement affects income exclusively through property-rights institutions. AJR defend the historical assignments, dispute campaign classifications, and report that alternative mortality sources, capping extreme rates, and excluding Gambia generally restore precision and positive institutional effects. The supplied accounts remain divided over defensible data construction and robustness checks, and the 2012 reply explicitly addresses a later comment version rather than all concerns in the supplied 2006 comment.",
  "verdict": "disputed",
  "evidence": [
    {
      "quote": "When various methods are used to deal with these issues, the first-stage relationship between mortality and expropriation risk is no longer robust and typically insignificant.",
      "page": 2,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "If measured mortality rates are negatively related to economic development in the nineteenth century, and early development is positively related to current development, then this creates a bias in favor of AJR’s hypothesis.",
      "page": 9,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Particularly difficult to accept  is the assumption that European settlement affected property rights institutions and nothing else which affected later output.",
      "page": 19,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "This analysis does not disprove AJR’s  theoretical hypotheses  that  potential\n\nEuropean settler mortality rates had a strong effect on property rights institutions, or that\n\nthese rights in turn had a large impact on economic performance.",
      "page": 20,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "His results depend on this inconsistent and inaccurate coding.",
      "page": 3,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Different sources of data for Latin America and different benchmarking\nprocedures lead to very similar and robust results.",
      "page": 16,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "In Albouy’s preferred sample, our first stage is weakened as soon as covariates are\nadded.",
      "page": 18,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "These results are not specific to capping\nthe potential settler mortality rate at 250—they apply with a range of reasonable\ncaps as we show next.",
      "page": 13,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "card_id": "C:albouy2012institutions",
  "target_paper_id": "acemoglu2001institutions",
  "critique_paper_id": "albouy2012institutions",
  "reply_paper_id": "acemoglu2012institutions"
}
~~~

引文对应来源 PDF（与 evidence 数组顺序一致）：albouy2012institutions, albouy2012institutions, albouy2012institutions, albouy2012institutions, acemoglu2012institutions, acemoglu2012institutions, acemoglu2012institutions, acemoglu2012institutions

### C:ciccone2011conflict

~~~json
{
  "critique_type": "comment",
  "venue": "American Economic Journal: Applied Economics",
  "year": 2011,
  "authors": [
    "Antonio Ciccone"
  ],
  "motif_ids": [
    "IV-INSTRUMENT-SPEC"
  ],
  "critique_summary": "Ciccone argues that mean reversion makes rainfall growth an ambiguous measure of rainfall shocks: the original negative association with conflict is driven by high rainfall two years earlier, rather than low rainfall one year earlier. He also finds no robust rainfall–conflict relationship in updated data through 2009. Miguel and Satyanath respond that using rainfall levels as instruments preserves the negative economic growth–conflict relationship in the original sample, with an Anderson–Rubin p-value of about 0.053, and that rainfall no longer predicts economic growth after 1999. The documents leave substantive disagreement over the rainfall specification and its interpretation, while limiting what the updated reduced-form results establish about economic shocks.",
  "verdict": "disputed",
  "evidence": [
    {
      "quote": "When the question is about the effect of rainfall levels, the rainfall-level approach is\npreferable to the rainfall-growth approach.",
      "page": 2,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Table 1, columns 3 and 4 show that according to the latest data there is no sig-\nnificant link between civil conflict onset and rainfall levels or rainfall growth.",
      "page": 7,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "To check if Ciccone’s preferred functional form for rainfall makes any difference\nto our results on the impact of economic shocks, it is a simple matter of replacing\nyear-to-year changes in rainfall with rainfall levels as instrumental variables.",
      "page": 2,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "For instance, we find that the first-stage relationship\nbetween rainfall shocks and economic growth loses statistical significance in the\npost-1999 period.",
      "page": 4,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "card_id": "C:ciccone2011conflict",
  "target_paper_id": "miguel2004conflict",
  "critique_paper_id": "ciccone2011conflict",
  "reply_paper_id": "miguel2011conflict"
}
~~~

引文对应来源 PDF（与 evidence 数组顺序一致）：ciccone2011conflict, ciccone2011conflict, miguel2011conflict, miguel2011conflict

### C:foote2008crime

~~~json
{
  "critique_type": "comment",
  "venue": "Federal Reserve Bank of Boston Working Paper 05-15",
  "year": 2008,
  "authors": [
    "Christopher L. Foote",
    "Christopher F. Goetz"
  ],
  "motif_ids": [
    "ANY-DATA-ERROR",
    "DID-PT-TREND",
    "DID-INFERENCE",
    "DID-MEASUREMENT"
  ],
  "critique_summary": "Foote and Goetz identify omitted state-year fixed effects and argue that total arrests regressed on abortions per birth can produce a mechanical negative relationship; correcting the code and using arrests per capita substantially weakens evidence for a selection effect. They also find that cross-state estimates weaken under trends tied to preexisting crime levels, and that clustering by state removes the significance of the updated violent-crime estimate. Donohue and Levitt acknowledge the coding error but argue that improved abortion exposure measures addressing residence, migration, and timing restore evidence, particularly for violent crime, while acknowledging weaker property-crime results. The supplied accounts remain divided over measurement error, appropriate inference, and whether cross-state changes identify abortion’s causal effect.",
  "verdict": "disputed",
  "evidence": [
    {
      "quote": "DL’s coding error was to omit the state-year interactions (θst) from these regressions.",
      "page": 4,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "It would not regress total arrest counts on abortions divided by births.",
      "page": 5,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Accordingly, in column 5, we enter an interaction between the mean of the state’s log per capita crime rate from 1970-84 and a linear trend.",
      "page": 11,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "As we note in Section 2, the violent crime coeﬃcient is no longer signiﬁcantly diﬀerent from zero when state-clustered errors are used.",
      "page": 15,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "The shrinkage of the abortion coefficient, in this scenario, is due to attenuation bias.",
      "page": 7,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "The better abortion proxy by itself does not yield statistically significant estimates once population controls are included.",
      "page": 15,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "A more thoughtfully constructed proxy yields results that are in many cases stronger than those reported in our initial paper, even after addressing the issues raised by Foote and Goetz (2005).",
      "page": 15,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "card_id": "C:foote2008crime",
  "target_paper_id": "donohue2001crime",
  "critique_paper_id": "foote2008crime",
  "reply_paper_id": "donohue2008crime"
}
~~~

引文对应来源 PDF（与 evidence 数组顺序一致）：foote2008crime, foote2008crime, foote2008crime, foote2008crime, donohue2008crime, donohue2008crime, donohue2008crime

## Failures

本次 T04 的 3 次逻辑请求均成功，19/19 引文通过；没有未完成组。未解决的覆盖差异：Ciccone CritiqueCard 缺少预期 ANY-DYNAMICS，已保留原始模型结果和原句依据供审查。

## Deviations

按 PLAN §4.4 使用 kb/base_rates.parquet；DuckDB 中对应表名 base_rates_threat。为跨 PDF 引文和时间防泄漏新增来源 sidecar、数据库 available_year/evidence_sources 列，未改变 CritiqueCard 的规定字段。抽取响应中的来源字段与最终卡片字段分开，schemas.py 为唯一来源，JSON Schema 已重新导出。T03 报告的 usage 汇总也限定为 threats 阶段，避免后续 T04 调用被重复计入。

## Open questions

请审查 Ciccone 综合卡是否需要补入 ANY-DYNAMICS，以及当前非同期工作论文/正式回复配对的解释边界。另请审查是否提高 critique 输入上限，以纳入 AJR reply 未输入的约 3954 字符。后续评测草稿须按 T06 GATE 人工核对；本轮没有擅自把 expected_motifs 当作抽取结果。

## How to verify

~~~powershell
& '.\.venv\Scripts\python.exe' -m pytest -q
& '.\.venv\Scripts\python.exe' -m p2c critique --dry-run
& '.\.venv\Scripts\python.exe' -m p2c critique
& '.\.venv\Scripts\python.exe' -m p2c kb build
& '.\.venv\Scripts\python.exe' -m p2c kb stats
~~~

pytest：338 passed。复跑应 3 skipped、kb build 为 unchanged，usage 不增加。时间截断、唯一论文计数、空母题、small_sample 边界、来源证据映射、去重和真实 BM25 保存/加载的单测已通过。
受保护文件 SHA-256：

~~~json
{
  "docs/PLAN_v1.md": "e9f5001b843df72a3899be37ad99d43079b060ccab439ea65fae2c1524bd1ded",
  "specs/threat_taxonomy_v1.yaml": "57a7a240a5832dcd0e553f398b913d03d99795492f55e9cdde39ed624c7b9ac8",
  "specs/diagnostics_v1.yaml": "0c1d26285367defe694ccab1336c71a238484b0b8c17c8063e018124df4713fb"
}
~~~

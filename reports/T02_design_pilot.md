# T02 文本与六篇设计卡 pilot（GATE）

工作区：`.`。执行日期：2026-11-07。**pilot 完成，在 GATE 停止，等待审查与用户“继续”。**

## Done

- [x] 审查文档先单独提交：`b14d176`，`docs: taxonomy v2 layer field`。
- [x] layer 的枚举、GEN-OTHER 约束、查找、ThreatCard 一致性校验与生成 Schema 已提交：`ae2de56`，`T02-pre: taxonomy layer`；前置测试 187 项通过。详见 [T02_pre_taxonomy_layer.md](T02_pre_taxonomy_layer.md)。
- [x] 重跑 `python -m p2c ccie`，正式清单确认为 **10 行：4 method、6 applied**。保留 notes 中草稿附加字段和独立 revisited_by 列。51 个缺失 PDF 草稿条目仍未加入正式清单，清单见更新的 [T01_ccie.md](T01_ccie.md)。
- [x] PyMuPDF 对全部 10 篇生成 `data/text/<paper_id>.jsonl`，保留物理页码和完整原文；用字符区间标记参考文献，组装模型输入时剔除相应区间，保留同页正文、附录和后置表格。文本本地保存，不随 Git 分发。
- [x] 新增空页/稀疏页/图像页检测、输入字符上限警告、PDF SHA-256 和耗时记录；同一 PDF 续跑跳过，替换 PDF 时先备份旧文本再重新转换。
- [x] `evidence.py` 按空白、连字符、软连字符、引号及 Unicode 连字规范化，用对应页 ±1 页的 rapidfuzz.partial_ratio ≥90 判定；非 paper_text 不计入分母。只核验实际送入模型的非参考文献文本。
- [x] design prompt 参考 [固定版本 CCIE stage1_system.tex](https://raw.githubusercontent.com/prashgarg/CausalClaimsInEconomics/b61a86736ccf6ec58428404f44ac32882808523a/prompts/stage1_system.tex) 的详尽字段、仅提取显式内容和逐字证据原则；未复制其 DAG 抽取任务或“只读前 30 页”限制。本项目 prompt 为 [design_system.md](../prompts/design_system.md)。
- [x] `extract/design.py` 对 original/applied 提供可断点续跑的抽取，成功后逐篇保存自建卡到 `kb/cards_design_self.parquet`；共享 CLI 并发上限为 2。支持 `--limit`、`--dry-run`、可重复的 `--paper-id`。
- [x] 本次严格限于指定 6 篇 applied，DID / IV / SSIV 各 2 篇。provider 配置为 auto，6 次实际调用均为 Claude Code 2.1.209 / claude-sonnet-5，无工具调用，均首次成功。
- [x] 按规范化标题 token_set_ratio ≥92、年份差≤3 匹配 CCIE，回填 4 个 ccie_paper_id；合并函数保留自建卡、压掉相应轻量卡副本。Angrist 和 Card 未找到满足阈值的轻量卡，保留 null；未强行匹配。独立 CCIE 原始派生文件保留，后续 KB 构建可用 merge_design_cards 视图。
- [x] 6 篇完成后续跑复核：全部跳过抽取，新增 usage 事件为 0，自建 Parquet 修改时间不变。见 [T02_resume_verification.json](T02_resume_verification.json)。
- [x] 最终 pytest：**199 passed in 17.75s**。
- [x] 已处理 `reviews/T02_pre_review.md`：T02 工作先提交，随后按其指令单独提交执行层规格与文件化审查交接文档。本次按用户要求停在 T02 GATE，不启动可选的 T08；T03 还须 `reviews/T02_review.md` 存在且 status=approved。

## Stats

### 全部 10 篇 PDF

字符数包含原始空白；“去参考文献后”仍是全文量，实际模型输入另受 300000 字符限制。转换秒数来自每篇首次转换计时，续跑保留原计时。method 的设计卡未抽取。

| paper_id | role | design | PDF 页数 | 原文字符 | 去参考文献后 | 转换秒 | 参考文献涉及页 |
|---|---|---|---:|---:|---:|---:|---|
| goodmanbacon2021timing | method | DID | 48 | 134451 | 122298 | 2.209 | 46,47,48 |
| roth2023trending | method | DID | 27 | 161128 | 144262 | 3.211 | 25,26,27 |
| andrews2019weakiv | method | IV | 29 | 109634 | 99266 | 2.999 | 26,27,28,29 |
| borusyak2025ssguide | method | SSIV | 25 | 105233 | 97332 | 1.668 | 24,25 |
| stevenson2006divorce | applied | DID | 34 | 94082 | 90293 | 4.992 | 22,23 |
| gentzkow2011newspapers | applied | DID | 39 | 158160 | 145659 | 2.710 | 36,37,38,39 |
| angrist1991qob | applied | IV | 37 | 94296 | 90277 | 2.705 | 36,37 |
| dobbie2018bail | applied | IV | 56 | 316475 | 309265 | 4.951 | 29,30,31 |
| autor2013china | applied | SSIV | 48 | 217189 | 202053 | 5.103 | 46,47,48 |
| card2001immigrant | applied | SSIV | 49 | 125203 | 109829 | 3.169 | 42,43,44,45,46,47,48,49 |

完整转换审计：[T02_text_audit.json](T02_text_audit.json)。当前 10 份文件均无空文本页、疑似扫描页或未识别参考文献的警告。

### 六篇设计卡的实际耗时与证据

设计总耗时包含输入准备、CLI 调用、证据核验和 CCIE 匹配；CLI 秒数包含模型服务等待。PDF 转换时间见上表。并发任务的每篇时间不能直接相加当作整批墙钟时间。

| paper_id | design | 卡片年份 | 模型输入字符 | CLI 秒 | 设计总秒 | 证据通过/总数 | ccie_paper_id |
|---|---|---:|---:|---:|---:|---:|---|
| angrist1991qob | IV | 1991 | 90277 | 81.354 | 81.502 | 6/6 | null |
| autor2013china | SSIV | 2013 | 202053 | 83.805 | 84.306 | 8/9 | w18054 |
| card2001immigrant | SSIV | 2001 | 109829 | 40.526 | 40.830 | 8/9 | null |
| dobbie2018bail | IV | 2016 | 300000 | 78.450 | 79.057 | 10/10 | w22511 |
| gentzkow2011newspapers | DID | 2011 | 145659 | 145.592 | 146.061 | 8/9 | w15544 |
| stevenson2006divorce | DID | 2003 | 90293 | 74.771 | 75.202 | 8/8 | w10175 |

总体证据 **48/51 = 94.12%**，达到 PLAN 的总体 ≥90% 目标。Gentzkow、Autor、Card 各 8/9=88.89%，逐篇低于 90%；这三个失败样例在下文完整列出，未删除或改写以提高通过率。通过只表示规定的文本匹配检查通过，不等于整张卡每个解释都已被人工确认。

首次抽取的两批墙钟时间合计 **307.778 秒（5.13 分钟）**：前 5 篇并发批次 231.845 秒，换好 PDF 后 Stevenson 单篇批次 75.933 秒。不包括开发、测试或等待人工替换 PDF 的时间。6 篇设计总耗时相加为 506.958 秒，均值 84.49 秒/篇；该累计值包含并行重叠。最终 6 篇续跑复核仅 0.76 秒，未请求模型。

### 订阅调用用量与全量耗时估计

共 6 次真实 CLI 生成请求，均 attempt=1 成功；续跑未增加请求。各 token 类别为 CLI 进程报告的累计值：

| 类别 | 本次合计 |
|---|---:|
| input_tokens | 23 |
| output_tokens | 47906 |
| cache_read_input_tokens | 367785 |
| cache_creation_input_tokens | 294565 |

在 Claude 本次字段口径下，uncached input、cache creation 和 cache read 分别记录，合计输入处理量为 662373 tokens；不把 input_tokens=23 误当作全部论文输入。原始六次用量事件见 [T02_llm_usage.json](T02_llm_usage.json)。

CLI 订阅没有本项目可读取的可靠剩余额度或“token→订阅扣额”换算。本次无 API 后端调用、无 429、无重试；不虚构美元费用或可完成多少篇的订阅保证。若运行中额度耗尽，实际日历耗时还要加上等待额度恢复的时间 W，当前不能由这 6 篇估出 W。

当前 10 篇 PDF 和 6 篇设计卡已完成，当前正式清单无待抽取的 applied/original。按 PLAN 的扩充情景估计：全语料约 130 份 PDF；其中 S3 的 DID/IV/SSIV=40/25/15，加现有 8 组 S2 的原文 DID/IV=3/5，T02 共约 **88 张设计卡（43/30/15）**。

| 设计 | pilot 平均设计秒/篇 | 全量目标篇数 |
|---|---:|---:|
| DID | 110.63 | 43 |
| IV | 80.28 | 30 |
| SSIV | 62.57 | 15 |

按设计分层加权，88 篇累计设计时间约 135.1 分钟；并发 2 的理想下界约 67.5 分钟。前 5 篇批次实测有效并行度为 1.86（累计单篇时间/批次墙钟），以此推算约 **72.5 分钟**；剩余 82 篇设计约 68.0 分钟。

PDF 转换按本批平均 3.37 秒/篇，130 份约 7.3 分钟。因此，**订阅额度持续可用时，T02 全量点估计约 79.8 分钟；扣除已完成的 10 份文本与 6 张卡，剩余约 74.7 分钟**。这是未执行全量的测算，额外预留 25% 波动缓冲的排期值约 100 分钟；额度恢复等待 W 另加，不能承诺单个订阅窗口一定容纳全量。

若仅按每篇观测用量的均值外推，88 篇约需 9,714,804 输入处理 tokens 和 702,621 输出 tokens，属于模型工作量指标，不能直接换算为订阅剩余额度。分层时间/用量计算与输入数据汇总见 [T02_summary.json](T02_summary.json)。

以上仅按 T02 design 阶段估计，文本长度、输出长度及服务速度接近本批样本；T03 的三次 threats 调用与后续 critique 尚未试跑，不从设计卡时间推断其耗时。

## Samples

本次 6 篇是用户明确指定的全部 pilot，不做随机抽样。下方附 **6 张卡全文**；已校验的结构化产物为 [cards_design_self.parquet](../kb/cards_design_self.parquet)，逐条分数和输入覆盖范围见 [T02_design_audit.json](T02_design_audit.json)。CLI 原始成功输出位于被 Git 忽略的 `cache/llm/<request_hash>.json`；request_hash 在审计里，本文不发布任何 CCIE 全文或轻量卡。

## Failures

### 三条未通过引文

下列 quote 保持模型原样，卡片中 verified=false；未进行偷偷替换或删除。另有页码偏差在 ±1 页窗口通过的引文，真实匹配页和分数均保留在审计中。

```json
[
  {
    "paper_id": "autor2013china",
    "included": true,
    "quote": "The change in import exposure is instrumented by the variable          as described above.",
    "cited_page": 14,
    "matched_page": 14,
    "score": 72.84,
    "verified": false
  },
  {
    "paper_id": "card2001immigrant",
    "included": true,
    "quote": "Rows D-F of table 6 present IV estimates that use the supply-push component of recent immigrant inflows as an instrument for the population shares. ... The IV estimates are uniformly more negative than the corresponding OLS estimates (compare rows D and E to rows A and C, respectively), which suggests the presence of skill-group-specific local demand shocks that are correlated with local population shares.",
    "cited_page": 31,
    "matched_page": 31,
    "score": 83.704,
    "verified": false
  },
  {
    "paper_id": "gentzkow2011newspapers",
    "included": true,
    "quote": "Our estimating equation is, then, (2) Delta yct = beta Delta nct + Delta gamma st + delta Delta xct + lambda Delta zct + Delta epsilon ct, where county fixed effects drop out due to the differencing.",
    "cited_page": 11,
    "matched_page": 11,
    "score": 67.337,
    "verified": false
  }
]
```

### PDF 版本与输入覆盖

1. 初始 stevenson2006divorce.pdf 实际是另一篇《The Impact of Divorce Laws on Marriage-Specific Capital》。发现后没有对错误文件调用 LLM；用户确认已替换。重新核对后的文件是 Stevenson/Wolfers 的目标论文，34 页、NBER WP 10175、December 2003。旧文本仅备份在 cache/text_backups，设计卡基于替换后的 SHA-256 `41b957b6e5e6af782eadfa2f50aff123595a15e4c9c772b7c815f22048643b20`。
2. manifest 仍按人类提供的发表年份保留 Stevenson=2006、Dobbie=2018；PDF 和自建卡分别为 2003 工作论文、2016 工作论文。paper_id 保持既有 slug，不改写发表版清单元数据，不把两个版本的结果数值混用。
3. Dobbie 去除参考文献后 309265 字符，按配置只送前 300000 字符；覆盖到物理第 55 页的一部分，第 56 页未进入模型。完整 56 页均保留在本地 JSONL；这一截断限制已传给模型且记入审计。
4. 参考文献识别采用明确标题和附录/表图标题的启发式，本批均检测到参考文献，但不把这等同于对所有版式都准确；后续新 PDF 如出现异常会在报告报警。

## Deviations

- 用户本次明确把 pilot 定为 6 篇 applied，替代 CODEX_PROMPTS 中“10 篇 pilot”；4 篇 method 只转文本。未扩大到其他文档，也未进入 T03。
- CLI 的 temperature 和 max_tokens 仍按 T01b 的已审查约束处理：忽略不支持的采样参数，真实输出用量如实记录，不声称 8192 是 CLI 强制上限。
- PDF 文本产物加入 .gitignore；自建卡、清单、审计和报告可提交，CCIE 数据仍只留本地。
- 执行期间审查方另行更新 PLAN 的 §8.5/T08/T09 执行层、CODEX_PROMPTS 的 T08/T09 指令，并新增 specs/diagnostics_v1.yaml。这些属于人类并行改动，本次没有改写、实现或纳入 T02 commit；初始与当前 PLAN 指纹分开记录，不能声称整份 PLAN 未变。

## Open questions

**GATE 待审查**：核对六张完整卡、三条未核验引文，以及工作论文/发表版年份和数值口径。达到总体证据阈值不替代逐卡审查。用户回复“继续”之前不扩大语料；T03 另外要求 `reviews/T02_review.md` 的 status=approved。

## How to verify

```powershell
Set-Location -LiteralPath '.'
$env:PYTHONIOENCODING='utf-8'
& '.\.venv\Scripts\python.exe' -m pytest -q
& '.\.venv\Scripts\python.exe' -m p2c text --limit 10 --dry-run
& '.\.venv\Scripts\python.exe' -m p2c text --limit 10
& '.\.venv\Scripts\python.exe' -m p2c extract --limit 6 --dry-run
# 以下只会复核本次 6 篇的已完成产物，不扩大语料。
& '.\.venv\Scripts\python.exe' -m p2c extract --limit 6 --paper-id stevenson2006divorce --paper-id gentzkow2011newspapers --paper-id angrist1991qob --paper-id dobbie2018bail --paper-id autor2013china --paper-id card2001immigrant
```

本次恢复运行已经验证无新增模型请求。新增测试覆盖页码和引用区间、附录保留、空页/扫描件提示、替换 PDF 后失效处理、字符上限、引文规范化与 ±1 页窗口、缺失页拒绝、角色筛选、CCIE 去重、CLI 参数转发以及续跑不重写卡片。

### 规格指纹

Initial working-tree SHA-256 before docs commit:

```text
docs/PLAN_v1.md ace45630a3434d4a103b0ec016c35b81f1edea341607df2c26a35f0971d81cc1
specs/threat_taxonomy_v1.yaml 59da51275873fa253a6e055803ccfc3192ebe14b0fd333d7e7fd8e834e407c61
```

Current working-tree SHA-256 (includes concurrent human PLAN changes):

```text
docs/PLAN_v1.md f09450d539a006310692b8ab4fe4dd8c20a52792b2151a65b3bd2f039c600c7d
specs/threat_taxonomy_v1.yaml 59da51275873fa253a6e055803ccfc3192ebe14b0fd333d7e7fd8e834e407c61
```

## 六张 DesignCard 全文

### stevenson2006divorce

```json
{
  "title": "Bargaining in the Shadow of the Law: Divorce Laws and Family Distress",
  "authors": [
    "Betsey Stevenson",
    "Justin Wolfers"
  ],
  "year": 2003,
  "venue": "NBER Working Paper",
  "doi": null,
  "research_question": "Does the shift from consent-based to unilateral divorce regimes across U.S. states causally affect indicators of family distress—specifically suicide, domestic violence, and spousal/intimate homicide—operating through changes in intra-marital bargaining power as well as through changes in the divorce rate?",
  "x_concept": "Legal reform granting unilateral (no-fault) access to divorce, which shifts the external threat point and bargaining power within marriage",
  "y_concept": "Family distress / adult wellbeing within marriage, proxied by extreme and intermediate outcomes of marital conflict",
  "x_variable": "State-level indicator(s) for whether unilateral divorce is currently in effect, and a series of dummy variables for the number of years since (or until) a state adopted unilateral divorce",
  "y_variable": "Annual state suicide rate per million population by sex (NCHS death certificates); household-level dummy for occurrence of spousal violence (Straus-Gelles Family Violence Surveys, 1976 and 1985); annual state intimate/spousal homicide rate per million population by sex (FBI Supplementary Homicide Reports)",
  "x_jel": [],
  "y_jel": [],
  "unit_of_analysis": "State-year panel (suicide and homicide analyses); household (domestic violence survey analysis)",
  "sample_scope": "All 50 U.S. states (plus DC for homicide); suicide data 1964-1996 (n=1683 state-years); homicide data 1968-1994 excluding Illinois (missing data) and DC (outlier), n=1323 state-years; domestic violence data from the 1976 and 1985 Family Violence Surveys, excluding states missing from the 1976 wave. 37 states changed divorce regime (treatment group) between 1969 and 1985; 14 states (5 never-adopters plus 9 pre-existing unilateral-divorce states) serve as controls.",
  "design": "DID",
  "design_subtype": "staggered",
  "variation_source": "Staggered timing of state adoption of unilateral divorce laws across the U.S. during the 1969-1985 \"no-fault revolution,\" with five states never adopting and nine states having pre-existing unilateral divorce regimes serving as controls",
  "main_spec": "OLS (and WLS/probit robustness) state panel regressions of the outcome rate on a full set of dummy variables for years since/until a state adopted unilateral divorce (Unilateral_k), with state and year fixed effects in all specifications; some specifications add economic, demographic, welfare, and criminal-justice controls or state-specific time trends. For domestic violence, a household-level difference-in-differences specification interacts a state Treatment dummy with a Year1985 dummy, with year and state fixed effects and individual-level controls.",
  "key_result": "Unilateral divorce is associated with a large, statistically significant decline in female suicide that grows over time, averaging an 8-10% decline over the 20 years following reform and reaching roughly an 18-20% decline in the long run (19+ years); no discernible effect is found for male suicide. Household survey data show husband-to-wife domestic violence declining by 4.3 percentage points (about one-third) more in reform states than control states between 1976 and 1985, with similarly large declines (roughly a quarter to a half) across violence measures in the micro-data DID specifications. Women murdered by intimates (spouse, family, or known-person definitions) declined by roughly 9-13% following unilateral divorce adoption, while estimates for men murdered are imprecise and sensitive to specification, admitting large effects in either direction.",
  "evidence": [
    {
      "quote": "We use the natural variation resulting from the different timing of the adoption of unilateral divorce laws across states to estimate the effects of these laws on murder, suicide, and domestic violence rates for men and women independently. Consequently, we use state-based panel estimation, including both state and time fixed effects in all regressions.",
      "page": 9,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "where Unilateralk refers to a series of dummy variables set equal to one if a state had adopted unilateral divorce k years ago. Thus the results, shown in Table 2, map out the full dynamic response of the suicide rate to the law change.",
      "page": 10,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Total female suicide declined by around 20% in states that adopted unilateral divorce. There is no discernable effect on male suicide.",
      "page": 5,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Averaging the effects over the twenty years following reform suggests an aggregate decline of 5-10%. For male suicides, these estimates indicate no discernible effect.",
      "page": 10,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Thus, the difference-in-difference estimate suggests that the treatment—adoption of unilateral divorce—led domestic violence rates to decline by 4.3 percentage points, or by around one-third, over the 1976-85 period.",
      "page": 16,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Domestic Violencei,s,t = β( Treatment s × Yeart1985 ) + δTreatment s + year effects t ( + state effects s + controls i ) + εt,s,i",
      "page": 16,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "For women murdered, Table 5 suggests a large and significant decline following the adoption of unilateral divorce for all three definitions of intimate homicide, with column 1 suggesting declines on the order of around 10 percent.",
      "page": 19,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "The results for males murdered are imprecisely estimated and would admit large effects in either direction.",
      "page": 19,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "card_id": "D:stevenson2006divorce",
  "paper_id": "stevenson2006divorce",
  "source": "self",
  "ccie_paper_id": "w10175",
  "extraction_meta": {
    "model": "claude-sonnet-5",
    "run_id": "T02_design_v1",
    "created_at": "2026-11-07T14:12:29.142688Z"
  }
}
```

### gentzkow2011newspapers

```json
{
  "title": "The Effect of Newspaper Entry and Exit on Electoral Politics",
  "authors": [
    "Matthew Gentzkow",
    "Jesse M. Shapiro",
    "Michael Sinkinson"
  ],
  "year": 2011,
  "venue": "American Economic Review",
  "doi": "10.1257/aer.101.7.2980",
  "research_question": "Using a new panel of US daily newspapers from 1869 to 2004, the authors ask how the entry and exit of newspapers in a county affects political participation (voter turnout), party vote shares, and incumbency advantage, and how these effects vary with the degree of newspaper competition, ideological diversity, and the subsequent introduction of radio and television.",
  "x_concept": "Local newspaper market structure: presence, number, and partisan composition of daily newspapers available in a county",
  "y_concept": "Electoral politics outcomes: voter turnout, partisan vote shares, and incumbency advantage",
  "x_variable": "Number of English-language daily newspapers in county c at time t; also the difference between the number of Republican and Democratic newspapers, and indicators for having at least 1, 2, or 3 newspapers",
  "y_variable": "Presidential and congressional turnout (votes cast divided by eligible voters); Republican share of the two-party presidential/congressional vote; congressional incumbent's two-party vote share and an indicator for the incumbent running unopposed",
  "x_jel": [],
  "y_jel": [],
  "unit_of_analysis": "County-year (congressional-district-year for the incumbency analysis); newspaper-year for the content analysis",
  "sample_scope": "Every general-circulation English-language daily newspaper in the United States, matched to counties, for 1869 and every presidential election year 1872-2004; main analysis restricted to the newspaper period 1868-1928, with separate estimates for the 1932-1952 radio period and 1956-2004 television period; sample restricted to counties with at least one four-year period of newspaper entry or exit",
  "design": "DID",
  "design_subtype": "event_study",
  "variation_source": "Precise timing of discrete, idiosyncratic newspaper entry and exit events across counties within the same state and year, which the authors argue create large discrete readership changes that are small relative to surrounding population- and income-driven trends in newspaper profitability",
  "main_spec": "First-differenced panel regression of the form Delta y_ct = beta Delta n_ct + Delta gamma_st + delta Delta x_ct + lambda Delta z_ct + Delta epsilon_ct, where y_ct is turnout, Republican vote share, or incumbent vote share, n_ct is the number of newspapers (or competition/affiliation measures), gamma_st is a state-year fixed effect, x_ct is a vector of county demographic controls (shares white, foreign-born white, males 21+, population in cities 25,000+ and towns 2,500+, manufacturing employment share, log manufacturing output per capita), and z_ct is unobserved newspaper profitability; event-study versions add ten leads and ten lags of Delta n_c(t-k); standard errors are clustered by county (by district for incumbency, by newspaper for content regressions).",
  "key_result": "One additional newspaper increases presidential turnout by about 0.3 percentage points (point estimate rising from 0.26 to 0.34 percentage points when demographic controls are added), with similar effects on congressional turnout; the effect is driven mainly by the first newspaper in a market (1.0 percentage point) while second and third entrants have significantly smaller marginal effects; the presidential-turnout effect shrinks after radio/television while the congressional-turnout effect persists; partisan newspaper entry/exit has an essentially zero effect on Republican presidential vote share, with confidence intervals ruling out effects larger than about 0.5 percentage points, and no significant effect on congressional vote share; point estimates suggest additional newspapers reduce incumbents' vote share and likelihood of running unopposed by about 1.7 percentage points at the point estimate, but these incumbency effects are statistically insignificant.",
  "evidence": [
    {
      "quote": "Our identification strategy exploits the fact that exits and entries cause large, discrete changes in newspaper readership. Trends in readership before or after such an event are small relative to the effect of the event itself. Our basic strategy is to look at changes in political outcomes in counties that experience an entry or exit relative to other counties in the same state and year that do not.",
      "page": 2,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "We conclude that newspapers have a robust positive effect on political participation. In the years 1869-1928, one additional newspaper increases presidential turnout by 0.3 percentage points.",
      "page": 2,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "We find that partisan newspapers do not have large effects on party vote shares. Our point estimate on the effect of a Republican newspaper's entry or exit on the Republican presidential vote share is very close to zero, with a confidence interval that rules out effects greater than 0.5 percentage points.",
      "page": 3,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Our estimating equation is, then, (2) Delta yct = beta Delta nct + Delta gamma st + delta Delta xct + lambda Delta zct + Delta epsilon ct, where county fixed effects drop out due to the differencing.",
      "page": 11,
      "verified": false,
      "origin": "paper_text"
    },
    {
      "quote": "We cluster our standard errors at the county level to allow for correlation over time within a county.",
      "page": 12,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "With no controls, we estimate that the average event increases turnout by 0.26 percentage points. As we would expect based on Figure 2, including controls increases the coefficient to 0.34 percentage points.",
      "page": 18,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Column 2 shows the effect on turnout. The entry or exit of the first paper has a significant positive effect of 1.0 percentage point. Subsequent entries have smaller marginal effects that are not consistently significantly different from zero.",
      "page": 22,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Our point estimates generally indicate that additional newspapers reduce the incumbent's vote share and the likelihood that the incumbent runs unopposed. The estimates are statistically insignificant.",
      "page": 32,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "We focus our analysis on the years 1869-1928, when newspapers were a uniquely important source of political information. We use the remaining years of the data to study how the effect of newspapers changes after the introduction of radio and television.",
      "page": 2,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "card_id": "D:gentzkow2011newspapers",
  "paper_id": "gentzkow2011newspapers",
  "source": "self",
  "ccie_paper_id": "w15544",
  "extraction_meta": {
    "model": "claude-sonnet-5",
    "run_id": "T02_design_v1",
    "created_at": "2026-11-07T14:09:18.126906Z"
  }
}
```

### angrist1991qob

```json
{
  "title": "Does Compulsory School Attendance Affect Schooling and Earnings?",
  "authors": [
    "Joshua D. Angrist",
    "Alan B. Krueger"
  ],
  "year": 1991,
  "venue": "The Quarterly Journal of Economics",
  "doi": null,
  "research_question": "Whether compulsory school attendance laws, interacting with school-entry age policies that vary by season of birth, increase educational attainment, and whether the resulting extra schooling raises earnings, i.e., what is the causal return to education when education is instrumented by quarter of birth.",
  "x_concept": "Years of completed schooling induced by compulsory attendance laws (via season-of-birth-driven variation in school starting age)",
  "y_concept": "Labor market earnings (and, as an intermediate outcome, educational attainment)",
  "x_variable": "Years of completed education (highest grade completed), instrumented by quarter-of-birth dummies interacted with year-of-birth dummies (and, in extended specifications, with state-of-birth dummies)",
  "y_variable": "Log weekly wage (also examined: log annual salary and log weeks worked); first-stage outcome is years of education and high-school/post-secondary completion measures",
  "x_jel": [],
  "y_jel": [],
  "unit_of_analysis": "Individual men (Census respondents)",
  "sample_scope": "White and black men born in the United States, primarily cohorts born 1920-1959, drawn from the 1960, 1970, and 1980 decennial Census Public Use Samples; main earnings regressions focus on men aged 40-49 (and separately 30-39) with positive wage and salary earnings and positive weeks worked.",
  "design": "IV",
  "design_subtype": "other",
  "variation_source": "Quarter of birth, which combined with school-entry age rules (age-six-by-January-1 admission cutoffs) and state compulsory-schooling minimum dropout ages, generates variation in years of schooling that is argued to be uncorrelated with other determinants of earnings; instruments are quarter-of-birth dummies interacted with year-of-birth dummies, and in an extended specification also interacted with state-of-birth dummies.",
  "main_spec": "Two-stage least squares: first stage regresses years of education (and, for the DID evidence, high-school completion/enrollment) on three quarter-of-birth dummies interacted with nine year-of-birth dummies (and, in the extended model, also interacted with fifty state-of-birth dummies), plus year-of-birth (and state-of-birth) dummies and covariates such as age/age-squared, race, SMSA residence, marital status, and region dummies; second stage regresses log weekly wage on years of education (instrumented) plus the same year-of-birth/state-of-birth dummies and covariates.",
  "key_result": "TSLS estimates of the return to education are close to OLS estimates and not statistically significantly different: for 40-49 year-old men in the 1970 Census the TSLS return is about 7.5-7.7 percent versus an OLS return of about 8.0 percent; for the 1980 Census sample with instruments also interacted with state-of-birth dummies, the TSLS estimate reaches 0.083 versus an OLS estimate of 0.063, with compulsory schooling estimated to keep roughly one-third of potential dropouts in school in 1960 and about 10 percent by 1980.",
  "evidence": [
    {
      "quote": "We estimate the impact of compulsory schooling on earnings by using quarter of birth as an instrument for education.",
      "page": 2,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Because one's birthday is unlikely to be correlated with personal attributes other than age at school entry, season of birth generates exogenous variation in education that can be used to estimate the impact of compulsory schooling on education and earnings.",
      "page": 3,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "The estimated monetary return to an additional year of schooling for those who are compelled to attend school by compulsory schooling laws is about 7.5 percent, which is hardly different from the ordinary-least-squares (OLS) estimate of the return to education for all male workers.",
      "page": 4,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "The excluded instruments from the wage equation in the TSLS estimates are three quarter-of-birth dummies interacted with nine year-of-birth dummies. Because year-of-birth dummies are also included in the wage equations, the effect of education is identified by variation in education across quarters of birth within",
      "page": 20,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "For example, the TSLS estimate in column (6) of Table VII is 0.083 with a standard error of 0.010, and the OLS estimate is 0.063 with a standard error of 0.0003: the TSLS estimate is nearly 30 percent greater than the OLS estimate.",
      "page": 27,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "The sample used in Table I to compute quarter-of-birth main effects on educational outcomes consists of all men born 1930-1949 in the 1980 Census 5 percent sample.",
      "page": 33,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "card_id": "D:angrist1991qob",
  "paper_id": "angrist1991qob",
  "source": "self",
  "ccie_paper_id": null,
  "extraction_meta": {
    "model": "claude-sonnet-5",
    "run_id": "T02_design_v1",
    "created_at": "2026-11-07T14:08:13.878318Z"
  }
}
```

### dobbie2018bail

```json
{
  "title": "The Effects of Pre-Trial Detention on Conviction, Future Crime, and Employment: Evidence from Randomly Assigned Judges",
  "authors": [
    "Will Dobbie",
    "Jacob Goldin",
    "Crystal Yang"
  ],
  "year": 2016,
  "venue": "",
  "doi": null,
  "research_question": "What is the causal effect of pre-trial detention on criminal case outcomes (conviction, incarceration), future crime and bail jumping, and formal-sector labor market and tax/benefit outcomes, using quasi-random assignment of defendants to bail judges who vary in their leniency toward pre-trial release?",
  "x_concept": "Pre-trial detention/release status of a criminal defendant",
  "y_concept": "Case outcomes (conviction, guilty plea, incarceration), pre-trial misconduct (failure to appear, bail jumping), future criminal recidivism, and formal-sector labor market/tax outcomes (employment, earnings, tax filing, UI and EITC receipt)",
  "x_variable": "Indicator for whether the defendant was released from jail within three days of the bail hearing (Released_ict), instrumented by a leave-out, residualized measure of the assigned bail judge's tendency to release defendants pre-trial",
  "y_variable": "Indicators/continuous measures: any guilty offense, guilty plea, any incarceration, failure to appear in court, absconded, days to case decision, rearrest prior to disposition, rearrest in 0-2 years, rearrest in 3-4 years, employed in 1-2/3-4 years, any income in 1-2/3-4 years, earnings (thousands), household income, tax return filed, UI benefits received, EITC benefits received",
  "x_jel": [],
  "y_jel": [],
  "unit_of_analysis": "Defendant-case (individual i in court c at time t)",
  "sample_scope": "328,492 cases from 172,407 unique defendants in Philadelphia (2007-2014) and 97,538 cases from 66,067 unique defendants in Miami-Dade (2006-2014); court records matched to IRS tax/W-2/UI/EITC administrative data (77 percent match rate)",
  "design": "IV",
  "design_subtype": "judge_iv",
  "variation_source": "Quasi-random rotation-based assignment of criminal defendants to bail judges in Philadelphia and Miami-Dade who differ systematically in their leniency (tendency to release defendants pre-trial), with judge leniency measured as a leave-out, residualized mean release rate net of court-by-time fixed effects",
  "main_spec": "Two-stage least squares: first stage Released_ict = alpha1*Z_ctj + alpha2*X_ict + epsilon_ict, where Z_ctj is the leave-out (jackknife) judge leniency measure computed using residualized release decisions net of court-by-bail-year-by-bail-day-of-week and court-by-bail-month-by-bail-day-of-week fixed effects (plus bail-day-of-week-by-bail-shift fixed effects in Philadelphia); second stage regresses outcome Y_ict on instrumented Released_ict, with controls added across specifications (baseline crime/defendant controls: race, gender, age, prior offense, number of offenses, crime type and severity indicators; baseline IRS controls: prior-year tax filing, W-2 earnings, household income, UI, EITC, and missing-data indicators); robust standard errors clustered at the individual level",
  "key_result": "Pre-trial release decreases the probability of being found guilty by 15.6 percentage points (27.3 percent of the detained mean) and decreases guilty pleas by 12.0 percentage points (27.5 percent); it increases failure to appear in court by 15.0 percentage points (124.0 percent increase) and rearrest prior to disposition by 7.6 percentage points (37.6 percent), but has no statistically detectable effect on future crime up to four years later; pre-trial release increases the probability of filing a tax return 3-4 years later by 4.3 percentage points (14.0 percent), increases UI benefits received by $323 (131.8 percent) and EITC benefits by $239 (66.4 percent), and (less precisely) increases formal employment by 10.2 percentage points (26.9 percent) three to four years after the bail hearing.",
  "evidence": [
    {
      "quote": "Our empirical strategy exploits plausibly exogenous variation in pre-trial release from the quasi-random assignment of cases to bail judges who vary in the leniency of their bail decisions.",
      "page": 3,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "We measure bail judge leniency using a leave-out, residualized measure based on all other cases that a bail judge has handled during the year.",
      "page": 3,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Pre-trial release decreases the probability of being found guilty by 15.6 percentage points, a 27.3 percent change from the mean for detained defendants.",
      "page": 4,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "We find that pre-trial release increases the probability of failing to appear in court by 15.0 percentage points, a 124.0 percent increase from the detained defendant mean.",
      "page": 4,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Pre-trial release increases the probability of filing a tax return three to four years after the bail hearing by 4.3 percentage points, a 14.0 percent increase from the detained defendant mean.",
      "page": 5,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Given the rotation systems in both counties, we account for court-by-bail year-by-bail day of week fixed effects and court-by-bail month-by-bail day of week fixed effects.",
      "page": 15,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "In our two-stage least-squares results, we use our predicted judge leniency measure, Zctj, as an instrumental variable for whether the defendant is released pre-trial.",
      "page": 15,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Robust standard errors are clustered at the individual level.",
      "page": 17,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "With the full set of controls (column 7), we find that the marginal released defendant is 15.6 percentage points less likely to be found guilty, a 27.3 percent decrease from the mean, and 12.0 percentage points less likely to plead guilty, a 27.5 percent decrease from the mean.",
      "page": 19,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Three to four years post-bail, released defendants are 4.3 percentage points more likely to file a tax return, a 14.0 percent increase from the mean, and receive an additional $323 in UI benefits and $239 in EITC benefits, 131.8 and 66.4 percent increases from the mean, respectively.",
      "page": 23,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "card_id": "D:dobbie2018bail",
  "paper_id": "dobbie2018bail",
  "source": "self",
  "ccie_paper_id": "w22511",
  "extraction_meta": {
    "model": "claude-sonnet-5",
    "run_id": "T02_design_v1",
    "created_at": "2026-11-07T14:09:32.409938Z"
  }
}
```

### autor2013china

```json
{
  "title": "The China Syndrome: Local Labor Market Effects of Import Competition in the United States",
  "authors": [
    "David H. Autor",
    "David Dorn",
    "Gordon H. Hanson"
  ],
  "year": 2013,
  "venue": "American Economic Review",
  "doi": "10.1257/aer.103.6.2121",
  "research_question": "How did rising Chinese import competition between 1990 and 2007 affect US local labor markets, including manufacturing employment, unemployment, labor force participation, wages, and take-up of government transfer benefits?",
  "x_concept": "Exposure of a local labor market to rising import competition from China, driven by China's internal productivity growth and trade-cost reductions",
  "y_concept": "Local labor market outcomes: manufacturing employment share, nonmanufacturing employment, unemployment, labor-force nonparticipation, wages/earnings, household income, and public transfer payments",
  "x_variable": "Change in Chinese import exposure per worker in a commuting zone (ΔIPW), constructed by apportioning realized US imports from China by industry to CZs according to each CZ's share of national industry employment (equation 3), instrumented by an analogous measure using contemporaneous Chinese import growth to eight other high-income countries apportioned using lagged CZ industry employment shares (equation 4)",
  "y_variable": "Decadal change in manufacturing employment as a share of working-age population (main outcome in Tables 2-3); also changes in log population/employment counts and shares by employment status, average log weekly wages, household income, and per-capita transfer payments (Tables 4-9)",
  "x_jel": [
    "F14",
    "F16"
  ],
  "y_jel": [
    "E24",
    "J23",
    "J31"
  ],
  "unit_of_analysis": "US Commuting Zone (CZ) - CZ-decade observation (CZ x time period)",
  "sample_scope": "722 Commuting Zones covering the entire mainland United States, decadal changes for 1990-2000 and 2000-2007 (stacked as 1,444 CZ-period observations); falsification exercises also use 1970-1980 and 1980-1990 periods",
  "design": "SSIV",
  "design_subtype": "bartik",
  "variation_source": "Cross-CZ variation in exposure to Chinese import growth stemming from initial (start-of-period) differences in industry specialization within local manufacturing sectors, interacted with industry-level Chinese import growth; the endogenous US industry import growth is instrumented using the contemporaneous composition and growth of Chinese imports to eight other high-income countries (Australia, Denmark, Finland, Germany, Japan, New Zealand, Spain, Switzerland), apportioned to CZs using ten-year-lagged industry employment shares to avoid simultaneity bias",
  "main_spec": "2SLS regression of equation (5): ΔL^m_it = γ_t + β1·ΔIPW^u_it + X'_it·β2 + e_it, where ΔL^m_it is the decadal change in manufacturing employment share of working-age population in CZ i, γ_t are decade dummies, and ΔIPW^u_it (change in Chinese import exposure per worker) is instrumented by ΔIPW^o_it (non-US exposure built from imports to eight other high-income countries). The preferred specification (Table 3, column 6) stacks first differences for 1990-2000 and 2000-2007, controls for start-of-period manufacturing employment share, Census division dummies, start-of-period shares of college-educated, foreign-born, and female employment, routine-occupation employment share, and an offshorability index; models are weighted by start-of-period CZ share of national population and standard errors are clustered on state.",
  "key_result": "A $1,000 per-worker exogenous decadal increase in Chinese import exposure reduces a CZ's manufacturing employment share of the working-age population by about 0.6 to 0.75 percentage points (-0.746 to -0.596 across specifications in Tables 2-3). Comparing a CZ at the 75th percentile versus the 25th percentile of import exposure growth from 2000-2007, the more exposed CZ experiences a differential 4.5 percent fall in manufacturing employment, a 0.8 percentage point larger decline in employment-to-population, a 0.8 percent larger fall in mean log weekly wages, and 2-3.5 percent larger increases in per-capita unemployment, disability, and income-assistance transfer payments. Rising Chinese import exposure is estimated to explain roughly 44 percent (21 percent after attributing only the supply-driven share of import variation) of the aggregate US manufacturing employment decline from 1990-2007; no significant effect on CZ population (migration) is detected once full controls are included.",
  "evidence": [
    {
      "quote": "In this paper, we relate changes in labor-market outcomes from 1990 to 2007 across US local labor markets to changes in exposure to Chinese import competition. We treat local labor markets as subeconomies subject to differential trade shocks according to initial patterns of industry specialization.",
      "page": 2,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "To identify the supply-driven component of Chinese imports, we instrument for growth in Chinese imports to the United States using the contemporaneous composition and growth of Chinese imports in eight other developed countries.",
      "page": 9,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Specifically, we instrument the measured import exposure variable ΔIP​W​ uit​ with a non-US exposure variable ΔIP​W​ oit​ that is constructed using data on contemporane- ous industry-level growth of Chinese exports to other high-income markets:",
      "page": 9,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "where     m​ is the decadal change in the manufacturing employment share of the            Δ​L​ it​ working-age population in commuting zone  i. When estimating this model for the long interval between 1990 and 2007, we stack the ten-year equivalent first",
      "page": 13,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "The change in import exposure is instrumented by the variable          as described above.",
      "page": 14,
      "verified": false,
      "origin": "paper_text"
    },
    {
      "quote": "Robust standard errors in parentheses are clustered on state. Models are weighted by start of period CZ share of national population.",
      "page": 15,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "The coefficient of        in column 3 indicates that a $1,000 exogenous decadal rise in a CZ’s import exposure per worker is predicted to reduce its manufacturing employment per working-age population by three-quarters of a percentage point.",
      "page": 15,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Comparing two CZs over the period of 2000 through 2007, one at the 25th percentile and the other at the 75th percentile of exposure to Chinese import growth, the more exposed CZ would be expected to experience a differential 4.5 percent fall in the number of manufacturing employees, a 0.8 percentage point larger reduction in the employment to population rate, a 0.8 percent larger decline in mean log weekly earnings, and larger increases in per capita unemployment, disability, and income assistance transfer benefits on the order of 2 to 3.5 percent.",
      "page": 5,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Having established the robustness of the basic setup, we build the remainder of the empirical analysis on the more detailed specification in column 6 that exploits geographic variation in import exposure conditional on initial manufacturing share, and which includes Census division dummies and measures of population demo- graphics and labor force composition.",
      "page": 19,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "card_id": "D:autor2013china",
  "paper_id": "autor2013china",
  "source": "self",
  "ccie_paper_id": "w18054",
  "extraction_meta": {
    "model": "claude-sonnet-5",
    "run_id": "T02_design_v1",
    "created_at": "2026-11-07T14:10:42.471469Z"
  }
}
```

### card2001immigrant

```json
{
  "title": "Immigrant Inflows, Native Outflows, and the Local Labor Market Impacts of Higher Immigration",
  "authors": [
    "David Card"
  ],
  "year": 2001,
  "venue": "Journal of Labor Economics",
  "doi": null,
  "research_question": "Does higher immigration into a city raise occupation-specific population shares (and depress occupation-specific wages and employment of natives and earlier immigrants), or is this effect offset by outmigration of natives and earlier immigrants from the same skill group, and are cross-city correlations between immigrant supply shocks and wages/employment confounded by local demand shocks?",
  "x_concept": "Occupation-specific relative labor supply shock from recent (post-1985) immigrant inflows into a city, i.e., the supply-push increase in the local population share of a given occupation group driven by new immigration",
  "y_concept": "Local labor market outcomes of natives and earlier immigrants: intercity migration/mobility rates, occupation-specific employment-population rates, and occupation-specific mean wages",
  "x_variable": "Log population share of occupation group j in city c (f_jc), and the recent-immigrant inflow rate R_jc = N^J_jc/N85_jc; instrumented by a predicted/supply-push immigrant inflow constructed from 1985-90 national inflows by source country, interacted with each source country's national occupation distribution and the 1985 city-settlement share of earlier immigrants from that source country",
  "y_variable": "City-occupation-group specific outflow rate, inflow rate and net population growth rate of natives and pre-1985 immigrants (1985-1990, from census mobility data); city-occupation adjusted employment-population rate; city-occupation adjusted mean log hourly wage (1989 earnings), for native men, native women, pre-1985 immigrant men, and pre-1985 immigrant women",
  "x_jel": [],
  "y_jel": [],
  "unit_of_analysis": "City (MSA/CMSA subcity) x occupation group cell (six occupation groups by 175 cities = 1,050 observations), separately by gender and nativity subgroup",
  "sample_scope": "1990 U.S. Census data on labor market outcomes in 1989 and migration between 1985 and 1990; 175 largest U.S. cities (MSAs/CMSA subcities, ranked by native-born adult population), covering men and women ages 16-68 with at least 1 year of potential labor market experience; 100% of foreign-born and a 25% random sample of U.S.-born individuals from the 5% PUMS",
  "design": "SSIV",
  "design_subtype": "immigrant_enclave",
  "variation_source": "The supply-push component of recent immigrant inflows to a city-occupation cell is constructed by combining (i) the 1985-90 national inflow of immigrants from each of 17 source-country groups, (ii) the national occupation distribution of recent immigrants from each source country, and (iii) the 1985 geographic settlement shares of earlier (pre-1985) immigrant cohorts from that source country across cities (historical enclave patterns), yielding a measure that is argued to be independent of contemporaneous city- and occupation-specific demand shocks.",
  "main_spec": "Two-step regressions: (1) migration-flow models, y_jc = Z_jc*b + R_jc*y + d_j + theta_c + e_jc, where y_jc is a component of occupation-specific population growth (native/immigrant inflow, outflow, or net growth rate), R_jc is the recent-immigrant inflow rate, d_j are occupation fixed effects and theta_c are city fixed effects, estimated by OLS and by IV using the supply-push predicted inflow as instrument for R_jc, with population-weighted and unweighted versions, pooling six occupation groups across 175 cities; (2) wage/employment models, log w_jc = u1 + u_j + v_c + d1*log f_jc + u_jc and (N_jc/P_jc) = ... + d2*log f_jc + v_jc, with occupation and city dummies plus controls for mean age, age-squared, education, percent black, percent married (and for immigrants, years in U.S. and origin-region shares), estimated by OLS and by IV using the same supply-push immigrant inflow instrument for the log population share, fitted separately for native men, native women, pre-1985 immigrant men, and pre-1985 immigrant women.",
  "key_result": "Mobility models show immigrant inflows do not generate offsetting outmigration: OLS/IV coefficients on native and earlier-immigrant outflow rates are small (near zero or slightly negative outside California), while total population growth coefficients are uniformly above one (e.g., weighted OLS population-growth coefficient of 1.26, SE 0.13, without city fixed effects 1.59, SE 0.10), indicating complementary rather than offsetting native/immigrant mobility. For employment and wages, OLS estimates imply d1 (wage) in the range -0.03 to -0.06 and IV estimates imply a larger range of about -0.1 to -0.2; the IV estimates are uniformly more negative than OLS, consistent with skill-group-specific local demand shocks biasing OLS toward zero. Using these IV estimates, the paper concludes that a 10 percentage-point immigrant inflow into an occupation group raises its log population share by about 0.10 and reduces natives'/earlier immigrants' employment rate in that occupation by about 1-2 percentage points, and reduces relative wages by about 1.5%; a very large 20-point inflow (comparable to the Mariel boatlift) would roughly double these effects, implying 1-3 percentage-point reductions in wages/employment in high-immigration gateway cities such as Miami and Los Angeles.",
  "evidence": [
    {
      "quote": "I find that intercity mobility rates of natives and earlier immigrants are insensitive to immigrant inflows. However, occupation-specific wages and employment rates are systematically lower in cities with higher relative supplies of workers in a given occupation.",
      "page": 2,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "The tendency of newly arriving immigrants to move to enclaves established by earlier immigrants from the same source country (Bartel 1989) suggests one such instrument. In particular, suppose that the total number of immigrants from a given source country who enter the United States is independent of occupation-specific demand conditions in any particular city.",
      "page": 23,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Multiplying the total inflow from a given source country by a factor reflecting the national fraction of immigrants from that country who fall into a certain occupation group gives an estimate of the supply-push component of recent immigrant inflows of a given skill group that can be used as an instrumental variable in the estimation of equation (8).",
      "page": 23,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Thus, each of the components of occupation-specific local population growth can be modeled as a function of observable city- and occupation-specific factors, a general citywide effect, and the occupation-specific new-immigrant inflow rate:",
      "page": 19,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "In fact, a population-weighted OLS regression fit to the data in figure 1 yields a coefficient of 1.26 between immigrant inflows and population growth (with a standard error of 0.13).",
      "page": 19,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "The point estimates of the coefficient y are very similar to the corresponding OLS estimates (from rows A and C, respectively) providing no evidence of endogeneity bias attributable to occupation-specific local demand shocks that draw new immigrants and other migrants in specific skill groups to certain cities.",
      "page": 26,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Rows D-F of table 6 present IV estimates that use the supply-push component of recent immigrant inflows as an instrument for the population shares. ... The IV estimates are uniformly more negative than the corresponding OLS estimates (compare rows D and E to rows A and C, respectively), which suggests the presence of skill-group-specific local demand shocks that are correlated with local population shares.",
      "page": 31,
      "verified": false,
      "origin": "paper_text"
    },
    {
      "quote": "In terms of the theoretical model, the OLS estimates in row A imply that the coefficient d, from equation 4' is in the range of -0.03 to -0.06, whereas the IV estimates in row F point to a larger estimate: one in the range of -0.1 to -0.2.",
      "page": 32,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "The results imply that immigrant inflows over the 1980s reduced wages and employment rates of low-skilled natives in traditional gateway cities like Miami and Los Angeles by 1-3 percentage points.",
      "page": 2,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "card_id": "D:card2001immigrant",
  "paper_id": "card2001immigrant",
  "source": "self",
  "ccie_paper_id": null,
  "extraction_meta": {
    "model": "claude-sonnet-5",
    "run_id": "T02_design_v1",
    "created_at": "2026-11-07T14:10:13.563117Z"
  }
}
```

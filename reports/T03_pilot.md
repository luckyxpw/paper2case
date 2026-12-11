# T03 威胁—应对卡 pilot

**GATE：STOP。** 16 篇三轮抽取已完成，提交审查，等待放行。

## Done

已处理 reviews/T03_pre_review.md 的 pilot 范围与 comment 要求；已处理 reviews/T02_fix_review.md 的验收语义与停止规则；T08 的 params_required 已在独立任务完成。
本次审计来源：{'method': 4, 'applied': 6, 'original': 3, 'comment': 3}，共 16 个来源，每篇 3 次。reply 留待 T04。comment 卡的 paper_id 指向被批评原文，来源 PDF、manifest 年份和所选 run 保存在 kb/cards_threat_provenance.json。
schema 按设计和来源角色约束；motif 是枚举，layer 由 taxonomy 填写。适用母题的名称和机制全文进入 prompt。原文/应用卡只抽显式讨论的内容，method 卡区分通用机制与推荐应对。
逐次 checkpoint、LLM 缓存、schema 校验、证据检查与原始页码审计齐备。引用仅使用真正送入模型的可用正文；参考文献和乱码页不参与校验。

## Stats

来源文档 16；计划逻辑请求 48；保留卡 144；低置信度卡 111。主批次墙钟 2864.021 秒。
所选卡引文匹配 606/614；无任何可核验引文的卡 1 张，其中保留卡 0 张。引文格式合规另列，不与文本匹配混为一项。
pytest：317 passed in 19.69s。
agreement 是同一 motif 内同一威胁语句簇出现在不同 run 的轮数 / 3；同一轮内重复提及不多计，不同威胁不互相投票。>=2/3 进入 cards_threat.parquet，较低的进入 cards_threat_lowconf.parquet。
同母题中的不同语句先做 NFKC、大小写和标点标准化，再按 token_set_ratio 所有两两相似度 >=70 的完整链接规则聚类；语句簇支持轮次存为 statement_support_runs；母题整体频率另存 motif_support_runs / motif_agreement。两者分开，避免把稳定母题下的单轮机制误作多轮支持。

### 每篇母题与证据

| 来源 PDF | role | design | 母题分布（卡数） | 保留 | 低置信 | 所选卡引文匹配 |
|---|---|---|---|---|---|---|
| goodmanbacon2021timing | method | DID | DID-BAD-CONTROLS×1; DID-CONTROL-CHOICE×3; DID-PT-PRETEST×2; DID-PT-TREND×3; DID-TWFE-STAGGERED×3; GEN-OTHER×5 | 6 | 11 | 44/46 (95.65%) |
| roth2023trending | method | DID | DID-ANTICIPATION×2; DID-BAD-CONTROLS×1; DID-CONCURRENT×1; DID-CONTROL-CHOICE×1; DID-ES-CONTAMINATION×1; DID-FUNCTIONAL-FORM×1; DID-INFERENCE×5; DID-PT-PRETEST×2; DID-PT-TREND×2; DID-SELECTION-TIMING×1; DID-SPILLOVER×1; DID-TWFE-STAGGERED×1; GEN-OTHER×2 | 18 | 3 | 51/51 (100.00%) |
| andrews2019weakiv | method | IV | GEN-OTHER×7; IV-INFERENCE-LEVERAGE×1; IV-SPECIFICATION-SEARCH×1; IV-WEAK×9 | 10 | 8 | 49/49 (100.00%) |
| borusyak2025ssguide | method | SSIV | GEN-OTHER×1; IV-EXCLUSION×2; IV-LATE-INTERPRETATION×1; IV-MANY×1; IV-WEAK×1; SSIV-DYNAMICS×2; SSIV-INCOMPLETE-SHARES×1; SSIV-INFERENCE×2; SSIV-MECHANICAL×1; SSIV-SHARES×6; SSIV-SHOCKS×4 | 11 | 11 | 47/49 (95.92%) |
| stevenson2006divorce | applied | DID | DID-COMPOSITION×3; DID-CONCURRENT×1; DID-CONTROL-CHOICE×1; DID-MEASUREMENT×6; DID-PT-TREND×3 | 7 | 7 | 38/38 (100.00%) |
| gentzkow2011newspapers | applied | DID | DID-CONCURRENT×2; DID-CONTROL-CHOICE×1; DID-FUNCTIONAL-FORM×1; DID-INFERENCE×2; DID-MEASUREMENT×5; DID-PT-TREND×3; DID-SELECTION-TIMING×1; DID-SPILLOVER×1; GEN-OTHER×2 | 10 | 8 | 43/44 (97.73%) |
| angrist1991qob | applied | IV | GEN-OTHER×1; IV-DATA-ERROR×1; IV-EXCLUSION×5; IV-INDEPENDENCE×2; IV-LATE-INTERPRETATION×1 | 6 | 4 | 27/27 (100.00%) |
| dobbie2018bail | applied | IV | GEN-OTHER×5; IV-EXCLUSION×1; IV-INDEPENDENCE×1; IV-LATE-INTERPRETATION×1; IV-MONOTONICITY×2; IV-WEAK×2 | 8 | 4 | 27/27 (100.00%) |
| autor2013china | applied | SSIV | GEN-OTHER×11; IV-EXCLUSION×1; IV-INDEPENDENCE×1; IV-INFERENCE-LEVERAGE×1; IV-LATE-INTERPRETATION×1; IV-OLS-GAP×1; IV-SPATIAL×1; SSIV-SHARES×2; SSIV-SHOCKS×5 | 13 | 11 | 52/52 (100.00%) |
| card2001immigrant | applied | SSIV | GEN-OTHER×11; IV-INDEPENDENCE×1; IV-LATE-INTERPRETATION×2; IV-WEAK×1; SSIV-SHARES×1 | 9 | 7 | 40/40 (100.00%) |
| acemoglu2001institutions | original | IV | GEN-OTHER×2; IV-DATA-ERROR×4; IV-EXCLUSION×5; IV-INDEPENDENCE×4; IV-INFERENCE-LEVERAGE×3; IV-LATE-INTERPRETATION×2; IV-OLS-GAP×2; IV-SPATIAL×1; IV-WEAK×1 | 10 | 14 | 54/54 (100.00%) |
| albouy2012institutions | comment | IV | GEN-OTHER×3; IV-DATA-ERROR×7; IV-EXCLUSION×1; IV-INDEPENDENCE×2; IV-INFERENCE-LEVERAGE×2; IV-WEAK×2 | 7 | 10 | 37/39 (94.87%) |
| miguel2004conflict | original | IV | GEN-OTHER×1; IV-EXCLUSION×5; IV-INDEPENDENCE×1; IV-INFERENCE-LEVERAGE×1; IV-OLS-GAP×1; IV-WEAK×1 | 7 | 3 | 18/18 (100.00%) |
| ciccone2011conflict | comment | IV | GEN-OTHER×4 | 3 | 1 | 9/9 (100.00%) |
| donohue2001crime | original | DID | DID-COMPOSITION×1; DID-CONCURRENT×1; DID-CONTROL-CHOICE×1; DID-INFERENCE×2; DID-MEASUREMENT×6; DID-PT-TREND×2; DID-SPILLOVER×2; GEN-OTHER×3 | 12 | 6 | 44/44 (100.00%) |
| foote2008crime | comment | DID | DID-CONCURRENT×2; DID-INFERENCE×1; DID-MEASUREMENT×4; DID-PT-TREND×2; GEN-OTHER×1 | 7 | 3 | 26/27 (96.30%) |

### 耗时与订阅额度估算

请求总秒数是三次请求的耗时之和；本篇跨度是首次请求开始至末次完成，包含并行重叠及排队间隔，不能相加作为批次墙钟。

| 来源 PDF | 三次请求总秒数 | 本篇起止跨度秒 |
|---|---|---|
| goodmanbacon2021timing | 323.309 | 217.597 |
| roth2023trending | 584.839 | 396.060 |
| andrews2019weakiv | 387.285 | 254.106 |
| borusyak2025ssguide | 410.568 | 271.056 |
| stevenson2006divorce | 272.577 | 189.790 |
| gentzkow2011newspapers | 348.659 | 207.355 |
| angrist1991qob | 255.469 | 171.522 |
| dobbie2018bail | 285.196 | 185.099 |
| autor2013china | 386.845 | 273.691 |
| card2001immigrant | 315.518 | 224.189 |
| acemoglu2001institutions | 653.088 | 358.242 |
| albouy2012institutions | 362.370 | 254.943 |
| miguel2004conflict | 263.052 | 207.953 |
| ciccone2011conflict | 183.999 | 131.526 |
| donohue2001crime | 380.541 | 277.784 |
| foote2008crime | 284.301 | 221.538 |

按 PLAN 的约 25 篇 method、80 篇 applied、16–20 篇 S2 原文/comment 估计，2 并发所需纯处理墙钟约 **5.72–5.92 小时**。
计算使用本次各角色三次请求总秒数的均值，组间假定不重复；如原文与 S3 重复应扣除。未计订阅限流等待、人工补 PDF 和其他阶段。当前本地 16 篇适用文档已在 pilot 范围内；该估算没有触发扩库调用。

### 本地重聚合与断点验证

大小写/标点标准化使保留卡 284→242，低置信度 13→13；模型响应未重抽，usage 81→81。
再次复跑：48 skipped，parquet 未改变=True，usage 81→81，复跑墙钟 1.019 秒。完整证据见 T03_resume_verification.json。

同母题内同簇支持口径进一步使保留卡 242→144、低置信度 13→111。checkpoint 文件和 usage 未改变；原母题频率保留供审查。

### 一致率分布

| agreement | 卡片数 |
|---|---|
| 1/3 | 111 |
| 2/3 | 63 |
| 3/3 | 81 |

![三轮抽取一致率分布](../figures/T03_agreement.png)

[SVG](../figures/T03_agreement.svg) · [PDF](../figures/T03_agreement.pdf) · [PNG](../figures/T03_agreement.png) · [绘图代码](../figures/T03_agreement.py) · [QA 与绘图工作流来源](../figures/T03_agreement_QA.md)。PNG 为 600 DPI，SVG 保留文字，PDF 嵌入字体。

### 应对方式

| response_type | 全部卡 | 保留卡 |
|---|---|---|
| acknowledged_not_addressed | 23 | 14 |
| alternative_design | 19 | 8 |
| alternative_estimator | 53 | 38 |
| argument_only | 32 | 19 |
| diagnostic_test | 44 | 23 |
| robustness_check | 80 | 39 |
| sensitivity_bound | 4 | 3 |

### 严重度

| severity | 全部卡 | 保留卡 |
|---|---|---|
| high | 24 | 17 |
| low | 50 | 27 |
| medium | 181 | 100 |

### taxonomy layer

| layer | 全部卡 | 保留卡 |
|---|---|---|
| estimation | 22 | 9 |
| identification | 130 | 78 |
| inference | 44 | 26 |
| unknown | 59 | 31 |

### GEN-OTHER

全部卡 59/255（23.14%）；保留卡 31/144（21.53%）。标签按原始模型输出保留，不在抽取中扩展 taxonomy。

| label | 卡数 | 来源 PDF |
|---|---|---|
| Carryover effects with reversible treatment | 1 | roth2023trending |
| Chinese and Mexican trade effects cannot be separated | 1 | autor2013china |
| Completed schooling mismeasures schooling attended | 1 | angrist1991qob |
| Conflict persistence and dynamic panel inconsistency | 1 | ciccone2011conflict |
| Confounded attribution of changes across media eras | 1 | gentzkow2011newspapers |
| Confounded interpretation of competition heterogeneity | 1 | gentzkow2011newspapers |
| Conservative projection inference for parameter subsets | 1 | andrews2019weakiv |
| Conservative projection inference with nuisance coefficients | 1 | andrews2019weakiv |
| Constant-effect model misspecification invalidates robust coverage | 1 | andrews2019weakiv |
| Covariate-adjusted linear DID under treatment-effect heterogeneity | 1 | roth2023trending |
| Cross-occupation migration spillovers | 1 | card2001immigrant |
| Demographic differences in effective labor supply | 1 | card2001immigrant |
| Employment selection in observed wages | 2 | autor2013china |
| Endogenous industry and capital adjustment | 1 | card2001immigrant |
| Endogenous robustness controls | 2 | acemoglu2001institutions |
| Exposure shares responding to identifying shocks | 1 | borusyak2025ssguide |
| Generated-outcome uncertainty after pre-trend adjustment | 1 | goodmanbacon2021timing |
| Geographic mobility and diffusion of local shocks | 1 | autor2013china |
| Imported inputs provide offsetting productivity benefits | 1 | autor2013china |
| Incomplete measurement of trade channels | 1 | autor2013china |
| Influence of large and extreme-exposure states | 1 | donohue2001crime |
| Lagged versus contemporaneous abortion effects not separately identified | 1 | donohue2001crime |
| Limited precision for longer-run crime effects | 1 | dobbie2018bail |
| Local labor demand confounds relative labor supply | 1 | card2001immigrant |
| Local prices and real earnings interpretation | 1 | autor2013china |
| Low power of robust tests in overidentified models | 1 | andrews2019weakiv |
| Mean reversion confounds rainfall growth with rainfall shocks | 1 | ciccone2011conflict |
| Measurement and limited support in effect-moderation analysis | 1 | miguel2004conflict |
| Mechanical cohort-size correlation from abortion-ratio denominator | 1 | foote2008crime |
| Mismatched comparison weights in triple differences | 1 | goodmanbacon2021timing |
| Mismatched weights in triple-difference falsification | 1 | goodmanbacon2021timing |
| Misspecified occupational competition groups | 1 | card2001immigrant |
| National effects not identified by regional contrasts | 1 | autor2013china |
| Offsetting intercity mobility and delayed responses | 1 | card2001immigrant |
| Omitted competition in third-country markets | 1 | autor2013china |
| Omitted conflict persistence and dynamic-panel inconsistency | 1 | ciccone2011conflict |
| Omitted export demand and supply-chain measurement | 1 | autor2013china |
| Omitted mortality during migration | 1 | albouy2012institutions |
| Omitted voyage mortality in settlement costs | 1 | albouy2012institutions |
| Own-observation contamination of judge leniency | 1 | dobbie2018bail |
| Pooling conflict onset and continuation | 1 | ciccone2011conflict |
| Poor power of non-homoskedastic robust test constructions | 1 | andrews2019weakiv |
| Poor power of weighted or restricted-statistic robust tests | 1 | andrews2019weakiv |
| Power loss from AR tests in overidentified models | 1 | andrews2019weakiv |
| Regional estimates and national general equilibrium | 1 | autor2013china |
| Relative effects do not identify overall wage effects | 1 | card2001immigrant |
| Selection into linked tax records | 1 | dobbie2018bail |
| Selective employment in observed wages | 1 | card2001immigrant |
| Shared mortality observations induce clustered errors | 1 | albouy2012institutions |
| Skill grouping and CES substitution restrictions | 1 | card2001immigrant |
| Skill-group definition and substitution restrictions | 1 | card2001immigrant |
| Unequal labor efficiency within occupations | 1 | card2001immigrant |
| Unidentified system-wide deterrence effects | 1 | dobbie2018bail |
| Unit-specific trends absorb dynamic treatment effects | 1 | goodmanbacon2021timing |
| Unobserved informal earnings and consumption | 1 | dobbie2018bail |
| Variance-weighted estimand differs from the target ATT | 1 | goodmanbacon2021timing |
| Weak separation of legalization timing and persistent abortion intensity | 1 | donohue2001crime |

### Token 用量与实际后端

| provider | 网关尝试 | 成功 | 失败 | input | 其中缓存读取 | output | 用量未知事件 | 本机模型选择器 | CLI 实际模型名 |
|---|---|---|---|---|---|---|---|---|---|
| claude_cli | 6 | 0 | 6 | 0 | 0 | 0 | 0 | 未回传 | 未回传 |
| codex_cli | 49 | 48 | 1 | 2016800 | 17920 | 220654 | 0 | gpt-6.1-sol | 未回传 |

Codex input_tokens 已包含缓存输入，cache_read 为其中子集，没有再次相加。用量未知事件保留为未知，表内总数只累计可取得值。CLI 的 temperature/max_tokens 控制按既有后端限制忽略，config threats 仍为 0.7 / 16000。
Claude 在首批请求遇到明确订阅限流后，各请求按上限重试，停发剩余排队项；auto 随后使用桌面版 Codex CLI 和本机默认选择器。Codex 有一次 CLIProcessError（日志显示内部网络重连超时），网关重试后成功。表内次数为网关 provider 调用，不是 CLI 内部 HTTP 重连次数；用量以 CLI 汇总为准。细节与官方依据见 T03_auto_provider.md，逐次安全记录见 T03_provider_attempts.json。所有调用均经 llm.py。

### Comment 对照

预期母题仅作审查对照，从未送入抽取 prompt。表中的未抽出是三轮结果观察，不等于证明原文没有该威胁。引用页均为 comment PDF 的物理页。

| pair / comment | 预期 | 保留 | 仅低置信 | 三轮未抽出 |
|---|---|---|---|---|
| institutions / albouy2012institutions | IV-DATA-ERROR; IV-EXCLUSION; IV-WEAK | GEN-OTHER; IV-DATA-ERROR; IV-EXCLUSION; IV-INDEPENDENCE; IV-WEAK | IV-INFERENCE-LEVERAGE |  |
| rainfall / ciccone2011conflict | IV-EXCLUSION; IV-SPECIFICATION-SEARCH | GEN-OTHER |  | IV-EXCLUSION; IV-SPECIFICATION-SEARCH |
| abortion / foote2008crime | DID-CONCURRENT; DID-MEASUREMENT | DID-CONCURRENT; DID-INFERENCE; DID-MEASUREMENT; DID-PT-TREND; GEN-OTHER |  |  |

#### institutions：albouy2012institutions

目标原文：acemoglu2001institutions。来源版本与年份见 S2 PDF 元数据及清单 notes。

**GEN-OTHER — 新增（保留）**。解释（本代理）：本轮额外保留了共享测量误差的相关性、迁移旅途死亡成本等未归入既有专门母题的机制。GEN-OTHER 与既有母题是否重叠，需要结合标签列表审查；这里保留原始分类及原文依据。

来源 albouy2012institutions，物理第 46 页；对应卡 T:acemoglu2001institutions:GEN-OTHER:4：

> Another consideration AJR do not address is the mortality cost of traveling from Europe to potential colonies. It seems reasonable that if mortality rates in a destination country deterred potential settlers, then so did the mortality rates on the voyage there.

来源 albouy2012institutions，物理第 46 页；对应卡 T:acemoglu2001institutions:GEN-OTHER:4：

> However, there is no clear model for how these “traveling” mortality rates should be combined with mortality rates within countries.

**IV-INDEPENDENCE — 新增（保留）**。解释（本代理）：评论将死亡率测量与既有发展水平、战役环境的关联单独讨论，因此本轮还抽出了工具独立性问题。这与纯粹的数据构造错误不是同一表述；下列原句支持该分类依据，是否保留仍由审查决定。

来源 albouy2012institutions，物理第 9 页；对应卡 T:acemoglu2001institutions:IV-INDEPENDENCE:6：

> If measured mortality rates are negatively related to economic development in the nineteenth century, and early development is positively related to current development, then this creates a bias in favor of AJR’s hypothesis.

来源 albouy2012institutions，物理第 8 页；对应卡 T:acemoglu2001institutions:IV-INDEPENDENCE:5：

> The distinction between barracks and campaign rates affects AJR’s analysis since campaign rates are more likely to be used in countries with high risk of capital expropriation and low GDP per capita.

**IV-INFERENCE-LEVERAGE — 新增（仅低置信）**。解释（本代理）：评论指出多国共享同一死亡率数据会共享测量误差，需要聚类推断。本轮把这一问题列为有效独立信息与聚类推断风险；下列原句支持这一额外分类。

来源 albouy2012institutions，物理第 14 页；对应卡 T:acemoglu2001institutions:IV-INFERENCE-LEVERAGE:4：

> Note that as mortality data are shared by some countries, any measurement error will be shared by those countries, introducing serial correlation into the residuals known as “clustering” (see Moulton, 1990).

#### rainfall：ciccone2011conflict

目标原文：miguel2004conflict。来源版本与年份见 S2 PDF 元数据及清单 notes。

**GEN-OTHER — 新增（保留）**。解释（本代理）：三轮都将主要机制放入 GEN-OTHER，包括均值回复下增长率的解释、冲突滞后项与动态面板问题，以及冲突发生/持续的隐含约束。现有 IV 母题是否足以覆盖这些机制，需要审查；没有擅自扩展 taxonomy。

来源 ciccone2011conflict，物理第 6 页；对应卡 T:miguel2004conflict:GEN-OTHER:1：

> MSS also present instrumental vari­ (2004)ables results. These are subject to the same issues as their least squares results, see Ciccone and therefore not discussed separately here. (2011a),

来源 ciccone2011conflict，物理第 9 页；对应卡 T:miguel2004conflict:GEN-OTHER:1：

> Moreover, the latest data do not support the hypothesis that civil conflict incidence follows lower rainfall levels or negative rainfall shocks. If anything, the statistically significant coefficients in columns 7 and 8 point in the opposite direction.

**IV-EXCLUSION — 预期但三轮均未抽出**。解释（本代理）：三轮没有单列排除限制标签。所引段落批评均值回复下对降雨增长率系数的解释，并说明 IV 结果面临同样问题；这不直接等于另一个降雨影响冲突的排除限制通道。该解释不能证明排除限制成立，仍需审查。

来源 ciccone2011conflict，物理第 6 页；对应卡 T:miguel2004conflict:GEN-OTHER:1：

> MSS also present instrumental vari­ (2004)ables results. These are subject to the same issues as their least squares results, see Ciccone and therefore not discussed separately here. (2011a),

来源 ciccone2011conflict，物理第 9 页；对应卡 T:miguel2004conflict:GEN-OTHER:1：

> Moreover, the latest data do not support the hypothesis that civil conflict incidence follows lower rainfall levels or negative rainfall shocks. If anything, the statistically significant coefficients in columns 7 and 8 point in the opposite direction.

**IV-SPECIFICATION-SEARCH — 预期但三轮均未抽出**。解释（本代理）：本轮识别了增长率/水平和动态规格解释问题，却没有将其判为规格搜索或研究者自由度。下列均值回复与 IV 段落支持这一焦点；可能需要独立的动态或函数形式母题，而非直接把它等同于选择性搜索。

来源 ciccone2011conflict，物理第 6 页；对应卡 T:miguel2004conflict:GEN-OTHER:1：

> MSS also present instrumental vari­ (2004)ables results. These are subject to the same issues as their least squares results, see Ciccone and therefore not discussed separately here. (2011a),

来源 ciccone2011conflict，物理第 9 页；对应卡 T:miguel2004conflict:GEN-OTHER:1：

> Moreover, the latest data do not support the hypothesis that civil conflict incidence follows lower rainfall levels or negative rainfall shocks. If anything, the statistically significant coefficients in columns 7 and 8 point in the opposite direction.

#### abortion：foote2008crime

目标原文：donohue2001crime。来源版本与年份见 S2 PDF 元数据及清单 notes。

**DID-INFERENCE — 新增（保留）**。解释（本代理）：评论还指出出生年×州聚类不能覆盖同州跨年龄/年份的残差相关，改用州聚类后部分显著性消失，因此额外列为推断层问题。下列标准误与显著性原句支持这一分类。

来源 foote2008crime，物理第 6 页；对应卡 T:donohue2001crime:DID-INFERENCE:3：

> In this case, as stressed by Joyce [forthcoming], there may be a correlation between the error for, say, 17-year-olds in one year and other age groups (besides 18-year-olds) in the following year, even after entering all the ﬁxed eﬀects.

来源 foote2008crime，物理第 15 页；对应卡 T:donohue2001crime:DID-INFERENCE:3：

> As we note in Section 2, the violent crime coeﬃcient is no longer signiﬁcantly diﬀerent from zero when state-clustered errors are used.

**DID-PT-TREND — 新增（保留）**。解释（本代理）：评论用堕胎尚不可能影响犯罪时期的相关性和异质犯罪趋势质疑跨州识别，并加入基期犯罪水平×趋势。这是与共时冲击相邻但更具体的趋势问题；本次额外标签由下列原句支持。

来源 foote2008crime，物理第 10 页；对应卡 T:donohue2001crime:DID-PT-TREND:4：

> Without some direct control for omitted factors that drive this correlation, entering division-year dummies in these regressions will exacerbate, not solve, the omitted variables problem.

来源 foote2008crime，物理第 12 页；对应卡 T:donohue2001crime:DID-PT-TREND:4：

> None of the abortion coeﬃcients are statistically signiﬁcant.

**GEN-OTHER — 新增（保留）**。解释（本代理）：评论区分队列规模效应与选择效应，并说明总逮捕数和堕胎/出生比率可机械地产生负相关。本轮将估计目标与变量尺度错配保留为 GEN-OTHER；是否可并入测量或函数形式母题，留给审查。

来源 foote2008crime，物理第 5 页；对应卡 T:donohue2001crime:GEN-OTHER:4：

> A true test of the cohort-size eﬀect would regress the number of births on a discrete indicator of the availability of abortion, then trace out the implications of any decline in birth rates for the nation’s per capita crime rate.

来源 foote2008crime，物理第 5 页；对应卡 T:donohue2001crime:GEN-OTHER:4：

> Therefore, arrests and the abortion-births ratio should be negatively related in a total-arrests regression, even if no selection or cohort-size eﬀects exist.


## Samples

固定 seed=20261112，从保留卡抽取 10 张全文。所有卡全文另见 T03_threat_cards.json。

### T:borusyak2025ssguide:SSIV-MECHANICAL

来源：borusyak2025ssguide，manifest 年份：2025；所选 run：1。

~~~json
{
  "motif_id": "SSIV-MECHANICAL",
  "motif_other_label": null,
  "threat_statement": "A shift-share estimator can require bias correction when its shifts are estimated from the same sample.",
  "mechanism": "In-sample estimation of aggregate shifts introduces an additional source of estimation bias; the supplied main text flags this issue without deriving the own-contribution channel.",
  "bias_direction": "unknown",
  "response_type": "alternative_estimator",
  "response_detail": "Consider the leave-out shift-share estimator. The main text states that it helps when shifts are estimated from the sample, while implementation details are deferred to the unavailable appendix.",
  "response_outcome": "na",
  "severity": "medium",
  "severity_rationale": "The paper identifies a bias requiring correction but supplies neither a magnitude nor an evaluated correction in the available text.",
  "data_requirements": "Underlying unit-level data used to estimate shifts, allowing aggregate shifts to be reconstructed while leaving out own observations.",
  "evidence": [
    {
      "quote": "The ­shift-share estimator also requires a similar bias correction when the shifts are estimated from the sample, as in Bartik (1991). In online Appendix A.12, we discuss the ­leave-out ­shift-share estimator that helps in this scenario.",
      "page": 20,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "design": "SSIV",
  "card_kind": "generic",
  "raised_by": "method_paper",
  "card_id": "T:borusyak2025ssguide:SSIV-MECHANICAL",
  "paper_id": "borusyak2025ssguide",
  "agreement": 0.6666666666666666,
  "layer": "estimation"
}
~~~

### T:roth2023trending:DID-PT-PRETEST:2

来源：roth2023trending，manifest 年份：2023；所选 run：1。

~~~json
{
  "motif_id": "DID-PT-PRETEST",
  "motif_other_label": null,
  "threat_statement": "Conventional pre-trend tests can fail to detect economically important violations because of low power. An insignificant pre-trend therefore provides weak assurance that treatment estimates are unbiased.",
  "mechanism": "Imprecise placebo estimates make rejection unlikely even for differential trends capable of generating large treatment-effect biases and spurious significance.",
  "bias_direction": "ambiguous",
  "response_type": "diagnostic_test",
  "response_detail": "Assess power against economically relevant hypothesized violations using Roth's tools, and consider non-inferiority tests that reject a null of large pre-trends only with evidence that trends are small. Reported simulations calibrated to published studies found that linear violations detected only 50% of the time often produced biases as large as or larger than the estimated effect. Non-inferiority tests improve detection guarantees but do not ensure valid treatment-effect confidence intervals; formal sensitivity analysis is also recommended.",
  "response_outcome": "na",
  "severity": "medium",
  "severity_rationale": "Undetected violations can rival the estimated effect, and power diagnostics expose the problem but do not themselves validate causal inference.",
  "data_requirements": "Pre-treatment event-study estimates and covariance, post-treatment estimates, economically meaningful alternative trend paths, and a threshold defining a large pre-trend.",
  "evidence": [
    {
      "quote": "A second issue is that even if there are pre-existing differences in trends, the tests described above may fail to reject\nowing to low power (Bilinski and Hatfield, 2018; Freyaldenhoven et al., 2019; Kahn-Lang and Lang, 2020; Roth, 2022).",
      "page": 16,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "In addition to being concerning from a theoretical point of view, the possibility of low power appears to be relevant in\npractice: in simulations calibrated to papers published in three leading economics journals, Roth (2022) found that linear\nviolations of parallel trends that conventional tests would detect only 50% of the time often produce biases as large as\n(or larger than) the estimated treatment effect.",
      "page": 16,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Roth (2022) developed tools to conduct power analyses and calculate\nthe likely distortions from pre-testing under researcher-hypothesized violations of parallel trends.",
      "page": 17,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "design": "DID",
  "card_kind": "generic",
  "raised_by": "method_paper",
  "card_id": "T:roth2023trending:DID-PT-PRETEST:2",
  "paper_id": "roth2023trending",
  "agreement": 1.0,
  "layer": "inference"
}
~~~

### T:borusyak2025ssguide:SSIV-INFERENCE:1

来源：borusyak2025ssguide，manifest 年份：2025；所选 run：1。

~~~json
{
  "motif_id": "SSIV-INFERENCE",
  "motif_other_label": null,
  "threat_statement": "Units with similar exposure shares can have correlated instruments and correlated outcome errors. Conventional inference can therefore be invalid under the exogenous-shifts approach.",
  "mechanism": "Common exposure to observed and unobserved shocks creates dependence across units that ordinary unit-level standard errors need not capture.",
  "bias_direction": "inference_only",
  "response_type": "alternative_estimator",
  "response_detail": "Use the exposure-robust variance estimator of Adão, Kolesár, and Morales, allowing mutually uncorrelated shifts or known shift clusters, or estimate the equivalent weighted shift-level IV regression. The latter reproduces the shift-share coefficient while allowing appropriate clustering, spatial dependence, and serial correlation at the shift level.",
  "response_outcome": "na",
  "severity": "medium",
  "severity_rationale": "The paper describes potentially serious inference failures and remedies whose validity depends on correctly accommodating shift dependence.",
  "data_requirements": "Unit-level outcomes, treatments, controls and shares; shifts and shift-level controls; shift clustering or dependence information.",
  "evidence": [
    {
      "quote": "For example, regions specializing in the same industries will be affected by the same (potentially unob­served) industry shocks. Adão, Kolesár, and Morales (2019) show with a Monte Carlo simulation that this issue can be very serious in practice.",
      "page": 14,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "First, Adão, Kolesár, and Morales (2019) provide a variance estimator that is asymptotically valid regardless of the correlation structure of the errors across observations, as long as the exogenous shifts are mutually uncorrelated or clustered in a known way (for example, by group of industries).",
      "page": 14,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "design": "SSIV",
  "card_kind": "generic",
  "raised_by": "method_paper",
  "card_id": "T:borusyak2025ssguide:SSIV-INFERENCE:1",
  "paper_id": "borusyak2025ssguide",
  "agreement": 0.6666666666666666,
  "layer": "inference"
}
~~~

### T:gentzkow2011newspapers:DID-MEASUREMENT:2

来源：gentzkow2011newspapers，manifest 年份：2011；所选 run：1。

~~~json
{
  "motif_id": "DID-MEASUREMENT",
  "motif_other_label": null,
  "threat_statement": "Assigning newspapers to counties using fixed geographic boundaries can place cities in the wrong historical county when county borders change.",
  "mechanism": "Incorrect city-county assignments mismatch newspaper exposure with county electoral outcomes and can create erroneous measured entries or exits.",
  "bias_direction": "unknown",
  "response_type": "robustness_check",
  "response_detail": "A historical atlas audit finds incorrect city-county assignment in 0.98 percent of cases in 1900. Excluding counties with border changes during 1870–1960 yields a turnout coefficient of 0.0038 and vote-share coefficient of 0.0005, compared with baseline values of 0.0034 and 0.0002.",
  "response_outcome": "passed",
  "severity": "low",
  "severity_rationale": "The measured assignment error is uncommon, and excluding counties with border changes preserves the main findings.",
  "data_requirements": "Historical county boundary changes, city-county crosswalks, historical atlases, newspaper locations, and county election data.",
  "evidence": [
    {
      "quote": "This approach assumes that county boundaries are constant over time, when in fact they do sometimes change.",
      "page": 34,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "In an audit of city-county matches in 1900, using a 1900 atlas of US counties, we find that cities were incorrectly assigned in 0.98 percent of cases.",
      "page": 34,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "The ninth row of the table excludes counties with border changes in the decades 1870–1960.",
      "page": 36,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "design": "DID",
  "card_kind": "instance",
  "raised_by": "authors",
  "card_id": "T:gentzkow2011newspapers:DID-MEASUREMENT:2",
  "paper_id": "gentzkow2011newspapers",
  "agreement": 1.0,
  "layer": "identification"
}
~~~

### T:card2001immigrant:GEN-OTHER:9

来源：card2001immigrant，manifest 年份：2001；所选 run：1。

~~~json
{
  "motif_id": "GEN-OTHER",
  "motif_other_label": "Relative effects do not identify overall wage effects",
  "threat_statement": "The study estimates relative occupation-specific wage effects, while immigration could also affect a city's overall wage level.",
  "mechanism": "City fixed effects absorb common wage changes, so small relative effects do not establish small effects on the overall level of wages.",
  "bias_direction": "unknown",
  "response_type": "acknowledged_not_addressed",
  "response_detail": "The author explicitly states that examining overall city wage effects is beyond the article's scope.",
  "response_outcome": "na",
  "severity": "medium",
  "severity_rationale": "The limitation leaves overall wage effects unidentified without undermining the stated relative-effect estimand.",
  "data_requirements": "Data and an identification strategy for citywide wage-level responses to immigration.",
  "evidence": [
    {
      "quote": "Shifts in the relative supply of the different skill groups may,\nof course,  affect the overall level of wages in a city, but a complete\nexamination of this possibility is beyond the scope of this article.",
      "page": 37,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "design": "SSIV",
  "card_kind": "instance",
  "raised_by": "authors",
  "card_id": "T:card2001immigrant:GEN-OTHER:9",
  "paper_id": "card2001immigrant",
  "agreement": 0.6666666666666666,
  "layer": "unknown"
}
~~~

### T:angrist1991qob:IV-EXCLUSION:3

来源：angrist1991qob，manifest 年份：1991；所选 run：1。

~~~json
{
  "motif_id": "IV-EXCLUSION",
  "motif_other_label": null,
  "threat_statement": "For men born between 1925 and 1928, quarter of birth is related to World War II veteran status. An earnings effect of military service could therefore contaminate the schooling instrument.",
  "mechanism": "Quarter of birth could influence earnings through military service rather than exclusively through education.",
  "bias_direction": "unknown",
  "response_type": "argument_only",
  "response_detail": "The authors argue that this concern does not apply to men born after 1930 because they were outside the World War II draft cohorts. For men born in 1925–1928, they report that the veterans' earnings premium is negative but very close to zero.",
  "response_outcome": "na",
  "severity": "low",
  "severity_rationale": "The authors identify an unaffected later cohort and argue that the relevant earnings premium in the exposed cohorts is nearly zero.",
  "data_requirements": "Quarter and year of birth, World War II veteran status, schooling, and earnings.",
  "evidence": [
    {
      "quote": "Elsewhere, we have shown that World War II veteran status  is related to\nquarter of birth for men born between 1925 and 1928. This is not an issue for men\nborn after 1930, however, because they were not covered by the World War II draft.",
      "page": 18,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Furthermore, the veterans' earnings premium for men born 1925-1928  is negative\nbut very close to zero (see Angrist and Krueger [1989]).",
      "page": 18,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "design": "IV",
  "card_kind": "instance",
  "raised_by": "authors",
  "card_id": "T:angrist1991qob:IV-EXCLUSION:3",
  "paper_id": "angrist1991qob",
  "agreement": 1.0,
  "layer": "identification"
}
~~~

### T:card2001immigrant:GEN-OTHER:8

来源：card2001immigrant，manifest 年份：2001；所选 run：1。

~~~json
{
  "motif_id": "GEN-OTHER",
  "motif_other_label": "Endogenous industry and capital adjustment",
  "threat_statement": "The single-output model omits changes in industry composition and capital that can accommodate increased supplies of particular skills. Anticipated immigration could induce such adjustment before the observed outcomes.",
  "mechanism": "Expansion of industries using abundant skills acts like a demand shock positively correlated with labor supply, reducing measured negative supply effects relative to a fixed-industry benchmark and making effects horizon dependent.",
  "bias_direction": "upward",
  "response_type": "argument_only",
  "response_detail": "The author argues that unprecedented 1980s inflows were unlikely to have been fully accommodated, while acknowledging partial anticipation and specialization. Supply-push IV based on short-run shifts is argued to approximate fixed-industry effects more closely; no direct industry-adjustment test is reported.",
  "response_outcome": "na",
  "severity": "medium",
  "severity_rationale": "The argument supports a short-run interpretation but does not measure endogenous adjustment or establish long-run effects.",
  "data_requirements": "Historical settlement patterns and national immigration flows for the IV; city-level industry composition, product mix and capital histories for direct assessment.",
  "evidence": [
    {
      "quote": "Nevertheless, employers in some immi-\ngrant gateway cities could have anticipated some fraction of the relative\nsupply shifts that actually occurred, leading to some specialization and a\nlessening of impacts on the relative wage structure.",
      "page": 8,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Instrumental variable estimates\nbased on exogenous short-run supply shifts (such as the supply-push\ncomponent of immigrant inflows to each city) should be larger in mag-\nnitude and closer to the parameter values that would arise with a fixed\nindustry structure.",
      "page": 8,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "design": "SSIV",
  "card_kind": "instance",
  "raised_by": "authors",
  "card_id": "T:card2001immigrant:GEN-OTHER:8",
  "paper_id": "card2001immigrant",
  "agreement": 0.6666666666666666,
  "layer": "unknown"
}
~~~

### T:miguel2004conflict:GEN-OTHER:4

来源：ciccone2011conflict，manifest 年份：2011；所选 run：3。

~~~json
{
  "motif_id": "GEN-OTHER",
  "motif_other_label": "Pooling conflict onset and continuation",
  "threat_statement": "Using conflict incidence as the outcome implicitly assumes that rainfall affects conflict outbreak and conflict continuation in the same way. Ciccone identifies this restriction and separately examines conflict onset.",
  "mechanism": "An incidence indicator equals one for both newly starting and continuing conflicts. Its rainfall coefficient therefore combines potentially different relationships with outbreak and continuation, limiting interpretation as an effect on conflict initiation.",
  "bias_direction": "ambiguous",
  "response_type": "robustness_check",
  "response_detail": "Ciccone estimates onset regressions using country-years without conflict in the preceding year, alongside incidence regressions. In MSS's data, lagged rainfall growth predicts onset negatively at the 10 percent level, but the level specification indicates that onset is less likely after low rainfall two years earlier, significant at 5 percent. Updated data show no significant relationship between conflict onset and rainfall levels or growth. No separate test equating onset and continuation effects is reported.",
  "response_outcome": "mixed",
  "severity": "medium",
  "severity_rationale": "Separate onset estimates address interpretation partly, but the equality of rainfall effects on outbreak and continuation is not directly tested.",
  "data_requirements": "Country-year conflict histories sufficient to identify outbreaks and preceding conflict status, linked to current and lagged rainfall and country controls.",
  "evidence": [
    {
      "quote": "Civil conflict inci-\ndence subsumes conflict onset         and conflict continuation.",
      "page": 8,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Hence, the implicit                             (outbreak)assumption when using conflict incidence instead of conflict onset as the dependent\nvariable is that rainfall affects conflict onset and conflict continuation in the same way.",
      "page": 8,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "design": "IV",
  "card_kind": "instance",
  "raised_by": "comment",
  "card_id": "T:miguel2004conflict:GEN-OTHER:4",
  "paper_id": "miguel2004conflict",
  "agreement": 0.6666666666666666,
  "layer": "unknown"
}
~~~

### T:donohue2001crime:GEN-OTHER:1

来源：donohue2001crime，manifest 年份：2000；所选 run：1。

~~~json
{
  "motif_id": "GEN-OTHER",
  "motif_other_label": "Weak separation of legalization timing and persistent abortion intensity",
  "threat_statement": "Early legalizers have only a three-year head start, while their abortion rates remain higher after nationwide legalization. The early-legalizer comparison therefore cannot cleanly isolate legalization timing from persistent differences in abortion intensity.",
  "mechanism": "The gradual age profile of criminal involvement makes the timing contrast small, and later crime differences combine the head start with higher steady-state exposure. Consequently, this comparison supplies less independent evidence than a distinct timing experiment would.",
  "bias_direction": "unknown",
  "response_type": "acknowledged_not_addressed",
  "response_detail": "The authors explicitly qualify the early-legalizer evidence. They state that the 1982–1997 relative crime decreases—16.2 percent for murder, 30.4 percent for violent crime, and 35.3 percent for property crime—are too large to attribute to the head start alone, and acknowledge overlap with the variation used in the state panels.",
  "response_outcome": "na",
  "severity": "medium",
  "severity_rationale": "The concern limits interpretation and independence of the early-legalizer evidence without directly overturning the abortion-intensity results.",
  "data_requirements": "State legalization dates, abortion rates after legalization, age-specific offending profiles, and state crime series.",
  "evidence": [
    {
      "quote": "Early-legalizing states only have a three-year head start. Thus, it may be difficult to identify an impact on overall crime rates since even in the peak crime ages three cohorts account for less than twenty percent of overall arrests.",
      "page": 21,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Given that the impact of abortion on crime happens only gradually, it is difficult to disentangle the separate impacts of early legalization and higher steady state abortion rates.",
      "page": 22,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Realistically, these crime decreases are too large to be attributed to the three-year head start in the early-legalizing states.",
      "page": 23,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "design": "DID",
  "card_kind": "instance",
  "raised_by": "authors",
  "card_id": "T:donohue2001crime:GEN-OTHER:1",
  "paper_id": "donohue2001crime",
  "agreement": 1.0,
  "layer": "unknown"
}
~~~

### T:autor2013china:SSIV-SHOCKS:5

来源：autor2013china，manifest 年份：2013；所选 run：1。

~~~json
{
  "motif_id": "SSIV-SHOCKS",
  "motif_other_label": null,
  "threat_statement": "US productivity shocks could drive Chinese import growth in both the United States and comparison countries. Weak US productivity in an industry could reduce US sales in both markets and increase their imports from China.",
  "mechanism": "Other-country import growth would then correlate with US supply deterioration that independently reduces US manufacturing employment, compromising attribution to Chinese supply shocks.",
  "bias_direction": "unknown",
  "response_type": "argument_only",
  "response_detail": "The authors cannot rule out this explanation but cite much faster Chinese manufacturing productivity growth: average annual TFP growth of 8.0 percent during 1998–2007, compared with 3.9 percent in the United States.",
  "response_outcome": "na",
  "severity": "medium",
  "severity_rationale": "Comparative productivity evidence supports the interpretation but does not eliminate US productivity shocks as a confound.",
  "data_requirements": "Comparable Chinese and US manufacturing productivity growth estimates.",
  "evidence": [
    {
      "quote": "A second threat to identification is that US—rather than Chinese—productivity shocks may be driving growth in imports from China.",
      "page": 10,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "While we cannot rule out this possibility, evidence suggests that productivity growth in China is likely to be an important driver of China’s export surge.",
      "page": 10,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "design": "SSIV",
  "card_kind": "instance",
  "raised_by": "authors",
  "card_id": "T:autor2013china:SSIV-SHOCKS:5",
  "paper_id": "autor2013china",
  "agreement": 1.0,
  "layer": "identification"
}
~~~

## Failures

当前批次失败请求 0，取消 0。未完成文档：无。所选卡逐篇证据不足 90%：无。
无通过核验引文的卡：T:gentzkow2011newspapers:GEN-OTHER:2；其中保留集 0 张。其原始引文、分数与支持轮次见 T03_unverified_cards.json，不能当作已核验引文使用。
全部原始三轮引文通过 1092/1104；失败 12；唯一规范化精确匹配修正页码 0。详细失败和修正轨迹保留在 T03_threats_audit.json，不把失败证据标为通过。
原始三轮中 11 条、所选卡中 7 条引文含希腊字母或数学运算/不等式符号，未完全遵守纯文字引文规则。文本匹配 verified 不等于格式合规。完整来源、页码与原句见 T03_quote_format_flags.json；未擅自删改原始模型结果。

### 输入截断与排除

- acemoglu2001institutions：乱码页 [1, 2] 已排除。
- donohue2001crime：乱码页 [1, 2] 已排除。
- acemoglu2001institutions：400000/458297 字符；部分输入页 [57]，未输入页 [58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69]。

## Deviations

页码重定位是本轮继续修复中新增的保守元数据修正，依据为唯一、长、连续、规范化精确匹配；原引用页与原失败结果完整保留，原有 ±1 页模糊匹配规则不变。见 T03_page_relocation.md。
PLAN 对同一 motif 内存在多条不同威胁时的频率口径未细化。初稿按母题整体频率会让不同威胁互投，甚至使唯一引文不通过的单轮卡获 2/3。按 reviews/T02_fix_review.md 对语义边界采用合理解释的指示，本轮保守地改为同母题内同一语句簇支持轮数；原母题频率仍完整保留，供审查回退。母题多轮出现但语句仅单轮的 98 张卡均不进入保留集。
订阅限流时补充批处理级 auto 后端选择，未改变用户模型选择器。CLI 忽略温度使 agreement 不是受控温度实验的置信概率。

## Open questions

请审查 GEN-OTHER 标签、comment 与预期母题差异、细分语句稳定性，以及页码修正政策。sidecar.source_year 当前记录 manifest 年份。T04/T05 对原文/应用论文还应联结 DesignCard.year 与 extraction_meta.manifest_year 取较早者；comment 的 manifest 已记录所用 WP/正式版本年。引用页属于来源 PDF，get_card 也应使用 source_paper_id 映射原文件，避免依据目标原文 ID 取错页。

## How to verify

~~~powershell
& '.\.venv\Scripts\python.exe' -m pytest -q
& '.\.venv\Scripts\python.exe' -m p2c threats --dry-run --limit 16
& '.\.venv\Scripts\python.exe' -m p2c threats --limit 16
& '.\.venv\Scripts\python.exe' -m p2c threats-report
~~~

输入和配置不变时，抽取复跑应 48 skipped，usage 不增加，parquet 内容不变。图件使用 ${PAPERPLOTS_PYTHON} 运行 figures/T03_agreement.py。

已在 GATE 停下。未运行 reply critique、扩库抽取、T04 或后续任务。

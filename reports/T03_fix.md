# T03-fix：taxonomy v3 与混合聚合

**两项硬门槛通过，按审查授权进入 T04。**

## Done

已处理 reviews/T03_review.md。审查方文件先提交为 760bc53；未改动 PLAN、taxonomy 和 reviews。42 个母题进入动态枚举与导出 schema；diagnostics 没有旧 ID。
prompt 仅加入通用方法例子，没有加入 S2 论文的具体内容。GEN-OTHER 必须在 mechanism 中另述最近母题及不适用理由；expected_motifs 不进入模型输入。
按母题出现轮数计算 agreement；重复语句簇各成卡，无重复簇时仅保留证据最好的一个。每张保留卡至少有一条核验引文。两个支持度、retained 和 selection_reason 都在 provenance。
低置信度集可有母题 agreement≥2/3 的单轮语句簇，后续构库以实际保留集为准。

## Stats

| 指标 | 修正前 | 修正后 |
|---|---|---|
| 保留卡 | 144 | 155 |
| 低置信度卡 | 111 | 102 |
| 保留 GEN-OTHER 占比 | 21.53% | 3.87% |

此次同时变更 taxonomy、prompt、输入上限和聚合规则，整体前后差异不能单独归因于某一项。历史 ID 未静默改名，原始分布见 T03_fix_before.json。

### 每篇母题与证据

| 来源 | 原保留母题 | 新保留母题 | 保留 | 低置信 | 所选引文通过/总数 |
|---|---|---|---|---|---|
| goodmanbacon2021timing | DID-CONTROL-CHOICE×1; DID-PT-TREND×2; DID-TWFE-STAGGERED×1; GEN-OTHER×2 | ANY-BAD-CONTROLS×1; DID-CONTROL-CHOICE×1; DID-PT-PRETEST×1; DID-PT-TREND×2; DID-TWFE-STAGGERED×3; GEN-OTHER×1 | 9 | 2 | 27/28 |
| roth2023trending | DID-ANTICIPATION×1; DID-BAD-CONTROLS×1; DID-CONTROL-CHOICE×1; DID-ES-CONTAMINATION×1; DID-FUNCTIONAL-FORM×1; DID-INFERENCE×4; DID-PT-PRETEST×2; DID-PT-TREND×2; DID-SELECTION-TIMING×1; DID-SPILLOVER×1; DID-TWFE-STAGGERED×1; GEN-OTHER×2 | ANY-BAD-CONTROLS×1; ANY-DYNAMICS×1; ANY-SPILLOVER×1; DID-ANTICIPATION×1; DID-CONTROL-CHOICE×1; DID-ES-CONTAMINATION×1; DID-FUNCTIONAL-FORM×1; DID-INFERENCE×3; DID-PT-PRETEST×2; DID-PT-TREND×3; DID-SELECTION-TIMING×1; DID-TWFE-STAGGERED×1 | 17 | 7 | 52/53 |
| andrews2019weakiv | GEN-OTHER×3; IV-INFERENCE-LEVERAGE×1; IV-SPECIFICATION-SEARCH×1; IV-WEAK×5 | GEN-OTHER×1; IV-INFERENCE-LEVERAGE×1; IV-SPECIFICATION-SEARCH×1; IV-WEAK×8 | 11 | 5 | 42/42 |
| borusyak2025ssguide | IV-EXCLUSION×1; IV-LATE-INTERPRETATION×1; IV-MANY×1; IV-WEAK×1; SSIV-DYNAMICS×1; SSIV-INCOMPLETE-SHARES×1; SSIV-INFERENCE×1; SSIV-MECHANICAL×1; SSIV-SHARES×1; SSIV-SHOCKS×2 | ANY-SPILLOVER×1; IV-EXCLUSION×1; IV-LATE-INTERPRETATION×1; IV-MANY×1; IV-WEAK×1; SSIV-DYNAMICS×1; SSIV-INCOMPLETE-SHARES×1; SSIV-INFERENCE×1; SSIV-MECHANICAL×1; SSIV-SHARES×1; SSIV-SHOCKS×1 | 11 | 11 | 51/51 |
| stevenson2006divorce | DID-COMPOSITION×1; DID-CONCURRENT×1; DID-CONTROL-CHOICE×1; DID-MEASUREMENT×2; DID-PT-TREND×2 | ANY-DYNAMICS×1; ANY-SAMPLE-SELECTION×2; DID-CONTROL-CHOICE×1; DID-MEASUREMENT×2; DID-PT-TREND×2 | 8 | 4 | 28/28 |
| gentzkow2011newspapers | DID-CONCURRENT×1; DID-CONTROL-CHOICE×1; DID-FUNCTIONAL-FORM×1; DID-INFERENCE×1; DID-MEASUREMENT×2; DID-PT-TREND×2; DID-SELECTION-TIMING×1; DID-SPILLOVER×1 | ANY-DATA-ERROR×1; ANY-SPILLOVER×1; DID-CONCURRENT×1; DID-CONTROL-CHOICE×1; DID-INFERENCE×1; DID-MEASUREMENT×1; DID-PT-TREND×2; DID-SELECTION-TIMING×1 | 9 | 6 | 40/40 |
| angrist1991qob | GEN-OTHER×1; IV-EXCLUSION×3; IV-INDEPENDENCE×1; IV-LATE-INTERPRETATION×1 | ANY-DATA-ERROR×1; IV-EXCLUSION×3; IV-INDEPENDENCE×1; IV-LATE-INTERPRETATION×1 | 6 | 1 | 18/18 |
| dobbie2018bail | GEN-OTHER×3; IV-EXCLUSION×1; IV-INDEPENDENCE×1; IV-LATE-INTERPRETATION×1; IV-MONOTONICITY×1; IV-WEAK×1 | ANY-MISSING-INTERCEPT×1; ANY-SAMPLE-SELECTION×1; GEN-OTHER×1; IV-EXCLUSION×1; IV-INDEPENDENCE×1; IV-MECHANICAL×1; IV-MONOTONICITY×1; IV-WEAK×1 | 8 | 7 | 33/33 |
| autor2013china | GEN-OTHER×4; IV-INFERENCE-LEVERAGE×1; IV-LATE-INTERPRETATION×1; IV-OLS-GAP×1; IV-SPATIAL×1; SSIV-SHARES×2; SSIV-SHOCKS×3 | ANY-MISSING-INTERCEPT×1; ANY-SAMPLE-SELECTION×1; ANY-SPILLOVER×1; GEN-OTHER×1; IV-EXCLUSION×1; IV-INFERENCE-LEVERAGE×2; IV-LATE-INTERPRETATION×1; IV-OLS-GAP×1; SSIV-SHARES×2; SSIV-SHOCKS×3 | 14 | 14 | 58/58 |
| card2001immigrant | GEN-OTHER×7; IV-INDEPENDENCE×1; SSIV-SHARES×1 | ANY-DYNAMICS×1; ANY-MISSING-INTERCEPT×1; ANY-SAMPLE-SELECTION×1; ANY-SPILLOVER×2; GEN-OTHER×1; IV-INDEPENDENCE×1; SSIV-SHARES×1 | 8 | 6 | 34/34 |
| acemoglu2001institutions | GEN-OTHER×1; IV-EXCLUSION×2; IV-INDEPENDENCE×2; IV-INFERENCE-LEVERAGE×2; IV-LATE-INTERPRETATION×1; IV-OLS-GAP×1; IV-WEAK×1 | ANY-BAD-CONTROLS×1; ANY-DATA-ERROR×1; IV-EXCLUSION×2; IV-INDEPENDENCE×1; IV-INFERENCE-LEVERAGE×2; IV-INSTRUMENT-SPEC×1; IV-LATE-INTERPRETATION×1; IV-OLS-GAP×1; IV-WEAK×1 | 11 | 9 | 48/48 |
| albouy2012institutions | GEN-OTHER×1; IV-DATA-ERROR×2; IV-EXCLUSION×1; IV-INDEPENDENCE×2; IV-WEAK×1 | ANY-DATA-ERROR×4; IV-EXCLUSION×1; IV-INDEPENDENCE×1; IV-INFERENCE-LEVERAGE×1; IV-INSTRUMENT-SPEC×2; IV-WEAK×1 | 10 | 9 | 55/55 |
| miguel2004conflict | GEN-OTHER×1; IV-EXCLUSION×4; IV-OLS-GAP×1; IV-WEAK×1 | ANY-DATA-ERROR×2; ANY-DYNAMICS×1; IV-EXCLUSION×3; IV-INDEPENDENCE×1; IV-INFERENCE-LEVERAGE×1; IV-INSTRUMENT-SPEC×1; IV-OLS-GAP×1; IV-WEAK×1 | 11 | 7 | 35/35 |
| ciccone2011conflict | GEN-OTHER×3 | ANY-DYNAMICS×1; IV-INSTRUMENT-SPEC×1 | 2 | 2 | 11/11 |
| donohue2001crime | DID-CONCURRENT×1; DID-CONTROL-CHOICE×1; DID-INFERENCE×1; DID-MEASUREMENT×4; DID-PT-TREND×1; DID-SPILLOVER×2; GEN-OTHER×2 | ANY-BAD-CONTROLS×1; ANY-DYNAMICS×1; ANY-SPILLOVER×2; DID-CONCURRENT×1; DID-CONTINUOUS×1; DID-CONTROL-CHOICE×1; DID-INFERENCE×1; DID-MEASUREMENT×4; DID-PT-TREND×1 | 13 | 10 | 55/55 |
| foote2008crime | DID-CONCURRENT×1; DID-INFERENCE×1; DID-MEASUREMENT×3; DID-PT-TREND×1; GEN-OTHER×1 | ANY-DATA-ERROR×1; DID-CONCURRENT×1; DID-INFERENCE×1; DID-MEASUREMENT×2; DID-PT-TREND×1; GEN-OTHER×1 | 7 | 2 | 25/25 |

证据硬门槛对每篇保留与低置信度所选卡的全部引文统计，详细计数见 T03_fix_stats.json。

### 输入与耗时

threats 上限 500000。AJR 可用正文与附录 458297 字符全部输入，第 58–69 页已纳入，乱码第 1–2 页仍排除。没有字符截断。
本轮首次完整批次墙钟 2970.072 秒，2 并发。请求秒数为三轮之和，跨度包含并行及排队，不能相加作为批次墙钟。

| 来源 | 三轮请求总秒数 | 本篇起止跨度秒 |
|---|---|---|
| goodmanbacon2021timing | 303.93 | 200.151 |
| roth2023trending | 547.103 | 365.403 |
| andrews2019weakiv | 394.29 | 266.222 |
| borusyak2025ssguide | 378.139 | 258.343 |
| stevenson2006divorce | 252.578 | 178.097 |
| gentzkow2011newspapers | 290.461 | 204.774 |
| angrist1991qob | 213.409 | 186.23 |
| dobbie2018bail | 633.402 | 1819.306 |
| autor2013china | 624.627 | 518.183 |
| card2001immigrant | 323.425 | 225.737 |
| acemoglu2001institutions | 358.021 | 239.644 |
| albouy2012institutions | 383.21 | 244.392 |
| miguel2004conflict | 281.591 | 164.054 |
| ciccone2011conflict | 184.182 | 117.014 |
| donohue2001crime | 385.868 | 256.363 |
| foote2008crime | 252.767 | 204.816 |

### 后端与用量

| provider | 尝试 | 成功 | 失败 | input | 其中缓存读取 | output |
|---|---|---|---|---|---|---|
| claude_cli | 4 | 0 | 4 | 0 | 0 | 0 |
| codex_cli | 53 | 48 | 5 | 2322139 | 20992 | 225839 |

所有调用经过 llm.py。CLI 忽略 temperature/max_tokens，配置仍为 0.7/16000。Codex 缓存读取为 input 子集，不重复相加。没有换模型试探，实际模型名与默认选择器区分记录。详见 T03_fix_provider_attempts.json。

两次 Claude 首请求在 300 秒后超时；随后两次无响应重试被中断，用量未知并以 CLICancelled 单独记账。Codex 曾遇到路由发现/请求超时：Autor 在同次网关调用的第 3 次尝试成功，Dobbie 第 3 轮耗尽尝试，在明确观察到后续请求恢复后，用相同模型选择器断点补跑。首次批次明细见 T03_fix_initial_batch.json；中断说明见 T03_fix_provider_interruption.json。逐篇总秒数包含首次失败调用的耗时；未知用量没有当作零 token 事实。

### 母题与语句支持度

| 母题 agreement | 卡数 |
|---|---|
| 1/3 | 14 |
| 2/3 | 26 |
| 3/3 | 217 |

| 语句支持轮数 | 卡数 |
|---|---|
| 1 | 110 |
| 2 | 73 |
| 3 | 74 |

![混合聚合下的母题支持度](../figures/T03_fix_agreement.png)

[SVG](../figures/T03_fix_agreement.svg) · [PDF](../figures/T03_fix_agreement.pdf) · [绘图代码与复现](../figures/T03_fix_agreement.py) · [QA](../figures/T03_fix_agreement_QA.md)

| response_type | 全部 | 保留 |
|---|---|---|
| acknowledged_not_addressed | 24 | 13 |
| alternative_design | 19 | 8 |
| alternative_estimator | 46 | 35 |
| argument_only | 34 | 22 |
| diagnostic_test | 41 | 25 |
| robustness_check | 90 | 49 |
| sensitivity_bound | 3 | 3 |

| severity | 全部 | 保留 |
|---|---|---|
| high | 30 | 16 |
| low | 53 | 27 |
| medium | 174 | 112 |

| layer | 全部 | 保留 |
|---|---|---|
| estimation | 45 | 29 |
| identification | 153 | 89 |
| inference | 42 | 31 |
| unknown | 17 | 6 |

### 全部新的 GEN-OTHER 标签

| 来源 | 卡 ID | 保留 | label | 机制与最近母题不适用理由 |
|---|---|---|---|---|
| andrews2019weakiv | T:andrews2019weakiv:GEN-OTHER:1 | True | Misspecification invalidates weak-IV robust coverage | Instrument invalidity or heterogeneous treatment effects can break the restrictions used to establish size control, so protection against weak identification does not ensure protection against misspecification. The closest applicable motif is IV-WEAK, but this threat concerns failure of the maintained model even for pseudo-true parameters, rather than weak first-stage strength alone. |
| autor2013china | T:autor2013china:GEN-OTHER:1 | True | Incomplete coverage of trade exposure channels | These omitted dimensions can change the scale and interpretation of the trade exposure measure and offset or add to its measured labor-demand effects. The closest motif is IV-EXCLUSION, but the authors discuss the coverage of the treatment measure rather than establish an exclusion violation by the instrument. |
| card2001immigrant | T:card2001immigrant:GEN-OTHER:1 | True | Heterogeneous efficiency units within occupations | Differences in hours, efficiency units, and participation preferences can make raw population shares differ from economically relevant labor supplies. The closest motif is ANY-DATA-ERROR, but the issue is a restrictive labor aggregation assumption rather than an identified construction or coding mistake. |
| dobbie2018bail | T:dobbie2018bail:GEN-OTHER:2 | True | Unobserved informal earnings and consumption limit welfare interpretation | Administrative tax outcomes identify formal-sector changes but do not reveal whether total resources or consumption fall, limiting welfare interpretation of the earnings estimates. The closest applicable motif is ANY-DATA-ERROR, but it does not apply because the authors describe an unobserved economic margin rather than erroneous construction or coding of the observed tax outcomes. |
| foote2008crime | T:donohue2001crime:GEN-OTHER | True | Mechanical denominator coupling and failure to isolate selection | Birth fluctuations unrelated to abortion simultaneously lower the abortion-births ratio and enlarge the cohort generating total arrests, mechanically producing a negative association. Total arrests also fail to measure individual criminal propensity. The closest applicable motif is DID-MEASUREMENT, but this mechanism arises from the relationship between correctly measured counts and a shared birth denominator rather than measurement or coding error. |
| goodmanbacon2021timing | T:goodmanbacon2021timing:GEN-OTHER | True | Generated-outcome uncertainty after pre-trend estimation | Subtracting estimated pre-treatment trends introduces first-stage estimation uncertainty into the transformed outcome, which ordinary second-stage inference does not account for. The closest motif is DID-INFERENCE, but its supplied mechanism concerns serial correlation and few clusters rather than uncertainty from an estimated outcome. |
| andrews2019weakiv | T:andrews2019weakiv:GEN-OTHER:2 | False | Misspecified constant-effect IV model | Misspecification invalidates the model restrictions used to derive robust test distributions. In overidentified weak-IV models, size-control arguments can fail even for pseudo-true 2SLS or GMM coefficients. The closest motif is IV-EXCLUSION, but it does not cover this general misspecification mechanism, which also includes treatment-effect heterogeneity and inference on pseudo-true parameters without a specified exclusion violation. |
| autor2013china | T:autor2013china:GEN-OTHER:2 | False | Nominal wages may misrepresent real earnings effects | Without local price data, nominal wage estimates omit changes in purchasing power and can overstate real earnings losses. The closest motif is ANY-MISSING-INTERCEPT, but this concern concerns unmeasured regional price adjustment rather than common national effects absorbed by time dummies. |
| autor2013china | T:autor2013china:GEN-OTHER:3 | False | Nominal earnings versus local purchasing power | If import competition lowers non-traded goods and services prices alongside nominal wages, purchasing-power losses are smaller than nominal earnings losses. The closest motif is ANY-SPILLOVER, but this concern concerns unmeasured local prices and real-income interpretation rather than transmission across comparison units. |
| autor2013china | T:autor2013china:GEN-OTHER:4 | False | Nominal wages omit local cost-of-living adjustment | Local goods and services prices may fall with nominal wages, cushioning real purchasing power losses. The closest motif is ANY-DATA-ERROR, but it does not apply because the authors describe unavailable price information and an interpretation limitation rather than erroneous data construction. |
| card2001immigrant | T:card2001immigrant:GEN-OTHER:2 | False | Occupation-based skill classification and endogenous occupational choice | Actual occupations can respond to local supply pressure, while using only observed workers fails to measure the potential occupational labor supply of nonworkers. The closest applicable motif is ANY-SAMPLE-SELECTION, but this concern concerns constructing potential skill groups for the entire population rather than selection into observed outcome wages. |
| card2001immigrant | T:card2001immigrant:GEN-OTHER:3 | False | Skill-group definition and substitution restrictions | Endogenous occupational sorting undermines grouping workers by observed jobs, while non-CES substitution means a group's outcomes can depend on other groups' supplies and estimates need not be invariant to the occupations included. The closest motif is ANY-DATA-ERROR, but this concern is about economic aggregation and production restrictions rather than erroneous data construction. |
| card2001immigrant | T:card2001immigrant:GEN-OTHER:4 | False | CES restriction on substitution across occupation groups | Unequal substitution across groups would invalidate invariance of the estimated population-share coefficient to which occupations are included, changing the interpretation of the common substitution elasticity. The closest applicable motif is IV-INSTRUMENT-SPEC, but the restriction concerns the production technology and outcome equation rather than the instrument's functional form or timing. |
| card2001immigrant | T:card2001immigrant:GEN-OTHER:5 | False | Occupation grouping and substitution restrictions | Incorrect group boundaries or substitution restrictions can mismeasure competition and impose an inappropriate relationship between relative supplies and outcomes. The closest motif is ANY-DATA-ERROR, but this concern concerns economic classification and functional-form assumptions rather than a documented coding or data construction error. |
| dobbie2018bail | T:dobbie2018bail:GEN-OTHER:1 | False | Unobserved informal earnings and consumption | Substitution into informal work could make measured formal earnings losses overstate losses in total economic resources. The closest motif is ANY-DATA-ERROR, but it does not apply because the authors describe unmeasured outcomes rather than erroneous construction of observed earnings. |
| dobbie2018bail | T:dobbie2018bail:GEN-OTHER:3 | False | Unobserved informal earnings and consumption | Informal earnings could replace lost formal earnings, making formal-sector outcomes an incomplete measure of defendants' economic welfare. The closest motif is ANY-DATA-ERROR, but it does not apply because the authors describe unobserved outcome domains rather than erroneous construction or coding of observed outcomes. |
| roth2023trending | T:roth2023trending:GEN-OTHER | False | Covariate-adjusted linear regression imposes effect homogeneity | The augmented regression restricts the outcome-change conditional expectation to have the same covariate slope in treated and untreated groups, although covariate-dependent treatment effects imply different slopes. The closest motif is DID-TWFE-STAGGERED, but it does not apply because this failure occurs in the canonical two-period design without staggered adoption or already-treated comparisons. |

### Comment 对照

预期母题仅作审查对照，从未送入抽取 prompt。表中的未抽出是三轮结果观察，不等于证明原文没有该威胁。引用页均为 comment PDF 的物理页。

| pair / comment | 预期 | 保留 | 仅低置信 | 三轮未抽出 |
|---|---|---|---|---|
| institutions / albouy2012institutions | ANY-DATA-ERROR; IV-EXCLUSION; IV-INDEPENDENCE; IV-WEAK | ANY-DATA-ERROR; IV-EXCLUSION; IV-INDEPENDENCE; IV-INFERENCE-LEVERAGE; IV-INSTRUMENT-SPEC; IV-WEAK |  |  |
| rainfall / ciccone2011conflict | ANY-DYNAMICS; IV-INSTRUMENT-SPEC | ANY-DYNAMICS; IV-INSTRUMENT-SPEC | IV-INFERENCE-LEVERAGE |  |
| abortion / foote2008crime | ANY-DATA-ERROR; DID-INFERENCE; DID-MEASUREMENT | ANY-DATA-ERROR; DID-CONCURRENT; DID-INFERENCE; DID-MEASUREMENT; DID-PT-TREND; GEN-OTHER |  |  |

#### institutions：albouy2012institutions

目标原文：acemoglu2001institutions。来源版本与年份见 S2 PDF 元数据及清单 notes。

**IV-INFERENCE-LEVERAGE — 新增（保留）**。同一死亡率观测被多国共同使用，测量误差也共享；这是 v3 扩展后的聚类层级/共享误差推断母题。引文说明评论者质疑常规标准误，不代表本轮重新估计了标准误。

来源 albouy2012institutions，物理第 14 页；对应卡 T:acemoglu2001institutions:IV-INFERENCE-LEVERAGE:3：

> Note that as mortality data are shared by some countries, any measurement error will be shared by those countries, introducing serial correlation into the residuals known as “clustering” (see Moulton, 1990).

来源 albouy2012institutions，物理第 24 页；对应卡 T:acemoglu2001institutions:IV-INFERENCE-LEVERAGE:3：

> All other standard errors and tests adjust for heteroscedasticity and clustering effects, where clusters are defined by countries sharing the same mortality rate.

**IV-INSTRUMENT-SPEC — 新增（保留）**。评论讨论旅途死亡率被遗漏，以及短期疫情、异质观测时期未必代表永久疾病环境；本轮把这些工具的构造和时间口径问题归入新增的 IV-INSTRUMENT-SPEC。它们与已有 ANY-DATA-ERROR 的具体编码/数据赋值错误分开，细分边界仍供审查。

来源 albouy2012institutions，物理第 10 页；对应卡 T:acemoglu2001institutions:IV-INSTRUMENT-SPEC:5：

> Actual permanent differences in mortality may be more collinear with climate, geography, and other variables than AJR’s series, with its transitory noise, would suggest.

来源 albouy2012institutions，物理第 10 页；对应卡 T:acemoglu2001institutions:IV-INSTRUMENT-SPEC:5：

> Another concern is that year-to-year, or even month-to-month, fluctuations in mortality play a large role in AJR’s rates as these are often based on short periods of time.

#### rainfall：ciccone2011conflict

目标原文：miguel2004conflict。来源版本与年份见 S2 PDF 元数据及清单 notes。

**IV-INFERENCE-LEVERAGE — 新增（仅低置信）**。仅低置信度抽出的小样本检验假设问题：评论指出用于比较的检验在二元结果线性概率模型中不满足正态/同方差条件。单轮内容未进入检索。核心的工具函数形式与动态持续性均已进入保留集。

来源 ciccone2011conflict，物理第 5 页；对应卡 T:miguel2004conflict:IV-INFERENCE-LEVERAGE:1：

> The standard errors in parentheses are consistent for arbitrary heteroskedasticity and time-series correlation within each country cluster. The standard errors in square brackets also make a small sample adjustment.

来源 ciccone2011conflict，物理第 5 页；对应卡 T:miguel2004conflict:IV-INFERENCE-LEVERAGE:1：

> The statistical theory behind hypothesis tests using the small sample adjusted standard errors assumes normally distributed and homoske- dastic residuals

#### abortion：foote2008crime

目标原文：donohue2001crime。来源版本与年份见 S2 PDF 元数据及清单 notes。

**DID-CONCURRENT — 新增（保留）**。该额外分类依据评论对其全国年龄×年份替代分析的自述限制：快克可卡因浪潮可能产生年龄特异冲击。它不是评论已证明原始结果由该冲击造成的结论，适用范围需随原句保留。

来源 foote2008crime，物理第 13 页；对应卡 T:donohue2001crime:DID-CONCURRENT:3：

> In column 2 of Table III, we exclude data from the zenith of the crack wave (1985-1992). Contrary to what DL’s theory would imply, the coeﬃcients from age-year regressions become slightly more positive.

来源 foote2008crime，物理第 13 页；对应卡 T:donohue2001crime:DID-CONCURRENT:3：

> If there is some shock that raises criminality for cohorts with relatively high abortion exposures, then the age-year tests will be misleading.

**DID-PT-TREND — 新增（保留）**。评论讨论堕胎率与既有犯罪差异共同决定因素的影响随时间变化，可能使跨州差异犯罪趋势被归因于堕胎。此为对趋势可比性的质疑，不把运行了稳健性检验等同于平行趋势成立。

来源 foote2008crime，物理第 10 页；对应卡 T:donohue2001crime:DID-PT-TREND:3：

> States with high abortion rates in the past would see their crime rates fall the most, because their high abortion rates would proxy for those factors that are losing their signiﬁcance in driving crime.

来源 foote2008crime，物理第 10 页；对应卡 T:donohue2001crime:DID-PT-TREND:3：

> Without some direct control for omitted factors that drive this correlation, entering division-year dummies in these regressions will exacerbate, not solve, the omitted variables problem.

**GEN-OTHER — 新增（保留）**。该卡讨论总逮捕数回归与选择效应目标量之间的区别，以及分母中出生数造成的机械关系。模型说明最接近的母题及不适用理由见全部 GEN-OTHER 清单；本轮保留为 taxonomy 后续审查项，不自行添加或改写母题。

来源 foote2008crime，物理第 6 页；对应卡 T:donohue2001crime:GEN-OTHER：

> Rather than omit the population data, a better choice is to eliminate the attenuation bias by moving the oﬀending variable to the left-hand-side of the regression, transforming the dependent variable from total arrests into arrests per capita.

来源 foote2008crime，物理第 5 页；对应卡 T:donohue2001crime:GEN-OTHER：

> Therefore, arrests and the abortion-births ratio should be negatively related in a total-arrests regression, even if no selection or cohort-size eﬀects exist.


## Samples

### T:borusyak2025ssguide:IV-EXCLUSION

来源 PDF：borusyak2025ssguide

~~~json
{
  "motif_id": "IV-EXCLUSION",
  "motif_other_label": null,
  "threat_statement": "Random assignment of shifts is insufficient if those shifts affect the outcome through channels other than the specified treatment.",
  "mechanism": "A direct outcome effect of a shift enters the structural error and correlates with the instrument. In the labor-supply illustration, subsidies must shift labor demand without directly shifting labor supply.",
  "bias_direction": "ambiguous",
  "response_type": "argument_only",
  "response_detail": "Motivate an idealized shift-level experiment and explain why its shifts affect the outcome only through the treatment. The subsidy illustration argues that subsidies change wages through labor demand without direct labor-supply effects.",
  "response_outcome": "na",
  "severity": "medium",
  "severity_rationale": "The exclusion restriction is essential and supported by a contextual argument rather than an empirical test of direct channels.",
  "data_requirements": "Institutional information about shift assignment and all plausible channels linking shifts to outcomes.",
  "evidence": [
    {
      "quote": "Subsidies can be viewed as only affecting wages by shifting labor demand and do not have direct effects on labor supply.",
      "page": 7,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "In general, exogenous shifts should be as-if randomly assigned and should only affect the outcome through the treatment (an exclusion restriction).",
      "page": 7,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "design": "SSIV",
  "card_kind": "generic",
  "raised_by": "method_paper",
  "card_id": "T:borusyak2025ssguide:IV-EXCLUSION",
  "paper_id": "borusyak2025ssguide",
  "agreement": 0.6666666666666666,
  "layer": "identification"
}
~~~

### T:miguel2004conflict:IV-WEAK:1

来源 PDF：miguel2004conflict

~~~json
{
  "motif_id": "IV-WEAK",
  "motif_other_label": null,
  "threat_statement": "The rainfall instruments are somewhat weak, potentially biasing 2SLS estimates toward OLS.",
  "mechanism": "Limited first-stage explanatory power can make the IV estimates inherit OLS bias; the authors report a first-stage F-statistic of 4.5 in the fixed-effects specification.",
  "bias_direction": "ambiguous",
  "response_type": "robustness_check",
  "response_detail": "The authors explored additional rainfall lags, interactions, levels, and interactions with agriculture and rural population shares. These produced weaker first-stage results, so they retained the parsimonious specification. No weak-instrument-robust inference is reported.",
  "response_outcome": "mixed",
  "severity": "medium",
  "severity_rationale": "The authors explicitly acknowledge weak instruments, and their alternative instrument specifications do not resolve the problem.",
  "data_requirements": "Country-year rainfall, income growth, agricultural GDP shares, rural population shares, and regression controls.",
  "evidence": [
    {
      "quote": "The rainfall instruments are somewhat weak (the F-statistic\nis 4.5 in regression 3), suggesting that the instrumental variable two-\nstage least squares (IV-2SLS) estimates may be somewhat biased toward\nordinary least squares (OLS) estimates",
      "page": 11,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "However, the ﬁrst-stage results in these cases",
      "page": 12,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "design": "IV",
  "card_kind": "instance",
  "raised_by": "authors",
  "card_id": "T:miguel2004conflict:IV-WEAK:1",
  "paper_id": "miguel2004conflict",
  "agreement": 1.0,
  "layer": "inference"
}
~~~

### T:borusyak2025ssguide:ANY-SPILLOVER:2

来源 PDF：borusyak2025ssguide

~~~json
{
  "motif_id": "ANY-SPILLOVER",
  "motif_other_label": null,
  "threat_statement": "Spillovers across industries or locations can make an analysis at the assignment level miss economically relevant effects, while a shift-share exposure design requires the shares to capture the spillover structure correctly.",
  "mechanism": "Workers can move across industries or commute across neighborhoods, transmitting treatment effects beyond directly treated units. Exposure aggregation can accommodate these channels only when the specified shares represent the relevant connections.",
  "bias_direction": "ambiguous",
  "response_type": "alternative_design",
  "response_detail": "Choose an outcome level that incorporates relevant spillovers and use baseline network exposure shares. The public-works illustration weights randomized residential-neighborhood treatment by commuting shares to estimate private-wage impacts, conditional on commuting shares correctly representing spillovers; the study finds large wage effects.",
  "response_outcome": "na",
  "severity": "medium",
  "severity_rationale": "The design explicitly incorporates spillovers, but the correctness of the exposure mapping remains an assumption.",
  "data_requirements": "Baseline commuting or other network links, treatment assignment at the shift level and outcomes at the relevant labor-market level.",
  "evidence": [
    {
      "quote": "While the program is randomized at the level of residential neighborhoods k,\nit may have spillovers on wages in other neighborhoods (labor markets i) because\nworkers can commute.",
      "page": 15,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "With this control,\nand assuming that commuting shares correctly capture the structure of spillovers,\nthe ­shift-share design identifies the causal impact of the program.",
      "page": 15,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "design": "SSIV",
  "card_kind": "generic",
  "raised_by": "method_paper",
  "card_id": "T:borusyak2025ssguide:ANY-SPILLOVER:2",
  "paper_id": "borusyak2025ssguide",
  "agreement": 0.6666666666666666,
  "layer": "identification"
}
~~~

### T:donohue2001crime:DID-PT-TREND:3

来源 PDF：foote2008crime

~~~json
{
  "motif_id": "DID-PT-TREND",
  "motif_other_label": null,
  "threat_statement": "Cross-state abortion-crime estimates may attribute differential crime declines to abortion when persistent state characteristics jointly determined early abortion and crime levels and their influence on crime subsequently changed. Division-year controls do not remove confounding operating within divisions.",
  "mechanism": "If common determinants of high abortion and high initial crime lose influence over time, high-abortion states experience larger crime declines without a causal abortion effect. State fixed effects cannot absorb changing effects of these characteristics, and geographic controls can concentrate identification on more strongly confounded within-division variation.",
  "bias_direction": "downward",
  "response_type": "robustness_check",
  "response_detail": "Pre-1985 average abortion and crime rates are strongly positively correlated; population-weighted R-squared values are .37 for property crime and .62 for violent crime, rising to .60 and .72 within divisions. Adding pre-1985 mean log crime interacted with a linear trend reduces abortion coefficients by 77%, 52%, and 42% for property crime, violent crime, and murder; none remains significant. Results persist when omitting DC or DC, NY, and CA and when using parsimonious geographic trends. The comment emphasizes that this proxy cannot completely eliminate omitted-variable bias.",
  "response_outcome": "failed",
  "severity": "high",
  "severity_rationale": "Plausible controls for differential trends remove significance and substantially reduce estimated effects, while the account offers no complete solution for the original cross-state design.",
  "data_requirements": "State abortion and per capita crime histories for 1970-1984 and the estimation period, geographic classifications, and state population weights.",
  "evidence": [
    {
      "quote": "States with high abortion rates in the past would see their crime rates fall the most, because their high abortion rates would proxy for those factors that are losing their signiﬁcance in driving crime.",
      "page": 10,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Without some direct control for omitted factors that drive this correlation, entering division-year dummies in these regressions will exacerbate, not solve, the omitted variables problem.",
      "page": 10,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "None of the abortion coeﬃcients are statistically signiﬁcant.",
      "page": 12,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "design": "DID",
  "card_kind": "instance",
  "raised_by": "comment",
  "card_id": "T:donohue2001crime:DID-PT-TREND:3",
  "paper_id": "donohue2001crime",
  "agreement": 1.0,
  "layer": "identification"
}
~~~

### T:card2001immigrant:ANY-DYNAMICS

来源 PDF：card2001immigrant

~~~json
{
  "motif_id": "ANY-DYNAMICS",
  "motif_other_label": null,
  "threat_statement": "Five-year migration comparisons may miss delayed native and earlier-immigrant responses, especially because some immigrants arrived near the end of the observation period.",
  "mechanism": "Limited elapsed response time can make observed mobility insensitive to arrivals even if longer-run migration eventually offsets local labor supply changes, restricting the temporal interpretation of the findings.",
  "bias_direction": "unknown",
  "response_type": "acknowledged_not_addressed",
  "response_detail": "The author notes that at least one-fifth of recent immigrants arrived in 1989 or early 1990 and explicitly interprets the evidence as showing a powerful short-run effect on relative labor supplies. No longer-horizon mobility analysis is reported.",
  "response_outcome": "na",
  "severity": "medium",
  "severity_rationale": "The short observation window leaves longer-run offsetting mobility unresolved while supporting a narrower short-run conclusion.",
  "data_requirements": "Longer-run city residence histories and immigrant arrival timing to estimate lagged migration responses.",
  "evidence": [
    {
      "quote": "At least\none-fifth of the recent immigrants measured in the empirical analysis\nentered the United States in 1989 or early 1990, leaving relatively little\ntime for previous residents of a city to respond.",
      "page": 28,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "More generally, the\ncorrelation of 5-year mobility flows of natives and earlier immigrants\nwith 5-year immigrant inflow  rates cannot capture long lags in any\nbehavioral responses.",
      "page": 28,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "design": "SSIV",
  "card_kind": "instance",
  "raised_by": "authors",
  "card_id": "T:card2001immigrant:ANY-DYNAMICS",
  "paper_id": "card2001immigrant",
  "agreement": 1.0,
  "layer": "estimation"
}
~~~

### T:stevenson2006divorce:DID-PT-TREND:2

来源 PDF：stevenson2006divorce

~~~json
{
  "motif_id": "DID-PT-TREND",
  "motif_other_label": null,
  "threat_statement": "The suicide decline could reflect pre-existing state trends rather than unilateral divorce reform.",
  "mechanism": "Differential trends in suicide could be attributed to reform; adding state-specific trends also makes the estimated female suicide response substantially less precise.",
  "bias_direction": "ambiguous",
  "response_type": "diagnostic_test",
  "response_detail": "The authors add reform leads and find them individually and jointly insignificant. State-specific trends reduce the estimated average female suicide effect from -8.3% to -5.4% and make it statistically insignificant; the trend specification cannot reject either the baseline response or no effect.",
  "response_outcome": "mixed",
  "severity": "medium",
  "severity_rationale": "The lead tests support identification, but allowing state-specific trends removes statistical significance.",
  "data_requirements": "State-year suicide rates, reform dates, covariates, and sufficient observations before and after reform.",
  "evidence": [
    {
      "quote": "The leads are included to check if the timing of the decrease in suicide rates corresponds with the change to unilateral divorce.",
      "page": 11,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Firstly, note that the coefficients on the dummies indicating the period prior to the divorce law reform are all close to zero, and in no case are they (individually or jointly) statistically distinguishable from zero.",
      "page": 12,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "For women, the specification including state-specific time trends is not precisely estimated enough to reject either a null that the pattern of coefficients follows that shown in columns 1-3, or a null of no effect.",
      "page": 11,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "design": "DID",
  "card_kind": "instance",
  "raised_by": "authors",
  "card_id": "T:stevenson2006divorce:DID-PT-TREND:2",
  "paper_id": "stevenson2006divorce",
  "agreement": 1.0,
  "layer": "identification"
}
~~~

### T:andrews2019weakiv:IV-WEAK:6

来源 PDF：andrews2019weakiv

~~~json
{
  "motif_id": "IV-WEAK",
  "motif_other_label": null,
  "threat_statement": "Rejecting a zero first stage does not establish that instruments are sufficiently strong for conventional estimation or inference. A universal F-statistic cutoff also fails to distinguish bias criteria from inference criteria.",
  "mechanism": "Conventional inference can fail throughout a neighborhood of nonidentification, not just at a zero first stage. Relevant critical values depend on the chosen distortion criterion and instrument count.",
  "bias_direction": "inference_only",
  "response_type": "diagnostic_test",
  "response_detail": "In homoskedastic models, test the null of weak instruments using Stock-Yogo critical values rather than merely testing a zero first stage. For a 10% relative-bias criterion with 3–30 instruments, 5% critical values range from 9 to 11.52; for a 15% maximal size criterion for nominal 5% t-tests, critical values rise from 8.96 with one instrument to 44.78 with 30. Use Cragg-Donald and the discussed Sanderson-Windmeijer procedures for applicable multiple-endogenous-regressor problems.",
  "response_outcome": "na",
  "severity": "medium",
  "severity_rationale": "A significant first stage or an inappropriate cutoff can falsely reassure researchers about conventional inference, while formal diagnostics address only their stated criteria.",
  "data_requirements": "First-stage regressions, number of instruments and endogenous regressors, covariance estimates, and a specified tolerable bias or test-size distortion.",
  "evidence": [
    {
      "quote": "Hence, we may reject that π = 0 even when conventional inference procedures are unreliable.",
      "page": 11,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "They then develop formal tests for the null hypothesis that the instruments are weak (that is, that π lies in the weak instrument set), where rejection allows one to conclude that the instruments are strong.",
      "page": 11,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "design": "IV",
  "card_kind": "generic",
  "raised_by": "method_paper",
  "card_id": "T:andrews2019weakiv:IV-WEAK:6",
  "paper_id": "andrews2019weakiv",
  "agreement": 1.0,
  "layer": "inference"
}
~~~

### T:borusyak2025ssguide:SSIV-SHOCKS:4

来源 PDF：borusyak2025ssguide

~~~json
{
  "motif_id": "SSIV-SHOCKS",
  "motif_other_label": null,
  "threat_statement": "Observed shifts may correlate with outcome confounders rather than approximate an exogenous shock experiment. Using proxies for ideal shifts creates the same problem if the proxy contains confounding variation.",
  "mechanism": "Identification fails when shifts systematically covary with exposure-weighted outcome unobservables. For example, subsidies concentrated in skill-intensive industries can correlate with immigration-driven labor supply changes in regions specializing in those industries; proxy shifts can likewise contain supply or demand variation unrelated to the intended experiment.",
  "bias_direction": "ambiguous",
  "response_type": "diagnostic_test",
  "response_detail": "Specify an ideal shift-level experiment; control for shift-share aggregates of shift-level confounders using the instrument's exposure shares, and for relevant unit-level confounders. Test balance both directly at the shift level and for the instrument at the unit level, including outcome pre-trends, and check sensitivity to controls. In the China-trade illustration, industry balance tests pass and most regional tests pass, providing partial supporting evidence.",
  "response_outcome": "mixed",
  "severity": "medium",
  "severity_rationale": "Controls and balance tests address observable confounding, but they cannot establish that proxy shifts are free of unobserved confounders.",
  "data_requirements": "Shifts, exposure shares, proposed shift-level and unit-level confounders, predetermined characteristics, and lagged outcomes.",
  "evidence": [
    {
      "quote": "In those cases, the applicability of the exogenous shifts approach depends on whether the gap between the proxy and ideal shift could be contaminated by confounders.",
      "page": 12,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "But when the identifying variation is at the shift level, it is also useful to check balance of shifts directly, with respect to ­shift-level variables that may proxy for unob­servables.",
      "page": 14,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "design": "SSIV",
  "card_kind": "generic",
  "raised_by": "method_paper",
  "card_id": "T:borusyak2025ssguide:SSIV-SHOCKS:4",
  "paper_id": "borusyak2025ssguide",
  "agreement": 1.0,
  "layer": "identification"
}
~~~

### T:goodmanbacon2021timing:DID-PT-TREND:1

来源 PDF：goodmanbacon2021timing

~~~json
{
  "motif_id": "DID-PT-TREND",
  "motif_other_label": null,
  "threat_statement": "Differential untreated outcome trends across timing groups can bias staggered DD. The relevant imbalance depends on how strongly each group acts as a treatment versus a control, rather than simply on treated-versus-untreated or early-versus-late differences.",
  "mechanism": "Under the paper's linear-trend approximation, each group's differential trend enters bias with its total treatment weight minus its total control weight. Early and late groups can be effective controls, so identical positive trends can generate opposite bias depending on timing; aggregate cancellation also does not establish pairwise balance.",
  "bias_direction": "ambiguous",
  "response_type": "diagnostic_test",
  "response_detail": "Recommend a reweighted balance test comparing effective treatment and control groups using absolute treatment-minus-control weights, and analogous pre-treatment trend tests. Plot group covariates and trends to detect offsetting differences. In the illustration, reweighted income differs by $2,285 and the sex-ratio test has p=0.06, while conventional joint tests fail to reject. These findings diagnose imbalance rather than establish outcome-trend validity. Reweighting untreated units by the probability of any treatment cannot repair timing comparisons or guarantee balance within every pair.",
  "response_outcome": "mixed",
  "severity": "medium",
  "severity_rationale": "The proposed test detects relevant imbalance, but counterfactual post-treatment trends remain untestable and the illustration does not eliminate the concern.",
  "data_requirements": "Treatment timing and group sizes to calculate comparison weights, pre-treatment confounders, and repeated pre-treatment outcomes or covariates for trend tests.",
  "evidence": [
    {
      "quote": "The extent to\nwhich a group’s differential trend biases the overall estimate equals the difference between how\nmuch weight it gets when it acts as the treatment group and how much weight it gets when it acts\nas the control group.",
      "page": 5,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Because the\neffective control group can include both the earliest and latest treated units, failing to find a linear\nrelationship between",
      "page": 21,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "The\nreweighed test, on the other hand, does detect a difference in per-capita income of $2,285 between\neffective treatment states—those that implemented unilateral divorce in 1970 or later—and\neffective control states—pre-1964 reform states, non-reform states, and the 1969 states.",
      "page": 24,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "design": "DID",
  "card_kind": "generic",
  "raised_by": "method_paper",
  "card_id": "T:goodmanbacon2021timing:DID-PT-TREND:1",
  "paper_id": "goodmanbacon2021timing",
  "agreement": 1.0,
  "layer": "identification"
}
~~~

### T:donohue2001crime:DID-MEASUREMENT:1

来源 PDF：donohue2001crime

~~~json
{
  "motif_id": "DID-MEASUREMENT",
  "motif_other_label": null,
  "threat_statement": "Arrests may misrepresent criminal activity and its age distribution, and the arrest estimates imply smaller effects than the overall crime estimates.",
  "mechanism": "Group offending and differences in avoiding detection can make arrest counts nonproportional to crimes. This weakens the interpretation of arrest-based cohort tests and creates uncertainty about the magnitude inferred from aggregate crime regressions.",
  "bias_direction": "ambiguous",
  "response_type": "acknowledged_not_addressed",
  "response_detail": "The authors compare crime and arrest estimates and note that the exclusion of cohort-size effects from per-capita arrest models explains only part of the discrepancy. They leave unresolved whether the remaining gap reflects a partly spurious crime relationship, arrest measurement error, or nonproportionality between crime and arrests, while emphasizing the shared qualitative pattern.",
  "response_outcome": "na",
  "severity": "medium",
  "severity_rationale": "The qualitative association is present in both outcomes, but the unexplained discrepancy directly limits confidence in effect magnitude.",
  "data_requirements": "Crime counts, age-specific arrest counts, population denominators, and information linking offenses to offenders and detection probabilities.",
  "evidence": [
    {
      "quote": "Arrest data may not accurately reflect criminal activity for a number of reasons.",
      "page": 31,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "Also, if there are differences across criminals in avoiding detection, arrests will be skewed towards the less proficient criminals.",
      "page": 31,
      "verified": true,
      "origin": "paper_text"
    },
    {
      "quote": "It is important to stress, however, that while the magnitude of the effects differs between the crime and arrest regressions, the basic story with respect to abortion is present in both cases.",
      "page": 33,
      "verified": true,
      "origin": "paper_text"
    }
  ],
  "design": "DID",
  "card_kind": "instance",
  "raised_by": "authors",
  "card_id": "T:donohue2001crime:DID-MEASUREMENT:1",
  "paper_id": "donohue2001crime",
  "agreement": 1.0,
  "layer": "identification"
}
~~~

## Failures

当前批次失败 0，取消 0；未完成 []；逐篇引文不足 90%：[]。
原始三轮证据与失败分数见 T03_threats_audit.json。数学符号引文依审查决定接受，未改写原句。

## Deviations

实施审查指定混合规则；GEN-OTHER 与逐篇引文硬门槛按实际输出核验。

## Open questions

所有新的 GEN-OTHER 及最近母题解释完整列出供审查，本轮不扩展 taxonomy。

## How to verify

运行 python -m pytest -q；python -m p2c threats --limit 16 应全部 skipped，usage 不增加；python -m p2c threats-report 可重建报告。复跑与测试记录见 T03_fix_verification.json。

受保护文件 SHA-256：

~~~json
{
  "docs/PLAN_v1.md": "e9f5001b843df72a3899be37ad99d43079b060ccab439ea65fae2c1524bd1ded",
  "specs/threat_taxonomy_v1.yaml": "57a7a240a5832dcd0e553f398b913d03d99795492f55e9cdde39ed624c7b9ac8",
  "specs/diagnostics_v1.yaml": "0c1d26285367defe694ccab1336c71a238484b0b8c17c8063e018124df4713fb"
}
~~~

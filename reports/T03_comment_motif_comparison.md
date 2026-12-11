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

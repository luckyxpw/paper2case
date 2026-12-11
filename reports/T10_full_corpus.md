# T10 全量抽取与工具证据支持评测


## Done


- 已处理 `reviews/T09_fix_review.md`、`reviews/T10_pre_review.md`；审查方文件单独提交为 `fbbe9ea`。

- 将 s1、s3、s1b 中 PDF 实际存在的行与三个 verified comment pairs 合并；core/optional 均按文件存在性处理。police 组未接入，klick2005terror 未处理。

- 新增常用英文词占比检测：至少 20 个英文 token 时，占比 < 0.10 的页排除；保留数值/公式稀疏页保护。整篇超过一半页面乱码则拒绝整篇，不 OCR、不解码。原始文字和物理页码保留。

- 修复双栏引文误判：模型输入仍使用原文本；核验增加同一 PDF 页的原生阅读顺序，并独立检查每个视图，不拼接视图。参考文献、乱码页、截断页的未见内容不能从备用视图恢复。相似度门槛仍为 90，另加可见文本长度检查，避免短前缀假通过。

- 本轮运行时覆盖为 `codex_cli`，并发 2；持久配置保持 `auto`。已有结果按原 provider 复用；provider 专属 LLM 缓存键未合并。

- 对照 `fbbe9ea`：原有 9 张自建 design、155 张 threats、102 张 lowconf、3 张 critique 的内容均未改写。按 schema 规范化逐卡比较，核对记录见 `T10_summary.json`。

- 逐篇重新核验证据，隔离未完成三次抽取、证据通过率不足 90% 的来源；自建 design 经过合法 JEL 校验。GEN-OTHER 总体门槛为 < 15%。提取结果保留，入库按 admission 文件过滤。

- 重建 DuckDB/BM25/基率；运行四种 retrieval 条件与 Codex e2e，另存 `expanded` 结果，保留 T07 历史文件。Claude e2e：**未测（用户决定）**，不计失败。

- 修复 Windows 常驻 mmap 读取导致的发布失败：数据库与索引写入不可变快照，通过原子清单发布；旧连接继续使用旧快照，新连接读取新快照。未强制关闭 MCP 进程。LLM 缓存的知识库指纹排除快照目录名，索引原样重建不重复触发推理。


## Stats


清单 19 → 62 篇，新增 43；角色分布：`{'method': 32, 'applied': 21, 'original': 3, 'comment': 3, 'reply': 3}`。62 个目标 PDF 与清单对应；额外的 police comment/reply 和 klick 不作为目标处理。papers 统计为清单元数据行数，不代表均可检索；本轮隔离 1 篇来源，见 Failures。

| 项目 | T07/T09 前值 | T10 |
|---|---|---|
| design_cards | 9721 | 9725 |
| threat_cards | 155 | 469 |
| critique_cards | 3 | 3 |
| base_rates_threat | 3779 | 8328 |
| base_rates_method | 465 | 465 |
| papers | 19 | 62 |


### 新增论文


| paper_id | role | 清单 design | 清单年份 |
|---|---|---|---|
| bertrand2004trustdid | method | DID | 2004 |
| dechaisemartin2020twfe | method | DID | 2020 |
| callaway2021multiperiod | method | DID | 2021 |
| sun2021eventstudy | method | DID | 2021 |
| borusyak2024eventstudy | method | DID | 2024 |
| roth2022pretest | method | DID | 2022 |
| rambachan2023paralleltrends | method | DID | 2023 |
| roth2023functionalform | method | DID | 2023 |
| callaway2024continuous | method | DID | 2024 |
| bound1995weakiv | method | IV | 1995 |
| lee2022tf | method | IV | 2022 |
| conley2012plausibly | method | IV | 2012 |
| young2022consistency | method | IV | 2022 |
| blandhol2022tslslate | method | IV | 2022 |
| mellon2024rain | method | IV | 2024 |
| kelly2019persistence | method | IV | 2019 |
| goldsmithpinkham2020bartik | method | SSIV | 2020 |
| borusyak2022shiftshare | method | SSIV | 2022 |
| adao2019shiftshare | method | SSIV | 2019 |
| jaeger2018immigration | method | SSIV | 2018 |
| borusyak2023nonrandom | method | SSIV | 2023 |
| cengiz2019minwage | applied | DID | 2019 |
| bailey2015chc | applied | DID | 2015 |
| hoynes2009foodstamps | applied | DID | 2009 |
| benzarti2019vat | applied | DID | 2019 |
| galiani2005water | applied | DID | 2005 |
| finkelstein2007medicare | applied | DID | 2007 |
| acemoglu2008medicare | applied | DID | 2008 |
| nunn2011potato | applied | DID | 2011 |
| acemoglu2004women | applied | DID | 2004 |
| nunn2008slavetrades | applied | IV | 2008 |
| nunn2014foodaid | applied | IV | 2014 |
| card2009immigration | applied | SSIV | 2009 |
| acemoglu2020robots | applied | SSIV | 2020 |
| topalova2010india | applied | SSIV | 2010 |
| autor2020politics | applied | SSIV | 2020 |
| ashenfelter1985training | method | DID | 1985 |
| besley2000unnatural | method | DID | 2000 |
| heckman1989choosing | method | DID | 1989 |
| staiger1997weak | method | IV | 1997 |
| angrist2001search | method | IV | 2001 |
| moulton1990aggregate | method | DID | 1990 |
| nickell1981dynamic | method | DID | 1981 |


### 调用与墙钟时间


两个抽取阶段的记录墙钟合计 7362.097 秒（122.7 分钟，不含导入/文本预检/重建库）；评测与离线后处理 740.963 秒。审查文档 commit（2026-11-16T17:34:53+08:00）至评测完成（2026-11-16T12:17:32.352092+00:00）共 162.7 分钟，包含实现、预检和测试。并发调用的耗时之和不当作墙钟时间。首次库发布遇到锁文件后按已落盘阶段审计恢复，未把恢复步骤误计为新的抽取调用。

本轮 gateway 事件 148；provider 分布 `{'codex_cli': 148}`；stage 分布 `{'design': 15, 'threats': 130, 'critique': 3}`；错误分布 `{'CLIProcessError': 1}`。

每篇的新 design 耗时、三次 threats 状态及处理耗时见 `T10_paper_timings.json`。复用结果的旧耗时未计为本轮调用；三次请求耗时之和与成功请求首尾时间跨度分别保存，不相互混用。

离线核验升级：`{'wall_seconds': 70.644, 'provider_calls': 0, 'quality_failed_before': ['bound1995weakiv', 'conley2012plausibly', 'mellon2024rain', 'ashenfelter1985training', 'heckman1989choosing', 'moulton1990aggregate'], 'quality_failed_after': [], 'model_input_text_unchanged': True, 'converter_version': 6, 'evidence_verifier_version': 3}`。62 篇的原始模型输入逐篇哈希保持一致；复用已完成的三次原始响应重核验/聚合，未再调用 provider。`threats_native` 保留原始调用审计，重核验后的审计单独保存。

token 记录（只求和有报告的值）：`{'input_tokens': {'sum': 7155785, 'reported_calls': 148}, 'output_tokens': {'sum': 505305, 'reported_calls': 148}, 'cache_read_input_tokens': {'sum': 681856, 'reported_calls': 148}}`。使用订阅登录；不换算成 API 费用。模型选择器为账号默认配置，实际模型若 CLI 未返回则记未报告。

已入库卡片（含本地 CCIE）：

| 卡片表 | provider | 数量 |
|---|---|---|
| design_cards | claude_cli | 9 |
| design_cards | codex_cli | 14 |
| design_cards | external:ccie | 9702 |
| threat_cards | codex_cli | 469 |
| critique_cards | codex_cli | 3 |

保存的自建抽取结果（含隔离来源，lowconf 单列，不代表均入库）：

| 抽取文件 | provider | 数量 |
|---|---|---|
| cards_design_self.parquet | claude_cli | 9 |
| cards_design_self.parquet | codex_cli | 15 |
| cards_threat.parquet | codex_cli | 479 |
| cards_threat_lowconf.parquet | codex_cli | 324 |
| cards_critique.parquet | codex_cli | 3 |


### 年份与设计分布


| 卡片表 | design | 年代起点 | 数量 |
|---|---|---|---|
| design_cards | DID | 1970 | 30 |
| design_cards | DID | 1980 | 224 |
| design_cards | DID | 1990 | 223 |
| design_cards | DID | 2000 | 1573 |
| design_cards | DID | 2010 | 2793 |
| design_cards | DID | 2020 | 1926 |
| design_cards | IV | 1970 | 8 |
| design_cards | IV | 1980 | 67 |
| design_cards | IV | 1990 | 68 |
| design_cards | IV | 2000 | 800 |
| design_cards | IV | 2010 | 1257 |
| design_cards | IV | 2020 | 704 |
| design_cards | SSIV | 2000 | 5 |
| design_cards | SSIV | 2010 | 30 |
| design_cards | SSIV | 2020 | 17 |
| threat_cards | DID | 1980 | 10 |
| threat_cards | DID | 1990 | 1 |
| threat_cards | DID | 2000 | 96 |
| threat_cards | DID | 2010 | 46 |
| threat_cards | DID | 2020 | 79 |
| threat_cards | IV | 1990 | 18 |
| threat_cards | IV | 2000 | 47 |
| threat_cards | IV | 2010 | 38 |
| threat_cards | IV | 2020 | 16 |
| threat_cards | SSIV | 2000 | 17 |
| threat_cards | SSIV | 2010 | 64 |
| threat_cards | SSIV | 2020 | 37 |

精确逐年 available_year 分布与 design/source、threat/kind 分布见 `T10_corpus_audit.json` 的 stats；年代表包含本地 CCIE 轻量 design 卡。


### 评测：主指标为工具证据支持的命中率


分母分别使用固定的 gold union 与 gold primary。e2e 只有台账中 medium/high 预测且母题实际出现在本轮 MCP 返回的威胁卡中才计命中；retrieval 直接以返回的前 10 张威胁卡为工具证据，因此支持命中率与 B-recall@10 一致。失败用例记 0 并留在总分母。未被工具支持的标签作为模型先验/未观测支持，不计主指标。该指标验证母题级工具支持，不声称逐句推理均获证实。

四种 retrieval 条件沿用 T07 固定的 reviewed/automatic QuerySpec，仅改变语料；automatic 使用已存 T07 QuerySpec，不重新消耗额度。每次调用保留原 as_of_year 和 exclude 列表，未放松设计或时间防泄漏过滤。

| retrieval 条件 | T07 union | T10 union | T07 primary | T10 primary |
|---|---|---|---|---|
| reviewed_as_is | 33.3% | 38.9% | 53.3% | 61.7% |
| reviewed_no_motifs | 33.3% | 33.3% | 53.3% | 53.3% |
| automatic_as_is | 33.3% | 50.0% | 53.3% | 76.7% |
| automatic_no_motifs | 33.3% | 33.3% | 53.3% | 53.3% |

| Codex e2e 用例 | T07 支持 union | T10 支持 union | T07 支持 primary | T10 支持 primary | 状态 |
|---|---|---|---|---|---|
| retro-institutions | 50.0% | 66.7% | 60.0% | 80.0% | completed |
| retro-rainfall | 50.0% | 100.0% | 100.0% | 100.0% | completed |
| retro-abortion | 16.7% | 50.0% | 25.0% | 75.0% | completed |

Codex e2e 工具支持宏平均：union 38.9% → 72.2%；primary 61.7% → 85.0%。T07 支持值取其已归档 `evidence_support_v1.json`，未用扩充后的库倒算历史检索。

辅助原指标（原始标签覆盖）Codex union：88.9% → 77.8%；primary：100.0% → 85.0%。不把先验标签覆盖当作工具支持。

输出文件写入归属：`{'native_model': 0, 'adapter': 3, 'not_written': 0}`；底层实际 MCP trace 留在本地 cache，未复制原始 CCIE 返回进 git。

未命中归因见 `eval/failure_attribution_expanded.json`，区分过滤后的语料覆盖不足、检索未召回、已召回但未进入台账、运行时失败。非 gold 标签不自动视为错误；本轮 gold 非穷尽。可用母题上限如下（不是实际检索分数）：

| 用例 | 可用 B 卡 | union 可用上限 | primary 可用上限 |
|---|---|---|---|
| retro-institutions | 23 | 66.7% | 80.0% |
| retro-rainfall | 43 | 100.0% | 100.0% |
| retro-abortion | 16 | 66.7% | 75.0% |


### retro-abortion：2000 年截止下的 DID 证据


B 路可用卡 16，可用母题 `['ANY-BAD-CONTROLS', 'ANY-DYNAMICS', 'DID-COMPOSITION', 'DID-CONTROL-CHOICE', 'DID-INFERENCE', 'DID-MEASUREMENT', 'DID-PT-TREND', 'DID-SELECTION-TIMING', 'GEN-OTHER']`。

| 来源论文 | available_year | 可用 B 卡 |
|---|---|---|
| ashenfelter1985training | 1985 | 3 |
| besley2000unnatural | 2000 | 5 |
| heckman1989choosing | 1989 | 6 |
| moulton1990aggregate | 1990 | 1 |
| nickell1981dynamic | 1981 | 1 |

与 T07 的 B 路 0 张 DID 卡对照；Meyer 1995 仍为未提供可用 PDF，不推断其内容。实际工具命中与可达上限不同，逐例命中见上表和 JSON。


## Samples


固定 seed=42 从最终入库的自建威胁卡抽样；完整卡片见 `T10_samples.json`。

| card_id | 来源 | 母题 | 引用页 | 已验证 |
|---|---|---|---|---|
| T:heckman1989choosing:DID-CONTROL-CHOICE:2 | heckman1989choosing | DID-CONTROL-CHOICE | 3,7,13 | 3 |
| T:adao2019shiftshare:SSIV-SHARES | adao2019shiftshare | SSIV-SHARES | 25,26 | 2 |
| T:acemoglu2001institutions:IV-INFERENCE-LEVERAGE:2 | acemoglu2001institutions | IV-INFERENCE-LEVERAGE | 5,24 | 2 |
| T:nunn2011potato:ANY-SAMPLE-SELECTION:1 | nunn2011potato | ANY-SAMPLE-SELECTION | 27,27,27 | 3 |
| T:bertrand2004trustdid:DID-INFERENCE:5 | bertrand2004trustdid | DID-INFERENCE | 10,11,11 | 3 |


## Failures


首次发布在替换旧索引目录时遇到 WinError 5，原始抽取审计均已落盘。改为不可变快照后继续离线重核验、重建和评测，没有重跑已完成的模型调用。现有长连接仍使用旧内存快照；重开 MCP/客户端会话后读取本轮新库。

缺失 PDF（不下载付费墙内容，不猜内容）：

| paper_id | 草稿来源 |
|---|---|
| imbens1994late | s1_method_papers_draft.csv |
| santanna2020drdid | s1_method_papers_draft.csv |
| conley2011fewpolicy | s1_method_papers_draft.csv |
| arkhangelsky2021sdid | s1_method_papers_draft.csv |
| butts2023spillover | s1_method_papers_draft.csv |
| brodeur2020methods | s1_method_papers_draft.csv |
| jiang2017ivtruth | s1_method_papers_draft.csv |
| frandsen2023judges | s1_method_papers_draft.csv |
| dobkin2018hospital | s3_applied_seed_draft.csv |
| lovenheim2019bargaining | s3_applied_seed_draft.csv |
| duflo2001inpres | s3_applied_seed_draft.csv |
| angrist1998kids | s3_applied_seed_draft.csv |
| maestas2013disability | s3_applied_seed_draft.csv |
| kovak2013trade | s3_applied_seed_draft.csv |
| dixcarneiro2017trade | s3_applied_seed_draft.csv |
| meyer1995natural | s1b_classic_methods_draft.csv |

审查方隔离的 9 个文件：错误论文 dixcarneiro2017trade、dobkin2018hospital、kovak2013trade、lovenheim2019bargaining；仅附录 maestas2013disability；扫描件 angrist1998kids、imbens1994late、meyer1995natural；移位乱码 duflo2001inpres。本轮未读取 pdfs_unusable。

文本规则标记的排除页面（启发式标记不等于已人工确认页面乱码）：

| paper_id | 排除页面 |
|---|---|
| angrist1991qob | [24, 29] |
| dobbie2018bail | [53] |
| acemoglu2001institutions | [1, 2, 67, 68, 69] |
| acemoglu2012institutions | [23] |
| donohue2001crime | [1, 2] |
| blandhol2022tslslate | [51] |
| adao2019shiftshare | [46] |
| acemoglu2008medicare | [61, 62] |
| nunn2011potato | [30, 32] |
| acemoglu2004women | [65, 66, 67, 68] |
| nunn2008slavetrades | [11, 15, 35] |
| card2009immigration | [45] |

局部空文本/图像页（并非整篇扫描件；保留其他可读页，不 OCR）：

| paper_id | 空文本页 | 疑似扫描页 |
|---|---|---|
| albouy2012institutions | [] | [28, 55] |
| donohue2001crime | [50, 64, 65, 66] | [64, 65, 66] |
| galiani2005water | [] | [11, 29, 33] |
| topalova2010india | [1] | [1] |

文本失败：`[]`。

未完成 threats 来源：`[]`；design 失败：`[]`；延期：`[]`。订阅限额：`False`。每次最多重试 2 次，限流退避后停发队列；未回退 Claude。

输入截断：design `['acemoglu2001institutions', 'acemoglu2020robots', 'cengiz2019minwage', 'dobbie2018bail']`；threats `['adao2019shiftshare', 'cengiz2019minwage', 'acemoglu2020robots']`。截断边界记录在阶段审计，未扩大字符上限重抽。

| 隔离论文 | 原因 |
|---|---|
| acemoglu2004women | design_conflicts_with_manifest, threat_design_conflicts_with_source_design |

acemoglu2004women：草稿 design=DID；设计卡按 PDF 的二战动员率工具变量与 2SLS 主设定提取为 IV。本轮不改人工清单，整篇隔离；其按草稿 DID facet 生成的 threats 不进入检索或基率。该冲突在批次已经准备完输入后识别，保留抽取记录供审查，不通过手改卡片伪装成 IV 抽取。

GEN-OTHER 保留占比：24/469=5.1%。


## Deviations


- 按 T10_pre_review 的用户决定，仅 Codex 抽取和 e2e；Claude 未测不算失败。已有 design 来源 Claude，已有 threats/critique 来源 Codex，按卡片来源单独统计。

- 页面英文 token 少于 20 时只应用原符号乱码检查，避免将稀疏数值或公式页误判为移位编码。阈值及适用条件均记录在文本质量元数据。

- 首轮核验发现 Bound 1995、Conley 2012、Mellon 2024 的双栏页被跨栏交织。已渲染原页确认，原生文本顺序中的引文可以准确核对；修复的是核验读取顺序，未降低门槛或重新抽取。评测变化同时包含扩库和该文本核验修复，不能全归因于排序或模型变化。

- 视图一致性比较仅忽略空白和不可打印控制码，原始文本与字体控制码均保留，不解码字符。备用视图独立剔除参考文献，并限制为原输入可见字符的子集；截断页不使用备用视图。

- retrieval 使用冻结 QuerySpec；e2e 与 T07 跨版本比较还包含 T09 的 Skill 和工具目录更新。因此前后分数是描述性对照，不能视为语料扩充的单独因果效应。

- T10 无 GATE。本轮阶段审计中的历史 pilot 标签不构成门禁；仅执行 T10，结束后停止。

- 不修改规格；保护文件 SHA-256 如下。

| 文件 | SHA-256 |
|---|---|
| docs/PLAN_v1.md | e9f5001b843df72a3899be37ad99d43079b060ccab439ea65fae2c1524bd1ded |
| specs/threat_taxonomy_v1.yaml | 57a7a240a5832dcd0e553f398b913d03d99795492f55e9cdde39ed624c7b9ac8 |
| specs/diagnostics_v1.yaml | 7af4b92402d2b16f307080b6f07fbfb60db3b1f50ecb3c67e02e9c9e0507b8b6 |


## Open questions


请审查方确认 acemoglu2004women 的主设计归类；如改为 IV，更新主清单与草稿后需用 IV facet 重新抽取该篇 threats。缺失或隔离的 PDF 待用户补齐后可再次增量运行；未完成/隔离来源列于 Failures。不在本轮补 OCR、扩充威胁分类或修改评测案例。T09-fix 已审查的 v2 限制维持原记录。


## How to verify


```powershell
.\.venv\Scripts\python.exe -X utf8 -m pytest -q
.\.venv\Scripts\python.exe -X utf8 -m p2c corpus --provider codex_cli --dry-run
.\.venv\Scripts\python.exe -X utf8 -m p2c kb build --dry-run
.\.venv\Scripts\python.exe -X utf8 -m p2c kb stats
.\.venv\Scripts\python.exe -X utf8 -m p2c eval --mode retrieval --phase expanded
.\.venv\Scripts\python.exe -X utf8 -m p2c eval --mode e2e --runtime codex --phase expanded --dry-run
```

测试：`425 passed in 136.57s (0:02:16)`，exit code=0。保护文件哈希未改变：True。

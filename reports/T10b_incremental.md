# T10b 增量运行


## Done


- 已处理 `reviews/T10_review.md`，包括 2026-11-18 三批核验补充。审查文件及 s3 草稿先独立提交 `638a54b`。本任务指令以该审查文件的 T10b 段为准。

- 只读取核验通过的 pdfs/ 文件：补入 10 篇，并接入原已存在的 McCrary comment 和 Levitt reply。主清单 62 → 74；不读或删除 pdfs_ocr/、pdfs_unusable/，不处理 klick2005terror。

- acemoglu2004women 主清单改为 IV；重新运行 design 与三轮 IV facet threats。旧 DID facet 响应、卡片和 provenance 已归档至本地 cache/T10b/archive/acemoglu2004women/；另有标准 checkpoint 备份，不进入新库。

- 其余已完成论文按断点复用。保留 T10 expanded 结果；新评测另存 incremental。provider 运行时固定 codex_cli，持久配置仍为 auto；Claude e2e 未测（用户决定）。

- 新增 retro-police 草稿、别名审计及 comment gold 核对。原文只用物理页 2–4 的摘要/引言，在 I. The Data 前停止；初次过宽截取草稿已弃用，仅用一次额外 plan 调用重新生成，未重抽论文。

- 修复评测按用例断点复用：新增已审用例不丢弃原三例已完成的 native 结果，保留实际耗时，避免重复进入运行时。README 已明确重建后需重开客户端会话。


## Stats


| 项目 | T10 | T10b |
|---|---|---|
| design_cards | 9725 | 9732 |
| threat_cards | 469 | 582 |
| critique_cards | 3 | 4 |
| base_rates_threat | 8328 | 9856 |
| base_rates_method | 465 | 465 |
| papers | 62 | 74 |

原有结果逐卡核对（排除按指令重抽的 women）：`{'cards_design_self.parquet': {'unchanged_cards': 23, 'changed': []}, 'cards_threat.parquet': {'unchanged_cards': 469, 'changed': []}, 'cards_threat_lowconf.parquet': {'unchanged_cards': 313, 'changed': []}, 'cards_critique.parquet': {'unchanged_cards': 3, 'changed': []}}`。本轮全部 gateway 尝试 `{'codex_cli': 54}`；stage `{'design': 12, 'threats': 36, 'critique': 6}`；错误 `{}`。没有回退 Claude。

police 抽取阶段墙钟 404.041 秒；其余增量批次 2249.232 秒。审查文件 commit（2026-11-18T12:09:30+08:00）至本报告共 99.4 分钟，包含实现、测试、生成用例及等待核对。各运行时实测耗时见评测 JSON，不把并发请求耗时之和当墙钟。

| 抽取文件 | provider | 卡片数 |
|---|---|---|
| cards_design_self.parquet | claude_cli | 9 |
| cards_design_self.parquet | codex_cli | 23 |
| cards_threat.parquet | codex_cli | 582 |
| cards_critique.parquet | codex_cli | 4 |


### OCR 两篇：门槛仍为 90


| paper_id | 阶段 | 通过/总数 | 通过率 |
|---|---|---|---|
| meyer1995natural | threats | 49/49 | 100.0% |
| levitt1997police | design | 10/10 | 100.0% |
| levitt1997police | threats | 33/33 | 100.0% |

Meyer 为用户 OCR 的 NBER Technical WP 170（1994 年 12 月），主清单年份仍为 1995。Lovenheim 为 NBER WP 24782（2018 年 7 月），主清单原 venue/year 保留；design 卡可按 PDF 提取实际版本，available_year 仍按既定规则计算。未放宽 OCR 引文阈值，未做字符解码。


### 与 T10 同三例对照


| retrieval 条件 | T10 union | T10b union | T10 primary | T10b primary |
|---|---|---|---|---|
| reviewed_as_is | 38.9% | 44.4% | 61.7% | 61.7% |
| reviewed_no_motifs | 33.3% | 16.7% | 53.3% | 20.0% |
| automatic_as_is | 50.0% | 33.3% | 76.7% | 43.3% |
| automatic_no_motifs | 33.3% | 16.7% | 53.3% | 20.0% |

| Codex e2e 主指标 | T10 同三例 | T10b 同三例 |
|---|---|---|
| 工具支持 union | 72.2% | 77.8% |
| 工具支持 primary | 85.0% | 85.0% |

| 辅助原指标 | T10 同三例 | T10b 同三例 |
|---|---|---|
| union | 77.8% | 83.3% |
| primary | 85.0% | 91.7% |

工具支持只在母题层面计命中，不等于逐句论证被证实。沿用 T10 固定 automatic QuerySpec 比较原三例；未改检索权重、时间和排除规则。四例总体与原三例单独报告，不把组成变化当作性能提升。分数均为小样本描述性对照。


### 新增 retro-police


as_of_year=1996，排除原文/comment/reply 三个 paper_id；本地 CCIE metadata、轻量卡和全 graph 核查未找到同文别名。具体审计见 T10b_police_alias_audit.json。

审查方 2026-11-18 调整：primary gold 仅包含 comment 的主要论点 ANY-DATA-ERROR、IV-WEAK。IV-INFERENCE-LEVERAGE 来自 McCrary 物理第 6 页脚注 14 的 Moulton effect（显著性约高估 10%），属于次要论点，仅保留在 union；三项均有 comment 原文支持，没有从 reply 添加 gold。

| case | 状态 | 工具支持 union | 工具支持 primary |
|---|---|---|---|
| retro-police | completed | 66.7% | 100.0% |

| 四例总体 | 工具支持 union | 工具支持 primary |
|---|---|---|
| T10b | 75.0% | 88.8% |


## T10b-fix：离线重算与审查处理

已处理 `reviews/T10b_review.md`（审查文件先独立提交 `6a36928`）。只读取已保存的检索前10、实际 e2e 台账及原工具返回；没有调用模型，没有启动 Codex/Claude 运行时。原查询、排名、台账预测、请求哈希、运行耗时和工具证据均保持不变。只调整 primary gold、重算评分及对应用例指纹，避免未来把纯标签调整误作需要重跑模型的输入变化。

以下为相同四例总体修改前后的工具证据支持命中率；police 的 union 保留三项不变。primary 分数上升来自审查后的分母调整，不表示模型或检索取得新进展。

| 模式 | 条件 | gold | 修改前 | 修改后 |
|---|---|---|---|---|
| retrieval | reviewed_as_is | union | 41.7% | 41.7% |
| retrieval | reviewed_as_is | primary | 54.6% | 58.8% |
| retrieval | reviewed_no_motifs | union | 20.8% | 20.8% |
| retrieval | reviewed_no_motifs | primary | 23.3% | 27.5% |
| retrieval | automatic_as_is | union | 41.7% | 41.7% |
| retrieval | automatic_as_is | primary | 49.2% | 57.5% |
| retrieval | automatic_no_motifs | union | 20.8% | 20.8% |
| retrieval | automatic_no_motifs | primary | 23.3% | 27.5% |
| e2e | e2e | union | 75.0% | 75.0% |
| e2e | e2e | primary | 80.4% | 88.8% |

police 原始台账标签覆盖率在 union 和 primary 上均为 100%，重算后不变；四例原始标签覆盖宏平均仍为 union 87.5%、primary 93.8%。

### 检索分数下降归因

下降集中在 retro-rainfall 的 reviewed_no_motifs、automatic_as_is、automatic_no_motifs 条件。其唯一 primary 为 IV-INSTRUMENT-SPEC：T10 的 `T:acemoglu2001institutions:IV-INSTRUMENT-SPEC:1` 在前10，T10b 已不在前10。新增 women、police instance 卡及同一论文同一母题的重复卡占据名额，IV-EXCLUSION、IV-INDEPENDENCE、IV-WEAK 的多个卡挤出该母题。

rainfall primary 从 100% 降至 0%，对三例宏平均贡献 -33.3 个百分点：automatic_as_is primary 76.7%→43.3%，两种 no_motifs primary 53.3%→20.0%。reviewed_as_is 的 rainfall 仍命中。其他两例的 primary 命中数未下降；准确到母题集合，automatic_no_motifs 的 institutions 是 IV-INDEPENDENCE 换为 IV-WEAK（数目相同），reviewed_as_is 的 abortion 则新增 DID-CONCURRENT 的 union 命中。逐例列表见下，不将这些小差异错误地概括为集合完全相同。

这是前10被同母题重复卡挤占造成的排名截断，不是检索器不可用、索引丢卡或过滤失效。e2e 会多次调用工具，不局限于这一组前10；同三例 e2e primary 85.0%→85.0%，未受到该截断影响。本轮不改任何排序、配额或去重规则。

### v2 backlog（本轮不实施）

B 路前 k 母题多样性：考虑每篇每母题最多一张，或用 MMR 去重。当前仅四例，按这些分数改排序有过拟合风险。不传 motifs 时 retro-abortion 仍返回 0 张卡，2000 年以前仅有 generic DID 卡，符合既定设计。

#### retro-institutions


**reviewed_as_is**

| 排名 | T10 前10 | T10b 前10 |
|---|---|---|
| 1 | T:angrist1991qob:ANY-DATA-ERROR:2 | T:angrist1991qob:ANY-DATA-ERROR:2 |
| 2 | T:angrist1991qob:IV-EXCLUSION:1 | T:angrist1991qob:IV-EXCLUSION:1 |
| 3 | T:angrist1991qob:IV-EXCLUSION:2 | T:angrist1991qob:IV-EXCLUSION:2 |
| 4 | T:angrist1991qob:IV-EXCLUSION:3 | T:angrist1991qob:IV-EXCLUSION:3 |
| 5 | T:angrist1991qob:IV-INDEPENDENCE | T:angrist1991qob:IV-INDEPENDENCE |
| 6 | T:bound1995weakiv:IV-EXCLUSION:2 | T:angrist1998kids:ANY-DATA-ERROR:1 |
| 7 | T:bound1995weakiv:IV-INDEPENDENCE:1 | T:angrist1998kids:ANY-DATA-ERROR:3 |
| 8 | T:staiger1997weak:IV-EXCLUSION | T:angrist1998kids:IV-EXCLUSION:1 |
| 9 | T:angrist1991qob:IV-LATE-INTERPRETATION | T:bound1995weakiv:IV-EXCLUSION:2 |
| 10 | — | T:bound1995weakiv:IV-INDEPENDENCE:1 |
退出前10：`T:staiger1997weak:IV-EXCLUSION, T:angrist1991qob:IV-LATE-INTERPRETATION`；进入前10：`T:angrist1998kids:ANY-DATA-ERROR:1, T:angrist1998kids:ANY-DATA-ERROR:3, T:angrist1998kids:IV-EXCLUSION:1`。
primary 命中：`ANY-DATA-ERROR, IV-EXCLUSION, IV-INDEPENDENCE` → `ANY-DATA-ERROR, IV-EXCLUSION, IV-INDEPENDENCE`。

**reviewed_no_motifs**

| 排名 | T10 前10 | T10b 前10 |
|---|---|---|
| 1 | T:angrist1991qob:ANY-DATA-ERROR:2 | T:angrist1991qob:ANY-DATA-ERROR:2 |
| 2 | T:angrist1991qob:IV-EXCLUSION:1 | T:angrist1991qob:IV-EXCLUSION:1 |
| 3 | T:angrist1991qob:IV-EXCLUSION:2 | T:angrist1991qob:IV-EXCLUSION:2 |
| 4 | T:angrist1991qob:IV-EXCLUSION:3 | T:angrist1991qob:IV-EXCLUSION:3 |
| 5 | T:angrist1991qob:IV-INDEPENDENCE | T:angrist1991qob:IV-INDEPENDENCE |
| 6 | T:angrist1991qob:IV-LATE-INTERPRETATION | T:angrist1991qob:IV-LATE-INTERPRETATION |
| 7 | — | T:angrist1998kids:ANY-BAD-CONTROLS |
| 8 | — | T:angrist1998kids:ANY-DATA-ERROR:1 |
| 9 | — | T:angrist1998kids:ANY-DATA-ERROR:3 |
| 10 | — | T:angrist1998kids:ANY-DYNAMICS:1 |
退出前10：``；进入前10：`T:angrist1998kids:ANY-BAD-CONTROLS, T:angrist1998kids:ANY-DATA-ERROR:1, T:angrist1998kids:ANY-DATA-ERROR:3, T:angrist1998kids:ANY-DYNAMICS:1`。
primary 命中：`ANY-DATA-ERROR, IV-EXCLUSION, IV-INDEPENDENCE` → `ANY-DATA-ERROR, IV-EXCLUSION, IV-INDEPENDENCE`。

**automatic_as_is**

| 排名 | T10 前10 | T10b 前10 |
|---|---|---|
| 1 | T:staiger1997weak:IV-WEAK:4 | T:staiger1997weak:IV-WEAK:4 |
| 2 | T:bound1995weakiv:IV-INDEPENDENCE:1 | T:bound1995weakiv:IV-INDEPENDENCE:1 |
| 3 | T:besley2000unnatural:ANY-BAD-CONTROLS | T:levitt1997police:ANY-BAD-CONTROLS |
| 4 | T:angrist1991qob:IV-EXCLUSION:2 | T:angrist1998kids:IV-EXCLUSION:1 |
| 5 | T:bound1995weakiv:IV-EXCLUSION:2 | T:levitt1997police:IV-WEAK:1 |
| 6 | T:angrist1991qob:IV-INDEPENDENCE | T:angrist1998kids:ANY-DATA-ERROR:1 |
| 7 | T:angrist1991qob:ANY-DATA-ERROR:2 | T:angrist1991qob:IV-EXCLUSION:2 |
| 8 | T:angrist1991qob:IV-EXCLUSION:1 | T:levitt1997police:IV-EXCLUSION |
| 9 | T:angrist1991qob:IV-EXCLUSION:3 | T:angrist1991qob:IV-INDEPENDENCE |
| 10 | T:angrist1991qob:IV-LATE-INTERPRETATION | T:angrist1998kids:IV-INDEPENDENCE:2 |
退出前10：`T:besley2000unnatural:ANY-BAD-CONTROLS, T:bound1995weakiv:IV-EXCLUSION:2, T:angrist1991qob:ANY-DATA-ERROR:2, T:angrist1991qob:IV-EXCLUSION:1, T:angrist1991qob:IV-EXCLUSION:3, T:angrist1991qob:IV-LATE-INTERPRETATION`；进入前10：`T:levitt1997police:ANY-BAD-CONTROLS, T:angrist1998kids:IV-EXCLUSION:1, T:levitt1997police:IV-WEAK:1, T:angrist1998kids:ANY-DATA-ERROR:1, T:levitt1997police:IV-EXCLUSION, T:angrist1998kids:IV-INDEPENDENCE:2`。
primary 命中：`ANY-DATA-ERROR, IV-EXCLUSION, IV-INDEPENDENCE, IV-WEAK` → `ANY-DATA-ERROR, IV-EXCLUSION, IV-INDEPENDENCE, IV-WEAK`。

**automatic_no_motifs**

| 排名 | T10 前10 | T10b 前10 |
|---|---|---|
| 1 | T:angrist1991qob:IV-EXCLUSION:2 | T:levitt1997police:ANY-BAD-CONTROLS |
| 2 | T:angrist1991qob:IV-INDEPENDENCE | T:angrist1998kids:IV-EXCLUSION:1 |
| 3 | T:angrist1991qob:ANY-DATA-ERROR:2 | T:levitt1997police:IV-WEAK:1 |
| 4 | T:angrist1991qob:IV-EXCLUSION:1 | T:angrist1998kids:ANY-SAMPLE-SELECTION:3 |
| 5 | T:angrist1991qob:IV-EXCLUSION:3 | T:angrist1998kids:ANY-DATA-ERROR:1 |
| 6 | T:angrist1991qob:IV-LATE-INTERPRETATION | T:levitt1997police:GEN-OTHER:1 |
| 7 | — | T:angrist1998kids:IV-LATE-INTERPRETATION |
| 8 | — | T:angrist1991qob:IV-EXCLUSION:2 |
| 9 | — | T:levitt1997police:IV-EXCLUSION |
| 10 | — | T:angrist1998kids:ANY-DYNAMICS:1 |
退出前10：`T:angrist1991qob:IV-INDEPENDENCE, T:angrist1991qob:ANY-DATA-ERROR:2, T:angrist1991qob:IV-EXCLUSION:1, T:angrist1991qob:IV-EXCLUSION:3, T:angrist1991qob:IV-LATE-INTERPRETATION`；进入前10：`T:levitt1997police:ANY-BAD-CONTROLS, T:angrist1998kids:IV-EXCLUSION:1, T:levitt1997police:IV-WEAK:1, T:angrist1998kids:ANY-SAMPLE-SELECTION:3, T:angrist1998kids:ANY-DATA-ERROR:1, T:levitt1997police:GEN-OTHER:1, T:angrist1998kids:IV-LATE-INTERPRETATION, T:levitt1997police:IV-EXCLUSION, T:angrist1998kids:ANY-DYNAMICS:1`。
primary 命中：`ANY-DATA-ERROR, IV-EXCLUSION, IV-INDEPENDENCE` → `ANY-DATA-ERROR, IV-EXCLUSION, IV-WEAK`。

#### retro-rainfall


**reviewed_as_is**

| 排名 | T10 前10 | T10b 前10 |
|---|---|---|
| 1 | T:angrist2001search:IV-EXCLUSION:2 | T:angrist2001search:IV-EXCLUSION:2 |
| 2 | T:acemoglu2001institutions:IV-EXCLUSION:2 | T:acemoglu2001institutions:IV-EXCLUSION:2 |
| 3 | T:acemoglu2001institutions:IV-EXCLUSION:3 | T:acemoglu2001institutions:IV-EXCLUSION:3 |
| 4 | T:staiger1997weak:IV-EXCLUSION | T:levitt1997police:IV-EXCLUSION |
| 5 | T:angrist1991qob:IV-EXCLUSION:2 | T:acemoglu2004women:IV-EXCLUSION |
| 6 | T:angrist1991qob:IV-EXCLUSION:3 | T:imbens1994late:IV-EXCLUSION |
| 7 | T:acemoglu2001institutions:IV-INSTRUMENT-SPEC:1 | T:angrist1991qob:IV-EXCLUSION:2 |
| 8 | T:angrist1991qob:IV-EXCLUSION:1 | T:angrist1991qob:IV-EXCLUSION:3 |
| 9 | T:acemoglu2001institutions:IV-INFERENCE-LEVERAGE:2 | T:acemoglu2001institutions:IV-INSTRUMENT-SPEC:1 |
| 10 | T:acemoglu2001institutions:IV-INDEPENDENCE:2 | T:angrist1998kids:IV-EXCLUSION:1 |
退出前10：`T:staiger1997weak:IV-EXCLUSION, T:angrist1991qob:IV-EXCLUSION:1, T:acemoglu2001institutions:IV-INFERENCE-LEVERAGE:2, T:acemoglu2001institutions:IV-INDEPENDENCE:2`；进入前10：`T:levitt1997police:IV-EXCLUSION, T:acemoglu2004women:IV-EXCLUSION, T:imbens1994late:IV-EXCLUSION, T:angrist1998kids:IV-EXCLUSION:1`。
primary 命中：`IV-INSTRUMENT-SPEC` → `IV-INSTRUMENT-SPEC`。

**reviewed_no_motifs**

| 排名 | T10 前10 | T10b 前10 |
|---|---|---|
| 1 | T:acemoglu2001institutions:IV-INFERENCE-LEVERAGE:2 | T:acemoglu2001institutions:IV-INFERENCE-LEVERAGE:2 |
| 2 | T:acemoglu2001institutions:IV-INDEPENDENCE:2 | T:acemoglu2001institutions:IV-INDEPENDENCE:2 |
| 3 | T:acemoglu2001institutions:IV-WEAK:1 | T:acemoglu2001institutions:IV-WEAK:1 |
| 4 | T:acemoglu2001institutions:IV-EXCLUSION:2 | T:acemoglu2004women:IV-INDEPENDENCE:3 |
| 5 | T:acemoglu2001institutions:IV-EXCLUSION:3 | T:acemoglu2001institutions:IV-EXCLUSION:2 |
| 6 | T:angrist1991qob:IV-INDEPENDENCE | T:acemoglu2004women:IV-INDEPENDENCE:4 |
| 7 | T:angrist1991qob:IV-EXCLUSION:2 | T:acemoglu2001institutions:IV-EXCLUSION:3 |
| 8 | T:angrist1991qob:IV-EXCLUSION:3 | T:levitt1997police:IV-EXCLUSION |
| 9 | T:acemoglu2001institutions:IV-INSTRUMENT-SPEC:1 | T:acemoglu2004women:IV-EXCLUSION |
| 10 | T:angrist1991qob:IV-EXCLUSION:1 | T:levitt1997police:IV-WEAK:2 |
退出前10：`T:angrist1991qob:IV-INDEPENDENCE, T:angrist1991qob:IV-EXCLUSION:2, T:angrist1991qob:IV-EXCLUSION:3, T:acemoglu2001institutions:IV-INSTRUMENT-SPEC:1, T:angrist1991qob:IV-EXCLUSION:1`；进入前10：`T:acemoglu2004women:IV-INDEPENDENCE:3, T:acemoglu2004women:IV-INDEPENDENCE:4, T:levitt1997police:IV-EXCLUSION, T:acemoglu2004women:IV-EXCLUSION, T:levitt1997police:IV-WEAK:2`。
primary 命中：`IV-INSTRUMENT-SPEC` → ``。

**automatic_as_is**

| 排名 | T10 前10 | T10b 前10 |
|---|---|---|
| 1 | T:bound1995weakiv:IV-INDEPENDENCE:1 | T:bound1995weakiv:IV-INDEPENDENCE:1 |
| 2 | T:angrist2001search:IV-INDEPENDENCE:2 | T:angrist2001search:IV-INDEPENDENCE:2 |
| 3 | T:acemoglu2001institutions:IV-EXCLUSION:2 | T:levitt1997police:IV-WEAK:2 |
| 4 | T:acemoglu2001institutions:IV-INDEPENDENCE:2 | T:acemoglu2001institutions:IV-EXCLUSION:2 |
| 5 | T:acemoglu2001institutions:IV-EXCLUSION:3 | T:acemoglu2001institutions:IV-INDEPENDENCE:2 |
| 6 | T:angrist1991qob:IV-EXCLUSION:2 | T:acemoglu2004women:IV-WEAK |
| 7 | T:acemoglu2001institutions:IV-INSTRUMENT-SPEC:1 | T:acemoglu2001institutions:IV-EXCLUSION:3 |
| 8 | T:angrist1991qob:IV-EXCLUSION:3 | T:angrist1991qob:IV-EXCLUSION:2 |
| 9 | T:acemoglu2001institutions:IV-WEAK:1 | T:acemoglu2004women:IV-INDEPENDENCE:3 |
| 10 | T:angrist1991qob:IV-LATE-INTERPRETATION | T:acemoglu2004women:IV-EXCLUSION |
退出前10：`T:acemoglu2001institutions:IV-INSTRUMENT-SPEC:1, T:angrist1991qob:IV-EXCLUSION:3, T:acemoglu2001institutions:IV-WEAK:1, T:angrist1991qob:IV-LATE-INTERPRETATION`；进入前10：`T:levitt1997police:IV-WEAK:2, T:acemoglu2004women:IV-WEAK, T:acemoglu2004women:IV-INDEPENDENCE:3, T:acemoglu2004women:IV-EXCLUSION`。
primary 命中：`IV-INSTRUMENT-SPEC` → ``。

**automatic_no_motifs**

| 排名 | T10 前10 | T10b 前10 |
|---|---|---|
| 1 | T:acemoglu2001institutions:IV-INFERENCE-LEVERAGE:2 | T:acemoglu2001institutions:IV-INFERENCE-LEVERAGE:2 |
| 2 | T:acemoglu2001institutions:IV-EXCLUSION:2 | T:levitt1997police:IV-WEAK:2 |
| 3 | T:acemoglu2001institutions:IV-INDEPENDENCE:2 | T:acemoglu2001institutions:IV-EXCLUSION:2 |
| 4 | T:acemoglu2001institutions:IV-EXCLUSION:3 | T:acemoglu2001institutions:IV-INDEPENDENCE:2 |
| 5 | T:angrist1991qob:IV-EXCLUSION:2 | T:acemoglu2004women:IV-WEAK |
| 6 | T:acemoglu2001institutions:IV-INSTRUMENT-SPEC:1 | T:angrist1998kids:ANY-SAMPLE-SELECTION:3 |
| 7 | T:angrist1991qob:IV-EXCLUSION:3 | T:acemoglu2001institutions:IV-EXCLUSION:3 |
| 8 | T:angrist1991qob:ANY-DATA-ERROR:2 | T:angrist1991qob:IV-EXCLUSION:2 |
| 9 | T:acemoglu2001institutions:IV-WEAK:1 | T:acemoglu2004women:IV-INDEPENDENCE:3 |
| 10 | T:acemoglu2001institutions:IV-INFERENCE-LEVERAGE:1 | T:acemoglu2004women:IV-EXCLUSION |
退出前10：`T:acemoglu2001institutions:IV-INSTRUMENT-SPEC:1, T:angrist1991qob:IV-EXCLUSION:3, T:angrist1991qob:ANY-DATA-ERROR:2, T:acemoglu2001institutions:IV-WEAK:1, T:acemoglu2001institutions:IV-INFERENCE-LEVERAGE:1`；进入前10：`T:levitt1997police:IV-WEAK:2, T:acemoglu2004women:IV-WEAK, T:angrist1998kids:ANY-SAMPLE-SELECTION:3, T:acemoglu2004women:IV-INDEPENDENCE:3, T:acemoglu2004women:IV-EXCLUSION`。
primary 命中：`IV-INSTRUMENT-SPEC` → ``。

#### retro-abortion


**reviewed_as_is**

| 排名 | T10 前10 | T10b 前10 |
|---|---|---|
| 1 | T:ashenfelter1985training:DID-PT-TREND | T:ashenfelter1985training:DID-PT-TREND |
| 2 | T:ashenfelter1985training:DID-SELECTION-TIMING | T:ashenfelter1985training:DID-SELECTION-TIMING |
| 3 | T:besley2000unnatural:DID-CONTROL-CHOICE | T:besley2000unnatural:DID-CONTROL-CHOICE |
| 4 | T:besley2000unnatural:DID-PT-TREND | T:besley2000unnatural:DID-PT-TREND |
| 5 | T:heckman1989choosing:DID-CONTROL-CHOICE:2 | T:heckman1989choosing:DID-CONTROL-CHOICE:2 |
| 6 | T:heckman1989choosing:DID-PT-TREND:1 | T:heckman1989choosing:DID-PT-TREND:1 |
| 7 | — | T:meyer1995natural:ANY-SPILLOVER |
| 8 | — | T:meyer1995natural:DID-CONCURRENT:1 |
| 9 | — | T:meyer1995natural:DID-CONTROL-CHOICE:1 |
| 10 | — | T:meyer1995natural:DID-PT-TREND:2 |
退出前10：``；进入前10：`T:meyer1995natural:ANY-SPILLOVER, T:meyer1995natural:DID-CONCURRENT:1, T:meyer1995natural:DID-CONTROL-CHOICE:1, T:meyer1995natural:DID-PT-TREND:2`。
primary 命中：`DID-PT-TREND` → `DID-PT-TREND`。

**reviewed_no_motifs**

| 排名 | T10 前10 | T10b 前10 |
|---|---|---|
退出前10：``；进入前10：``。
primary 命中：`` → ``。

**automatic_as_is**

| 排名 | T10 前10 | T10b 前10 |
|---|---|---|
| 1 | T:besley2000unnatural:DID-PT-TREND | T:besley2000unnatural:DID-PT-TREND |
| 2 | T:besley2000unnatural:ANY-BAD-CONTROLS | T:besley2000unnatural:ANY-BAD-CONTROLS |
| 3 | T:besley2000unnatural:DID-CONTROL-CHOICE | T:besley2000unnatural:DID-CONTROL-CHOICE |
| 4 | T:heckman1989choosing:DID-PT-TREND:1 | T:heckman1989choosing:DID-PT-TREND:1 |
| 5 | T:ashenfelter1985training:DID-MEASUREMENT | T:meyer1995natural:DID-PT-TREND:2 |
| 6 | T:ashenfelter1985training:DID-PT-TREND | T:meyer1995natural:DID-COMPOSITION |
| 7 | T:heckman1989choosing:ANY-DYNAMICS | T:ashenfelter1985training:DID-MEASUREMENT |
| 8 | T:besley2000unnatural:DID-COMPOSITION | T:meyer1995natural:DID-CONTROL-CHOICE:1 |
| 9 | T:heckman1989choosing:DID-CONTROL-CHOICE:2 | T:ashenfelter1985training:DID-PT-TREND |
| 10 | T:heckman1989choosing:DID-MEASUREMENT | T:meyer1995natural:ANY-SPILLOVER |
退出前10：`T:heckman1989choosing:ANY-DYNAMICS, T:besley2000unnatural:DID-COMPOSITION, T:heckman1989choosing:DID-CONTROL-CHOICE:2, T:heckman1989choosing:DID-MEASUREMENT`；进入前10：`T:meyer1995natural:DID-PT-TREND:2, T:meyer1995natural:DID-COMPOSITION, T:meyer1995natural:DID-CONTROL-CHOICE:1, T:meyer1995natural:ANY-SPILLOVER`。
primary 命中：`DID-MEASUREMENT, DID-PT-TREND` → `DID-MEASUREMENT, DID-PT-TREND`。

**automatic_no_motifs**

| 排名 | T10 前10 | T10b 前10 |
|---|---|---|
退出前10：``；进入前10：``。
primary 命中：`` → ``。

## Samples


固定 seed=42，完整样例见 T10b_samples.json。

| card_id | source | motif | 页 |
|---|---|---|---|
| T:lovenheim2019bargaining:DID-CONTROL-CHOICE | lovenheim2019bargaining | DID-CONTROL-CHOICE | [17, 26, 26] |
| T:angrist1998kids:ANY-SAMPLE-SELECTION:3 | angrist1998kids | ANY-SAMPLE-SELECTION | [18, 18] |
| T:acemoglu2004women:IV-EXCLUSION | acemoglu2004women | IV-EXCLUSION | [25, 25, 26] |
| T:maestas2013disability:IV-LATE-INTERPRETATION | maestas2013disability | IV-LATE-INTERPRETATION | [27, 31, 31] |
| T:dobkin2018hospital:DID-MEASUREMENT:1 | dobkin2018hospital | DID-MEASUREMENT | [18, 18] |


## Failures


police 首次 e2e 因 Codex MCP 握手 30 秒超时而 incomplete；没有业务工具调用，不能算“检索无命中”。原始结果保留在 T10b_police_first_e2e.json。随后本地 stdio 初始化探测 2.629 秒、10 个工具正常。现象支持一次启动/握手故障，但未证实具体根因。

按 [OpenAI MCP 官方文档](https://learn.chatgpt.com/docs/extend/mcp?surface=cli) 和 [配置参考](https://learn.chatgpt.com/docs/config-file/config-reference)，Codex 查询子进程覆盖 startup_timeout_sec≥120、required=true、startup_readiness=connection。只改本次进程，不改用户注册、模型或安全权限；连接策略进入 gateway 缓存键，保留首次未完成响应并仅补跑 police。原三例 native 结果逐行保留。

测试期间，一轮全量 pytest 的既有 ssiv_shock_balance Stata 集成测试在 180 秒超时；日志停在导入 300 行模拟数据后。相同测试单独重跑 40.09 秒通过，未复现；未改 Stata 模块、未跳过测试或放宽超时。最终全量复核结果见 T10b_tests.json，恢复记录见 T10b_test_recovery.json。

隔离来源：`{}`；未完成 threats：`[]`；design 失败：`[]`。

GEN-OTHER 保留占比 36/582=6.2%，阈值 <15%。

缺失 PDF（按本轮草稿与实际文件存在性，未自行下载）：

| paper_id | 草稿来源 |
|---|---|
| santanna2020drdid | s1_method_papers_draft.csv |
| conley2011fewpolicy | s1_method_papers_draft.csv |
| arkhangelsky2021sdid | s1_method_papers_draft.csv |
| butts2023spillover | s1_method_papers_draft.csv |
| brodeur2020methods | s1_method_papers_draft.csv |
| jiang2017ivtruth | s1_method_papers_draft.csv |
| frandsen2023judges | s1_method_papers_draft.csv |

未命中归因见 eval/failure_attribution_incremental.json；区分语料覆盖、检索、判断与运行时失败。非 gold 标签不自动视为错误。


## Deviations


- T10b 的具体指令位于审查文件，CODEX_PROMPTS 未单独增加 T10b 条目。police 新用例继续遵守 T06 第4条的实际草稿核对 GATE。

- 只用 Codex，Claude 未测不计失败；旧 design 的 Claude 来源继续保留。初次 police 草稿因引言截断过宽弃用，新选择器使用原生列顺序并识别无编号引言后的第 I 节。

- 旧 DID facet 存档仅用于审计；没有手改原响应伪装成 IV 抽取，也没有为重复执行添加随机 run_id 绕开缓存。


## Open questions


police 已按审查要求离线重算；无待决定问题。本轮 pytest 全绿并提交修正后创建本地 v1.0，不 push；标签目标提交见文末发行记录。


## How to verify


```powershell
.\.venv\Scripts\python.exe -X utf8 -m pytest -q
.\.venv\Scripts\python.exe -X utf8 -m p2c eval --mode rescore --runtime codex --phase incremental --dry-run
.\.venv\Scripts\python.exe -X utf8 -m p2c corpus --provider codex_cli --report-prefix T10b --reextract-paper-id acemoglu2004women --dry-run
.\.venv\Scripts\python.exe -X utf8 -m p2c kb stats
.\.venv\Scripts\python.exe -X utf8 -m p2c eval --mode retrieval --phase incremental --dry-run
.\.venv\Scripts\python.exe -X utf8 -m p2c eval --mode e2e --runtime codex --phase incremental --dry-run
```

测试 `431 passed in 134.16s (0:02:14)`，exit=0。配置 provider=auto。保护文件哈希：

| 文件 | SHA-256 |
|---|---|
| docs/PLAN_v1.md | e9f5001b843df72a3899be37ad99d43079b060ccab439ea65fae2c1524bd1ded |
| specs/threat_taxonomy_v1.yaml | 57a7a240a5832dcd0e553f398b913d03d99795492f55e9cdde39ed624c7b9ac8 |
| specs/diagnostics_v1.yaml | 7af4b92402d2b16f307080b6f07fbfb60db3b1f50ecb3c67e02e9c9e0507b8b6 |

### T10b-fix 验证

离线评分测试与全量复核：`435 passed in 147.84s (0:02:27)`，exit=0，详见 `T10b_fix_tests.json`。usage 日志内容 SHA-256 未变，仍为 379 条记录；本轮模型调用与运行时调用均为 0。KB Parquet 文件未变，四例 outcome（包括请求哈希、原始实测耗时）完全相同，前10张卡及原 QuerySpec 完全相同。每份实际台账的读取路径与 SHA-256、四例前后对照见 `T10b_fix_rescore.json`，逐例前10差异见 `T10b_fix_top10_diff.json`。

### 本地发行标签

已创建 annotated 标签 `v1.0`，注释为 `Paper2Case v1.0`，目标提交为 `5a9c8e72e4155a3cda23bae0fff79005ae83f19b`（`T10b-fix: police primary gold, retrieval drop attribution`）。只创建本地标签，没有 push。该目标包含修正后的评分、检索归因和全量测试记录；本节在打标签后补写，另以文档提交记录，避免提交内自引用其尚未生成的哈希。机器可读记录见 `T10b_fix_release.json`。

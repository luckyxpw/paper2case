# T13 七篇 S1 方法论文增量入库

清单从 74 增至 81 篇，保留威胁卡从 582 增至 624 张，其中新增 42 张 generic 卡；自建设计卡仍为 32 张。旧 74 篇论文的 PDF、文本、清单行以及旧卡逐项核对未变，实例基率 9856 行所有列完全一致。4 个 retro 和 2 个 idea_only 只跑检索，没有调用评测模型。全部 540 项测试通过。

## Done

- 已处理 `reviews/T13_pre_review.md`。审查方文件及 Butts 草稿标题/版本先单独提交 `84d4c54`；STATUS 已在先前的 `f55a21a` 提交，本轮只读，没有重复改动。
- 按审查方核验的七个 paper_id 合并，均为 role=method；Butts 使用 “Difference-in-Differences with Spatial Spillovers”、2023-06-13 工作论文版本。没有读取 pdfs_ocr/、pdfs_unusable/ 或处理未列入清单的 klick2005terror。
- 正式命令显式选择 codex_cli、并发2、每篇3次 threats 抽取；旧 design/critique 全部复用，新方法论文不生成设计卡。模型名仍从配置/本机默认选择，没有硬编码，也没有 Claude 调用或回退。
- 本次启用新增的 `--stop-on-provider-failure`：gateway 的 provider 故障不重试，尚未开始的任务取消，故障后不重建 KB；两个已在执行的 worker 可能完成各自请求。JSON Schema/Pydantic 校验仍最多重试2次。默认行为和请求缓存键不变，新增单测覆盖限流/超时/进程/输出错误、schema纠错及停止发布。
- 证据匹配 min_ratio=90、逐篇证据通过率≥90%、聚合规则及 taxonomy 不变。新卡全部是 generic，不手工补卡。对应母题是否实际产出见下表。
- 知识库重建完成；README 与 USAGE 的清单及卡片数字更新。T12 的两个结果文件、旧缺口快照及 Skill 哈希均未变。

## Stats

| 项目 | T10b / T12 旧库 | T13 新库 |
|---|---:|---:|
| papers | 74 | 81 |
| threat_cards | 582 | 624 |
| base_rates_threat | 9856 | 9856 |
| design_cards（含本机 CCIE） | 9732 | 9732 |
| critique_cards | 4 | 4 |

新增低置信卡 29 张，保留低置信区，不进入查询库。旧保留威胁卡582张、旧低置信卡381张、自建设计卡32张、批评卡4张按 card_id 的规范化 JSON SHA-256 全部一致；CCIE卡片文件、方法使用基率及设计/批评 provenance 文件 SHA-256 与旧 build manifest 一致。旧清单74行逐字段一致。

实例基率的 `n_papers_design`、`n_papers_with_motif`、`n` 及其余列共 9856 行全部不变，generic 方法卡没有增加分母或分子。

新库保留卡的 GEN-OTHER 占比 7.05%，低于15%门槛。下表证据率使用聚合后的保留卡与低置信卡所存引用；三次原始输出的逐轮核验数另列在核验 JSON 中，不把原始输出全部视为已通过。

| paper_id | 年份 | 保留 generic | 低置信 | 入库证据通过 | 要求母题 | 保留了对应母题 |
|---|---:|---:|---:|---|---|---|
| santanna2020drdid | 2020 | 9 | 3 | 27/27 (100.0%) | DID-BAD-CONTROLS → ANY-BAD-CONTROLS | 否，见 Failures |
| conley2011fewpolicy | 2011 | 3 | 5 | 20/20 (100.0%) | DID-INFERENCE | 是 |
| arkhangelsky2021sdid | 2021 | 9 | 1 | 21/21 (100.0%) | DID-CONTROL-CHOICE | 是 |
| butts2023spillover | 2023 | 7 | 9 | 43/43 (100.0%) | DID-SPILLOVER → ANY-SPILLOVER | 是 |
| brodeur2020methods | 2020 | 3 | 2 | 13/13 (100.0%) | IV-SPECIFICATION-SEARCH | 是 |
| jiang2017ivtruth | 2017 | 5 | 4 | 25/25 (100.0%) | IV-OLS-GAP | 是 |
| frandsen2023judges | 2023 | 6 | 5 | 31/31 (100.0%) | IV-MONOTONICITY | 是 |

审查表中两个 DID 旧标签已由现有 taxonomy v3（文件头第4行）分别改名为 ANY-BAD-CONTROLS、ANY-SPILLOVER；表中同时列原标签与现有枚举，按现有枚举检查实际卡片，没有改写卡片、taxonomy 或草稿。旧字面标签不可能通过当前抽取 schema。

实际完成21个逻辑请求，provider 调用 21 次；attempt 分布 `{'1': 21}`。所有调用均为 codex_cli / threats，实际模型 `gpt-6.1-sol`，本机 CLI `codex-cli 0.167.0-alpha.4.1`。输入 token 773,088、输出 64,997、cache-read 60,544；使用本机订阅，没有估算美元支出。抽取与重建总耗时 1099.5 秒（不含单独的清单/文本预检）。

### 无模型检索回归

4 个 retro 冻结 `results_incremental_retrieval.json` 的 automatic QuerySpec，原 reviewed QuerySpec、过滤器和四种设置保持一致。缺少任一旧查询会直接报错，禁止回退调用模型。独立结果写到 `results_method_papers_retrieval.json`，原 T10b 结果未覆盖。

| 设置 | T10b union 工具支持率 | T13 union 工具支持率 | T10b primary 工具支持率 | T13 primary 工具支持率 |
|---|---:|---:|---:|---:|
| reviewed_as_is | 41.67% | 41.67% | 58.75% | 58.75% |
| reviewed_no_motifs | 20.83% | 20.83% | 27.50% | 27.50% |
| automatic_as_is | 41.67% | 54.17% | 57.50% | 57.50% |
| automatic_no_motifs | 20.83% | 33.33% | 27.50% | 27.50% |

| 用例 | 前10卡片顺序发生变化的设置 |
|---|---|
| retro-institutions | 无 |
| retro-rainfall | reviewed_as_is, reviewed_no_motifs, automatic_as_is, automatic_no_motifs |
| retro-abortion | automatic_as_is |
| retro-police | 无 |

2 个 idea_only 沿用 T12 已审 topical query、不传 design、A路取30张；没有 gold 母题，不虚构命中率。新旧设计占比及顺序如下：

| 用例 | T12 DID / IV / SSIV 数 | T13 DID / IV / SSIV 数 | 前30顺序一致 |
|---|---|---|---|
| idea-immigration-wages | 16 / 13 / 1 | 16 / 13 / 1 | True |
| idea-schooling-earnings | 18 / 12 / 0 | 18 / 12 / 0 | True |

新增七篇年份为2011–2023，各评测截点均更早，进入六例前10的新卡共 **0** 张。核对了全部 retro 返回卡的 available_year≤截点；若新卡进入会另外核对来源论文年份。本轮没有 e2e，也没有用新生成替换 T12 结果。新增文档会影响全库 BM25 的 IDF，因此即使新卡本身被过滤，旧卡排序仍可能改变；逐例 card_id 新旧列表见核验 JSON。两个 automatic 设置的 union 增幅都来自 rainfall：原有的 ANY-DYNAMICS 卡进入前10，该例从0/2升至1/2，四例宏平均因而各升12.5个百分点；primary 没有变化。这不是新论文越过年份截断。

### T12 缺口归因保持冻结

| 用例 / 候选 | 母题 | T12旧库可用数 | T13新库可用数 | 新库归因 |
|---|---|---:|---:|---|
| idea-immigration-wages / O1 | SSIV-SHOCKS | 0 | 0 | kb_gap |
| idea-immigration-wages / O1 | SSIV-DYNAMICS | 0 | 0 | kb_gap |
| idea-immigration-wages / O3 | DID-CONTINUOUS | 2 | 2 | recall_gap |
| idea-immigration-wages / O3 | ANY-SPILLOVER | 10 | 10 | recall_gap |
| idea-schooling-earnings / option_1 | ANY-SAMPLE-SELECTION | 4 | 4 | recall_gap |
| idea-schooling-earnings / option_2 | IV-INDEPENDENCE | 8 | 8 | recall_gap |

本表只在 T13 报告中比较，T12 结果及冻结计数快照未重写。旧知识库指纹 `fe032936bec4d0bb7abfdf6130542cdf621043a0e94dd078fb6310966a0c31a8`，新指纹 `e858d4c259522669f5ccd34bf4c28a8aed513d77782d625466971179cb8cb75f`。

## Samples

固定 seed=13，从每篇保留卡中抽一张；仅列定位信息，完整结构和引文保存在本机 parquet 与 `T03_threat_cards.json`。

| 来源论文 | card_id | 母题 | 物理页 | quote 前90字符 |
|---|---|---|---|---|
| santanna2020drdid | T:santanna2020drdid:GEN-OTHER:3 | GEN-OTHER | 10 | However, it is important to emphasize that to justify the use of such estimation procedure |
| conley2011fewpolicy | T:conley2011fewpolicy:DID-INFERENCE:4 | DID-INFERENCE | 10 | The classical and cluster methods also struggle here, so our method is not dominated by th |
| arkhangelsky2021sdid | T:arkhangelsky2021sdid:DID-INFERENCE:1 | DID-INFERENCE | 23 | Now, both the bootstrap- and ­jackknife-based methods discussed so far are designed with t |
| butts2023spillover | T:butts2023spillover:DID-PT-TREND:3 | DID-PT-TREND | 13 | In this case, if parallel trends only hold locally, then focusing on further away units ca |
| brodeur2020methods | T:brodeur2020methods:GEN-OTHER:2 | GEN-OTHER | 2 | The link between method and statistical significance could be of interest to policymakers  |
| jiang2017ivtruth | T:jiang2017ivtruth:IV-LATE-INTERPRETATION | IV-LATE-INTERPRETATION | 7 | IV estimates could produce an effect that is larger than the true population average treat |
| frandsen2023judges | T:frandsen2023judges:IV-COVARIATE-WEIGHTING | IV-COVARIATE-WEIGHTING | 15 | In the context of our study, this implies that covariate misspecification can lead to bias |

## Failures

没有 provider 错误、额度拒绝、超时或 schema 校验重试。

- `santanna2020drdid` 缺少要求的 `ANY-BAD-CONTROLS`：三次原始输出都未映射到该母题，抽取到了其他母题。该母题三次原始输出条数 [0, 0, 0]，低置信区 0 张；实际保留母题 `{'DID-COMPOSITION': 1, 'DID-CONTROL-CHOICE': 1, 'DID-PT-TREND': 1, 'GEN-OTHER': 6}`。没有手工补卡、调整 taxonomy 或增加模型调用。

## Deviations

为落实“Codex失败时停下且不反复重试”，添加了默认关闭的运行开关；没有改变抽取提示、聚合、引文核验门槛、检索排序或模型选择。T13 单独检索阶段固定旧自动查询，明确拒绝 e2e；idea_only 复用纯 Python A路函数并另存结果。没有修改 specs/、PLAN、STATUS 或 reviews/。

## Open questions

对应母题缺失需要审查方判断是否接受当前抽取结果；本轮不越过指令修订 taxonomy/提示或补卡。

S1 草稿及本次审查表仍使用 DID-BAD-CONTROLS / DID-SPILLOVER 旧标签，建议审查方后续与 taxonomy v3 已存在的改名同步。本轮保留审查方文件原样。

T12 留下的 DID-CONTINUOUS、ANY-SPILLOVER、ANY-SAMPLE-SELECTION、IV-INDEPENDENCE 召回/候选回填问题仍供 PLAN §12 已有 B路母题多样性条目参考。本轮新增论文晚于截点，不能补上这些回顾场景的缺口。

## How to verify

```powershell
.venv/Scripts/python.exe -X utf8 -m p2c corpus --provider codex_cli --report-prefix T13 --stop-on-provider-failure --dry-run
.venv/Scripts/python.exe -X utf8 -m p2c kb stats
.venv/Scripts/python.exe -X utf8 -m p2c eval --phase method_papers --mode retrieval
.venv/Scripts/python.exe -X utf8 -m pytest -q
git rev-parse 'v1.1.0^{}'
git rev-parse 'v1.1.1^{}'
```

复核明细见 [T13_verification.json](T13_verification.json)、[抽取审计](T13_corpus_audit.json)、[逐篇准入](T13_admission.json)、[retro检索](../eval/results_method_papers_retrieval.json)、[idea_only检索](../eval/results_method_papers_idea_retrieval.json)。本地 `cache/T13/` 保留旧文件、逐卡哈希、CLI help、预检与核验脚本；CLI 参数依据本机 `codex exec --help`，未新增或猜测 Codex 参数。

T12-fix 提交为 `9d041402c818d91080e2887caed6ddee41abc3e5`，`v1.1.0` 已从 a225a8b 移至该提交。T13 提交 `T13: add seven S1 method papers`，本地注释标签 `v1.1.1` 指向包含本报告的 T13 提交；没有 remote、没有 push。完成 T13 后停下，等待审查。

**已在运行的 MCP 会话仍持有旧知识库快照。请重开 Codex / Claude Code 客户端，使其读取新库。**

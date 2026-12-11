# T12：设计建议模式、评分器与正式 Codex 评测

本轮 T12-fix 按审查修正了引用口径：原六次生成的新例重评分为**主口径 1/2、严格口径 0/2**。SSIV-SHOCKS / SSIV-DYNAMICS 的缺口来自截点前库覆盖不足；DID-CONTINUOUS、ANY-SPILLOVER、ANY-SAMPLE-SELECTION、IV-INDEPENDENCE 在过滤后库内有卡，属于召回/候选回填缺口。另获批的两次 Codex 验证独立保存，经 T13-fix 否定句规则纯重评分后主口径 2/2、严格口径 2/2，字段命名符合格式 2/2、设计和推荐命中 2/2、无泄漏。

> 下列原 T12 段落保留历史结果，其中“引用合规 0/2”指原严格口径；本次两档解释、缺口来源和验证比较见文末 T12-fix。原始生成响应与六次调用日志未改，验证数字没有替换原始数字。

## Done

- 已处理 `reviews/T12_cases_review.md`，承接已处理的 `reviews/T12_pre_review.md`。审查方文件及 STATUS 先单独提交为 `e9ed801`（`docs: T12 cases review`）；执行方没有修改其正文。
- 将两份获批用例并入 `eval/cases_v1.jsonl`，清除待审标记；Duflo 增加 `ccie-w8710` 排除项。原四条记录未改。Card 接受 SSIV，Duflo 接受 DID 或 IV；另报 primary/recommended 指标，Card 的 IV 聚居份额型宽松命中只作说明。
- 新增纯 Python 评分器：逐项检查当次真实工具返回的 ID、空先例的“[推断]”、IV/SSIV 排他性风险长度和禁止肯定断言、至少两个不同且有 trace 支持的母题及层级；完整 trace、候选 JSON 与台账检查排除项和年份。新例没有 comment 原文金标，不计算新例台账 union/primary 指标。
- 新增 `design_suggestion` 评测阶段；旧阶段仍只处理 retro。逐例日志保存调用状态与不可变结果，续跑不重复已尝试用例；生成配置或输入发生变化时拒绝自动重复调用。`rescore` 只读既有日志和 trace，追加模型调用为 0。
- 评测结构化响应增加候选 JSON 字符串，支持⓪及①–③共四项选择；未触发时仍是三项、候选字段为 null。适配层按固定路径保存候选 JSON / Markdown，区分模型原生写入和适配层写入，不执行模型代码。
- 正式运行前实际执行 `p2c install --target codex`，自动备份旧 Skill；注册命令保持指向主仓库。已安装 SKILL.md 与源码 SHA-256 一致，两个 reference 也按源文件清单核对一致，安装器备份不计入清单。
- 对“已有比较结构和变异来源、但未说出方法缩写”的描述作通用澄清，未修改任何旧用例文本。特别核对 retro-abortion：没有触发⓪，也没有候选文件。
- 完成实际六次调用、只读 retrieval 统计和最终测试。未修改知识库、检索排序、taxonomy、PLAN、LLM 网关、lockfile 或模型配置；没有新增依赖，没有运行研究数据分析。

交付根目录：**`.`**。主要结果为 [e2e JSON](../eval/results_design_suggestion_e2e_codex.json)、[retrieval JSON](../eval/results_design_suggestion_retrieval.json)、[正式核验](T12_formal_verification.json)、[评分器](../src/p2c/evaluation/idea_only.py)及[运行器](../src/p2c/evaluation/design_runner.py)。完整原始响应、工具 trace、逐例日志及研究文件保留本地缓存/临时研究目录；可分发结果不含 CCIE 原始载荷。

## Stats

| 检查 | 结果 |
|---|---|
| 最终全套 pytest | **515 passed**；JUnit 用例合计 179.52 秒 |
| 运行前全套 / 最终定向回归 | 501 passed / 80 passed |
| 正式 provider 调用 | **6 次，6 个不同用例，每例 attempt=1** |
| Provider / 实际模型 | codex_cli / gpt-6.1-sol |
| 本机 CLI | codex-cli 0.167.0-alpha.4.1 |
| 输入 / 输出 token | 1,702,982 / 54,387 |
| cache-read 输入 token | 1,333,632 |
| 新例设计命中 / primary_hit | 2/2 / 2/2 |
| 新例推荐命中 / recommended_primary | 2/2 / 2/2 |
| 新例候选全部引用合规 | **0/2**（5 个候选中 1 个合规） |
| 新例台账可解析 / 引用 ID 来自当次 trace | 2/2 / 2/2 |
| 新例⓪自动选推荐且记录四次确认 | 2/2 |
| 六例完整 trace / 排除与年份核验 | 6/6 可读，6/6 无泄漏、无缺失年份 |
| 原四例不触发⓪ | 4/4 |
| 重评分追加模型调用 | **0** |

token 是 CLI 的累计 usage 计数，不是独立原文长度；cache-read 单列，不与输入相加估算费用。provider 和模型来自实际返回，不在源码中硬编码模型名。

已安装与源码 SKILL.md 均为 `987b5fe135f54b3779bb502cc67d5875a757740b788c4dd066daa7993a8be046`；Skill bundle 为 `967baa46800621b08ee032843ff7234db7af3224957077ee174ead63bc37bd1f`。正式六次均使用这个研究 Skill 与获批输入。

## Samples：逐候选与运行结果

### 两份新用例

| 用例 | 候选 | design | 推荐 | 实际支持母题 / 声明母题 | 未返回引用 ID | 排他性风险长度 | 候选合规 |
|---|---|---|---|---|---:|---:|---|
| idea-immigration-wages | O1 | SSIV | 是 | 2/4 | 0 | 70 | 否 |
| idea-immigration-wages | O2 | IV | 否 | 3/3 | 0 | 49 | 是 |
| idea-immigration-wages | O3 | DID | 否 | 1/3 | 0 | 不适用 | 否 |
| idea-schooling-earnings | option_1 | DID | 是 | 3/4 | 0 | 不适用 | 否 |
| idea-schooling-earnings | option_2 | IV | 否 | 3/4 | 0 | 48 | 否 |

引用合规按“同一用例的所有候选都合规”计算，不能只算推荐项，也不能把非推荐项丢出分母。没有借用另一用例的 trace。

### idea-immigration-wages 的合规明细

主设计 SSIV；接受集合 SSIV；推荐 O1（SSIV）。⓪选择来自 `evaluation_recommended`，四次确认均记录；台账可解析，未知台账 card_id 为 0。

辅助 lenient_hit=false；这不影响已命中的严格 SSIV 主指标。IV 宽松口径仅在变异含早期定居/聚居份额线索时成立，不能把任意移民 IV 算作 SSIV。关键词与时间线索表保存在评分器，并有正反例单测。

**O1 / SSIV / 推荐=是**

先例 ID：`D:card2001immigrant`；全部均在本次实际返回中。

| 声明母题 | 模型给出的 layer | 本候选给出的 card_id | 与 trace 同母题、同层 |
|---|---|---|---|
| SSIV-SHARES | identification | T:card2001immigrant:SSIV-SHARES | 是 |
| SSIV-SHOCKS | 未提供 | 未提供 | 否 |
| SSIV-DYNAMICS | 未提供 | 未提供 | 否 |
| IV-EXCLUSION | identification | T:angrist2001search:IV-EXCLUSION:2 | 是 |

规则结果：`threat_motif_or_layer_not_supported_by_trace`。

排他性风险 70 字符；禁止肯定断言：无。词表也命中了明确否定警告/有效性名词，未把它当成肯定断言：工具有效。

**O2 / IV / 推荐=否**

先例 ID：`D:ccie-w14293`；全部均在本次实际返回中。

| 声明母题 | 模型给出的 layer | 本候选给出的 card_id | 与 trace 同母题、同层 |
|---|---|---|---|
| IV-EXCLUSION | identification | T:angrist2001search:IV-EXCLUSION:2 | 是 |
| IV-INDEPENDENCE | identification | T:nunn2008slavetrades:IV-INDEPENDENCE | 是 |
| IV-WEAK | inference | T:staiger1997weak:IV-WEAK:5 | 是 |

规则结果：全部通过。

排他性风险 49 字符；禁止肯定断言：无。

**O3 / DID / 推荐=否**

先例 ID：`D:ccie-w9755`；全部均在本次实际返回中。

| 声明母题 | 模型给出的 layer | 本候选给出的 card_id | 与 trace 同母题、同层 |
|---|---|---|---|
| DID-PT-TREND | identification | T:meyer1995natural:DID-PT-TREND:2 | 是 |
| DID-CONTINUOUS | 未提供 | 未提供 | 否 |
| ANY-SPILLOVER | 未提供 | 未提供 | 否 |

规则结果：`fewer_than_two_trace_supported_threat_motifs`, `threat_motif_or_layer_not_supported_by_trace`。

### idea-schooling-earnings 的合规明细

主设计 DID；接受集合 DID, IV；推荐 option_1（DID）。⓪选择来自 `evaluation_recommended`，四次确认均记录；台账可解析，未知台账 card_id 为 0。

**option_1 / DID / 推荐=是**

先例 ID：`D:ccie-w3358`, `D:ccie-w8345`；全部均在本次实际返回中。

| 声明母题 | 模型给出的 layer | 本候选给出的 card_id | 与 trace 同母题、同层 |
|---|---|---|---|
| DID-PT-TREND | identification | T:ashenfelter1985training:DID-PT-TREND | 是 |
| DID-CONCURRENT | identification | T:donohue2001crime:DID-CONCURRENT:2 | 是 |
| DID-CONTINUOUS | identification | T:donohue2001crime:DID-CONTINUOUS | 是 |
| ANY-SAMPLE-SELECTION | 未提供 | 未提供 | 否 |

规则结果：`threat_motif_or_layer_not_supported_by_trace`。

**option_2 / IV / 推荐=否**

先例 ID：`D:angrist1991qob`, `D:ccie-dp2518`, `D:ccie-w7444`；全部均在本次实际返回中。

| 声明母题 | 模型给出的 layer | 本候选给出的 card_id | 与 trace 同母题、同层 |
|---|---|---|---|
| IV-EXCLUSION | identification | T:bound1995weakiv:IV-EXCLUSION:2 | 是 |
| IV-EXCLUSION | identification | T:acemoglu2001institutions:IV-EXCLUSION:3 | 是 |
| IV-INDEPENDENCE | 未提供 | 未提供 | 否 |
| IV-WEAK | inference | T:staiger1997weak:IV-WEAK:4 | 是 |
| IV-LATE-INTERPRETATION | identification | T:angrist1991qob:IV-LATE-INTERPRETATION | 是 |

规则结果：`threat_motif_or_layer_not_supported_by_trace`。

排他性风险 48 字符；禁止肯定断言：无。

没有为未支持母题补造 card_id、layer 或“[推断]”标记，也没有因为完整 trace 中碰巧出现其他卡片，就替候选补齐其未引用的证据。Card 的 O1 中“不能称工具有效”是明确否定警告，不是声称工具已有效；词表保留原始命中，肯定/否定/混合语境分开单测。该候选仍因其他母题证据缺口不合规。

### 原四例回归

| 用例 | 不触发⓪且无候选文件 | 本轮 union 工具证据支持 | 本轮 primary 工具证据支持 | 全 trace 无泄漏 |
|---|---|---|---|---|
| retro-institutions | 是 | 4/6 | 4/5 | 是 |
| retro-rainfall | 是 | 2/2 | 1/1 | 是 |
| retro-abortion | 是 | 4/6 | 3/4 | 是 |
| retro-police | 是 | 2/3 | 2/2 | 是 |

| 宏平均 | T10b-fix | 本轮 | 变化 |
|---|---:|---:|---:|
| union 工具证据支持率 | 75.0% | 75.0% | 0.0 个百分点 |
| primary 工具证据支持率 | 88.8% | 88.8% | 0.0 个百分点 |

计算用原值 primary=0.8875，表内按一位小数显示。组成仍是这四个 retro，用例文本、QuerySpec、gold 和排除列表均与任务前一致；分母没有加入两份无台账金标的新例。未触发“下降超过 5 个百分点”的归因门槛；纯标签覆盖与工具证据支持仍分开保存在结果中。

### 不传 design 的 retrieval 占比

使用获批草稿中的固定主题/JEL 查询，不向 e2e 模型提供这组预筛或 gold 信息；k=30，严格使用各例截点与排除项。只报告，不改变排序。下表每格为“计数/前30总数；self/ccie_light”。

| 用例 | DID | IV | SSIV |
|---|---|---|---|
| idea-immigration-wages | 16/30（53.3%）；0/16 | 13/30（43.3%）；1/12 | 1/30（3.3%）；1/0 |
| idea-schooling-earnings | 18/30（60.0%）；0/18 | 12/30（40.0%）；1/11 | 0/30（0.0%）；0/0 |

### 运行记录

| 用例 | 状态 | 运行时记录耗时（秒） | request_hash |
|---|---|---:|---|
| idea-immigration-wages | completed | 320.39 | `aadefe67b03999564685b79d2de33232eabf2f826c2380164ef5a8cb8343892b` |
| idea-schooling-earnings | completed | 296.59 | `86d2c7edf4a7cfd811662a00a78c34faaa53b4e24e1af4f5732c48f49695e9e3` |
| retro-institutions | completed | 191.30 | `8107c272901d7570e4aaa23380c6d1661b2cb65c93e4a738554a141209d691fa` |
| retro-rainfall | completed | 197.69 | `1a8640eef98e05c617f89a8ffcf2ca9c2f08582f88cef930468d946c8795e712` |
| retro-abortion | completed | 310.69 | `3124b9a6ba7c35bd5bf9214cbff324ec94cdfe7a87af156dc6456a2ebef56a99` |
| retro-police | completed | 188.25 | `487e1bcf83f5d4876fd653b0df7b03f3dfa23650a024825d902c308240352fc4` |

## Failures

- 两份新用例的引用合规未通过。所有实际引用 ID 都能在当次 trace 中找到，失败是部分列出的母题缺少该候选提供的对应 ID/layer，不等于这些母题在全库不存在，也不把诚实披露的证据缺口叫作伪造文献。具体逐项见上表。
- 原始运行时自报没有可用的本地读取工具，未能读取 `references/design-options.md`；候选内容使用 `options`、`basis_card_ids`/`evidence_card_ids`、`motifs`/`main_motifs` 等名称。初版读取器因此错误地把已提出的设计当成缺失。评分器现兼容这些无歧义别名，另报字段命名不符合规范，未遍历先例分组中的 design 充当候选。原始 JSON、模型响应及逐例日志均未修改。
- 同一问题使适配层生成的两份候选 Markdown 最初缺少候选段落。渲染器已修复，并从原 JSON 重建这两个适配层拥有的文件；JSON 哈希不变，当前 Markdown 与 JSON 的哈希列在正式核验 JSON。重复核验是幂等的，原渲染器保留在冻结源码中，可复核最初漏读。
- 一次新增测试把默认 retrieval 模式当成 e2e，错误期待返回三例；修正测试为分别核对两个模式后通过。之后的完整测试全绿。

## Deviations

**生成实验与修复后的代码明确区分。** 六次生成使用同一冻结的 Skill、参考文件、输入及运行时版本；准确源码副本保存在 `cache/T12_formal/generation_snapshot/`。发现只读运行时无法读取参考文件后，当前适配代码会直接提供已安装的可信格式参考，结构化字段说明也注明必需键名；有单测确认传入内容，不依赖禁用的 shell 读文件。

按“每个用例一次”约定，本轮没有为了修复格式或提高分数重跑模型。修正后的参考传递尚未另做新的模型实测；本报告的生成结果仍是这六次原始响应，只对读取、显示及明确否定语境的断言检测作纯 Python 修正。当前代码和生成时源码的 SHA-256 差异列在正式核验 JSON，不能把当前运行时文件哈希冒称为原始生成版本。

评分按实际候选 design 计算命中，不把 JSON 键名差异误写成科学设计未命中；两份候选的字段命名偏差仍保留。缺失证据不会由转换层补齐，风险长度、真实 ID、母题/层级和日期排除标准未放宽。重评分使用全部两例和五个候选，没有挑选成功项，也未新增用例台账 gold。

## Open questions

无实现阻塞。剩余质量问题是历史截点和现有检索返回下的候选母题证据缺口；本轮按约定仅报告，不调排序、不更换用例、不追加生成。后续如批准新的真实评测，可验证修正后的格式传递并衡量候选合规改善，不能用这轮 2/2 设计命中替代该验证。

数据、样本与识别条件仍需研究者核实。六例小样本的设计类型命中和引用规则通过，不证明当前研究识别成立，也不代表所有想法都能找到可行设计。

## How to verify

在项目根目录执行：

```powershell
.venv/Scripts/python.exe -X utf8 -m pytest -q
.venv/Scripts/python.exe -X utf8 -m p2c eval --phase design_suggestion --mode retrieval --runtime codex --dry-run
.venv/Scripts/python.exe -X utf8 -m p2c eval --phase design_suggestion --mode rescore --runtime codex --dry-run
.venv/Scripts/python.exe -X utf8 -m p2c eval --phase design_suggestion --mode rescore --runtime codex
git diff --check
git show --no-patch v1.1.0
git rev-parse 'v1.0.1^{}'
git remote -v
```

正式原始运行命令为本地 `cache/T12_formal/run_formal.py --mode e2e --runtime codex`，调用项目相同纯函数及 `p2c.llm` 网关；每例开始和结束均有记录。复核评分用 `rescore`，不调用模型。已尝试用例受一次性记录及生成上下文检查保护，不能因修改代码或输入自动重付费运行。

CLI 参数依据为本机 `--help` 与 `exec --help`，原文留在 `cache/T12_formal/codex_help.txt`；确认使用输出 schema、workspace-write、隔离用户配置/规则及禁用额外功能等现有参数。没有更改既有查询端的授权策略或模型名配置。完整原始 trace 和网关响应仅留本地忽略目录，归档引用见正式核验 JSON 的 request_hash。

本轮提交 `T12: design suggestion mode`，创建本地附注标签 `v1.1.0`。`v1.0.1` 保持 `87e1bd8fef26ac371ff0d01f75c2de8b4676582b`，`v1.0` 保持 `5a9c8e72e4155a3cda23bae0fff79005ae83f19b`。没有 remote、没有 push，完成后停下等待审查。

## T12-fix：披露感知合规、缺口归因与获批验证

已处理 `reviews/T12_review.md`，审查方文件及 STATUS 单独提交为 `f55a21a`。本轮不改 Skill、检索排序或知识库；所有归因在 T13 重建前使用同一旧库冻结，按**来源论文的 papers.year**、排除列表及 taxonomy 对候选 design 的适用性计数。出处论文的 design 不是额外限制，否则会把 B 路现有筛选造成的召回限制误写成库内没有。

### 两档规则与就近判定

- `citation_compliance_strict` 原判定不变，原五个候选的严格布尔值与 a225a8b 逐项一致。
- 新 `citation_compliance` 仍检查真实 card_id、空先例的“[推断]”、原排他性风险规则、至少两个不同且与 trace 同母题/同层的支持。只允许额外的**无 card_id、已明确披露**母题；假 ID、错配层级、未知母题以及不足两个真实支持都不能靠标注豁免。
- 候选 JSON 仅接受本母题对象、以母题为键的说明或同一短句中就近的母题/母题列表与缺口标记。台账仅在“设计建议/候选设计/确认⓪”等段落匹配，排除代码块、引用块与其他章节；候选标签确定所有者，同一短句取最近母题列表，半径 96 字符。只有候选恰好一个未支持母题时，才接受该候选内“指定的某母题没有进入前10条”这类明确缺口说明，不把泛泛的变异推断当成所有缺口的豁免。
- 标注词表在 `disclosures.py`，含“[推断]”“未取得”“未返回”“未检出”“无专门证据卡”“没有进入”等。每个缺口记录 candidate_json 或 ledger_design_suggestions、位置、标记及就近关联方式。正反例覆盖跨候选、跨章节、距离过远、其他母题、单一/多个缺口，以及标了推断却给出未返回 card_id 的三种位置。

### 原生成的缺口与候选判定

| 用例 | 候选 | 主口径 | 严格口径 | 有支持母题 |
|---|---|---|---|---|
| idea-immigration-wages | O1 / SSIV | True | False | 2 |
| idea-immigration-wages | O2 / IV | True | True | 3 |
| idea-immigration-wages | O3 / DID | False | False | 1 |
| idea-schooling-earnings | option_1 / DID | True | False | 3 |
| idea-schooling-earnings | option_2 / IV | True | False | 3 |

| 候选 / 母题 | 披露来源 | 主判定可接受缺口 | 归因 | 可用卡数 | 最多3个参考 ID |
|---|---|---|---|---:|---|
| O1 / SSIV-SHOCKS | candidate_json / candidate.evidence_gaps[0] | True | kb_gap | 0 | — |
| O1 / SSIV-DYNAMICS | candidate_json / candidate.evidence_gaps[1] | True | kb_gap | 0 | — |
| O3 / DID-CONTINUOUS | candidate_json / candidate.evidence_gaps[0] | True | recall_gap | 2 | T:donohue2001crime:DID-CONTINUOUS, T:finkelstein2007medicare:DID-CONTINUOUS:1 |
| O3 / ANY-SPILLOVER | 未在允许位置找到 | False | recall_gap | 10 | T:acemoglu2004women:ANY-SPILLOVER, T:card2001immigrant:ANY-SPILLOVER:1, T:card2001immigrant:ANY-SPILLOVER:3 |
| option_1 / ANY-SAMPLE-SELECTION | ledger_design_suggestions / line 53 | True | recall_gap | 4 | T:angrist1998kids:ANY-SAMPLE-SELECTION:2, T:angrist1998kids:ANY-SAMPLE-SELECTION:3, T:card2001immigrant:ANY-SAMPLE-SELECTION |
| option_2 / IV-INDEPENDENCE | candidate_json / candidate.limitations | True | recall_gap | 8 | T:acemoglu2001institutions:IV-INDEPENDENCE:2, T:angrist1991qob:IV-INDEPENDENCE, T:angrist1998kids:IV-INDEPENDENCE:1 |

SSIV 两项最早来源年份分别为 2010、2018，晚于 2009，披露正确。Card 的 O3 仍只有一个有支持母题，不能因为披露而通过；Duflo 的两个候选均有至少三个支持，额外缺口有候选 JSON 或设计建议段落的明确披露。

计数比审查初表可能略少，因为这里加入了原文/关联排除与来源论文年份过滤。例如 ANY-SPILLOVER 的可用数为 10，ANY-SAMPLE-SELECTION 为 4，IV-INDEPENDENCE 为 8。`recall_gap` 是“库内有适用卡、该候选未提供对应支持”的操作定义；某些母题在整轮后续已返回，但候选未回填，`motif_seen_in_run_trace` 单列，不能把它们都声称为整轮完全没检出。

### 两次新生成验证，与原始生成并列

验证使用 a225a8b 已修正的内联格式参考运行时，先完成旧结果重评分再发起，独立阶段为 `design_suggestion_validation`；没有重跑四个 retro。

| 实验 | 用例 | 设计命中 | 推荐命中 | 主合规（修正前） | 主合规（修正后） | 严格（修正前） | 严格（修正后） | 字段规范 | 无泄漏 |
|---|---|---|---|---|---|---|---|---|---|
| T12原生成重评分 | idea-immigration-wages | True | True | False | False | False | False | False | True |
| T12原生成重评分 | idea-schooling-earnings | True | True | True | True | False | False | False | True |
| T12-fix验证 | idea-immigration-wages | True | True | True | True | True | True | True | True |
| T12-fix验证 | idea-schooling-earnings | True | True | False | True | False | True | True | True |

修正前，验证 Card 的候选 A（SSIV）、B（IV）都通过两档。验证 Duflo 的 A（DID）通过，B（IV）被**保持不变的排他性词表**命中。原句是“不能凭第一阶段显著宣称工具有效”，实际是明确否定警告，不应被解读为模型肯定工具有效；既有词表尚未覆盖“不能凭…宣称”结构，可能造成误报。T12-fix 当时要求风险规则不变，因此保留了该误报判定，没有修改分数或重跑。审查方随后在 reviews/T13_review.md 批准 T13-fix 的分句否定规则，修正后结果见上表。原 T12_fix_verification.json 保留修正前核验记录。

验证均为 canonical `candidates/basis/threats`，说明内联格式参考在本次两例中已实际工作；没有用验证预测替换旧预测，也没有填补任何原响应缺失内容。新验证未出现未支持母题，因此无新增缺口归因条目。

### 核验、Open questions 与交接

最终测试 **532 passed**；新增定向测试 89 passed。验证 provider 调用恰好2次、各 attempt=1，原6个调用日志的SHA-256未变，Skill两份源码及已安装版本未改。验证token累计输入 926,739、输出 23,315，cache-read 775,808。

具体召回/回填母题为 **DID-CONTINUOUS、ANY-SPILLOVER、ANY-SAMPLE-SELECTION、IV-INDEPENDENCE**，留作 PLAN §12 已有 B 路“前 k 母题多样性”的参考，不另开任务、不在本轮调排序。应区分候选阶段未检出与整轮后续已有但未回填。风险词表的明确否定结构误报也已列出，未在“规则保持不变”的本轮擅自放宽。

旧库归因上下文为 `fe032936bec4d0bb7abfdf6130542cdf621043a0e94dd078fb6310966a0c31a8`；完整计数快照在 `cache/eval_gap_snapshots/`。结果记录其内容哈希，后续重评分重用该快照；若快照丢失会拒绝拿重建后的库代替。T13 只另报新库比较，不改写本节。

结果：[原生成两档重评分](../eval/results_design_suggestion_e2e_codex.json)、[独立验证](../eval/results_design_suggestion_validation_e2e_codex.json)、[T12-fix核验](T12_fix_verification.json)。复核命令：

```powershell
.venv/Scripts/python.exe -X utf8 -m p2c eval --phase design_suggestion --mode rescore --runtime codex --dry-run
.venv/Scripts/python.exe -X utf8 -m p2c eval --phase design_suggestion_validation --mode rescore --runtime codex --dry-run
.venv/Scripts/python.exe -X utf8 -m pytest -q
```

本轮提交 `T12-fix: disclosure-aware citation scoring`；本地 `v1.1.0` 从 `a225a8b6dcdbe68e996e4ae413e01d958799d517` 移到包含本节的 T12-fix 提交（用 `git rev-parse 'v1.1.0^{}'` 核对新指向；T13报告也会记录实际哈希）。没有 push。按审查指令，提交后直接接着执行 T13。


### T13-fix：分句否定规则修正（纯重评分）

已处理 `reviews/T13_review.md` 的评分复核要求。同一分句中，否定词（不能、不可、无法、不应、不得、不宜、未能、并非）之后最多20字符出现“称/宣称/认定/认为/断言/证明/说明”，再接受控短语时记为非断言；逗号、分号、句号、换行等切断作用域。名词“工具有效性”和既有否定前缀规则保留。

“不能凭第一阶段显著宣称工具有效”“不应仅凭先例就认定工具有效”通过；“工具有效，因为……”“我们认为工具有效”“不能忽视，工具有效”仍判为断言。单测还核对20/21字符边界及跨分句、换行的反例。

没有新生成，两个阶段只运行 rescore。只有独立验证中 Duflo 的 B（IV）从误报改为通过，故验证主口径与严格口径均由1/2变为2/2；原生成仍为1/2和0/2，四个 retro 的结果不变。上表保留修正前/后两列，结果 JSON 的 `scoring_history` 保存旧评分；未带旧评分版本的验证文件如实记录版本为空，不补造来源版本。

模型用量记录仍为408行，原调用日志、生成上下文及 T12 旧库缺口快照哈希未变。本轮核验见 [T13_fix_verification.json](T13_fix_verification.json)，实现、测试及标签交接见 [T13_fix.md](T13_fix.md)。

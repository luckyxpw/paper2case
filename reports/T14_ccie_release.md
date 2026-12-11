# T14 CCIE 轻量卡随仓库发布与来源说明

已完成 T14：发布现有9,717张 CCIE 轻量设计卡和465行方法使用基率，补充来源、BibTeX与使用范围说明；没有改动两份文件的内容，没有调用模型。干净本地克隆在未运行 ccie 的情况下自动建库并实际通过 MCP 返回 CCIE 卡。4个 retro、2个 idea_only 检索结果与 T13 逐项完全一致；全部 564 项测试通过。

## Done

- 已处理 `reviews/T13_fix_review.md`、`reviews/T14_pre_review.md`。审查方文件、PLAN、AGENTS、STATUS 先单独提交 `a1dec92`（`docs: T14 pre-review, publish CCIE light cards`）；执行方未改其正文。T13-fix中“说”的评分器备注留待以后，本轮不改评分器。
- .gitignore仅为两份完整 Parquet增加例外，保留有限运行版本的忽略。原始CCIE下载、PDF、内部候选、字典、本地原始审计与评测trace继续忽略。
- 逐行递归检查所有字符串值，包括嵌套对象、数组及 extraction_meta中的JSON文本：不含本机绝对路径、当前项目绝对根路径或 data/raw/ 路径。9,717张卡的evidence全部为空，没有原始claim片段。检查已加入 `tests/test_portable_paths.py`，二进制文件独立于原文本门禁核验。
- README新增“数据来源与引用”：说明实际字段和既有筛选/转换、上游固定commit、维护者信息、文字引用与BibTeX、未逐篇核验及版权/应要求移除的说明。保留任务开始前已有的项目仓库URL更新。
- README与USAGE说明随仓库提供约9,700张CCIE卡，ccie为本机刷新或重建的可选步骤。Skill原覆盖提示保留；doctor把CCIE列为知识库正常组成，存在时报告文件张数，缺失、空文件或不可读时提示恢复/重建。同步T01报告生成器的当前分发说明，避免下次生成写回旧规则。

## Stats

| 发布文件 | 行数 | 字节 | SHA-256 |
|---|---:|---:|---|
| kb/cards_design_ccie.parquet | 9,717 | 1,661,800 | 1ce1792925ad6ace4b879ef08366d7d3e48e718381f1e36af0404179f819ed1d |
| kb/base_rates_method.parquet | 465 | 10,355 | 774cfae2c9fc411f6cb377ddae2d57cb901ca2ccd0e4eef3859992f704f86aef |

递归检查字符串值共 273,199 项，路径违规0；evidence为空9,717/9,717。两份Parquet及原有知识库/Skill共 15 个文件的SHA-256与操作前一致。模型用量日志SHA-256未变，行数仍为 408，新增模型调用与token均为0。

### 上游许可证、引用与使用说明核对

访问日期2026-11-22，固定commit为 `b61a86736ccf6ec58428404f44ac32882808523a`。

- 用 [GitHub Tree API固定版本根目录](https://api.github.com/repos/prashgarg/CausalClaimsInEconomics/git/trees/b61a86736ccf6ec58428404f44ac32882808523a) 枚举根条目，返回未截断；没有LICENSE、CITATION.cff或其他根目录license/copying/citation/notice文件。根条目与响应保留在本地 `cache/T14/upstream_tree.json`。
- 完整读取 [固定版本README](https://raw.githubusercontent.com/prashgarg/CausalClaimsInEconomics/b61a86736ccf6ec58428404f44ac32882808523a/README.md)。其说明重点为：可直接用组装好的分析数据复现图表，也可使用自己的API凭据对新论文运行Stage1–4；数据可单独取得，并提供拆分图数据的拼接命令。README没有给出许可证、指定引用格式或明确禁止再分发的条款。因此按本轮用户决定继续发布指定的两份派生文件。
- README原文文件SHA-256：`980a90438de59e53e46974fc076bd18504321365f18fea20bc326845fd2fb396`。其标题为“Causal Claims Reproduction Package”；以上内容是使用说明的要点概述。
- 仓库所有者 [prashgarg的官方资料](https://api.github.com/users/prashgarg) 显示名为Prashant Garg。因未找到指定引用格式，README采用仓库名、该显示名/账号、固定URL、commit与访问日期记录，BibTeX依据这些已核对信息编写。

### 干净克隆 MCP 检查

在 `cache/T14/clone` 创建新本地克隆，将待发布暂存快照提交到该克隆，启动前工作区完全干净。未复制原始下载、主仓库缓存、数据库或索引，未执行 ccie。复用本机Python依赖环境，以克隆的src作为包来源，实际启动 `python -m p2c serve`，完成MCP初始化、列工具和search_same_question调用；导入路径确认属于克隆。

| 项目 | 结果 |
|---|---:|
| 初始有数据库/索引 | 否，由MCP启动自动构建 |
| CCIE文件卡数 | 9,717 |
| 自建设计卡 | 32 |
| 现有去重规则移除的CCIE重复卡 | 17 |
| 实际design_cards | 9,732 |
| threat_cards | 624 |
| base_rates_method | 465 |
| MCP工具数 | 10 |
| 启动与查询耗时 | 62.05秒 |

9,717+32是去重前的9,749，既有自建卡优先规则移除17张重复后为9,732；卡片、合并及排序逻辑保持既有行为。doctor报告的是完整文件的9,717张，MCP使用的是去重后的9,700张CCIE卡加32张自建卡。

## Samples

干净克隆通过MCP以immigration / wages查询（k=5），实际返回：

| card_id | source | available_year |
|---|---|---:|
| D:ccie-dp6916 | ccie_light | 2008 |
| D:ccie-dp6736 | ccie_light | 2008 |
| D:ccie-w11547 | ccie_light | 2005 |
| D:ccie-w11672 | ccie_light | 2005 |
| D:ccie-dp5226 | ccie_light | 2005 |

不将这些卡当成逐篇核验过的论文原文；这里只核对传输、来源标签与查询可用性。

### 纯检索回归

主仓库保持T13已有知识库快照，以T10b冻结自动QuerySpec重新计算四个retro的四种设置；idea_only复用T12已审topical query、A路k=30。运行在新的结果目录，未跳过为已完成缓存，且模型入口设为失败哨兵。所有返回card_id及顺序、过滤器、设计占比、指标与T13原结果逐项完全相同。

| 条件 | union工具支持率 | primary工具支持率 | 与T13对比 |
|---|---:|---:|---|
| reviewed_as_is | 41.67% | 58.75% | 完全一致 |
| reviewed_no_motifs | 20.83% | 27.50% | 完全一致 |
| automatic_as_is | 54.17% | 57.50% | 完全一致 |
| automatic_no_motifs | 33.33% | 27.50% | 完全一致 |

两个idea_only前30顺序及DID/IV/SSIV占比也完全一致。本轮没有e2e，没有修改T12/T13旧评测文件；独立结果为 [retro检索](../eval/results_ccie_release_retrieval.json)、[idea_only检索](../eval/results_ccie_release_idea_retrieval.json)。全套pytest为 **564 passed**，JUnit合计 343.21秒。

## Failures

最终测试无失败。GitHub网页根目录在网页读取工具中受限，改用固定commit的官方Tree API并读取raw README，完成来源核对。未发现本次检查范围内有明确禁止再分发条款，故没有触发预审的停止条件。

## Deviations

预审给出的约9,749为去重前之和；实际沿用既有17张重复移除规则，MCP有9,732张设计卡。检索回归在主仓库原T13快照上重新计算；干净克隆另做真实MCP自动建库和CCIE返回检查。原始metadata与逐论文方法数据仍留本地，因此干净克隆没有本机可选的原始metadata关键词/JEL补充；对含排除条件的方法基率查询，现有D路会继续在无法精确扣除时给出省略警告。本轮不扩大发布范围、不修改这些检索规则。

## Open questions

没有新增执行阻塞项。仓库公开方式与push仍由用户决定。本轮已按用户决定发布指定派生文件，README如实记录未声明许可证及应原作者要求移除。未启动v2，未调整评分器或taxonomy。

## How to verify

```powershell
.venv/Scripts/python.exe -X utf8 -m pytest -q
.venv/Scripts/python.exe -X utf8 -m p2c doctor
git ls-files kb/cards_design_ccie.parquet kb/base_rates_method.parquet
git check-ignore data/raw/ccie/example.parquet reports/T01_ccie_local.md
git rev-parse 'v1.2.0^{}'
```

[T14_verification.json](T14_verification.json)保留文件检查、上游根目录清单、干净克隆实际返回、回归和测试摘要；`cache/T14/`保留上游原始响应、候选快照补丁、克隆及复核脚本，均使用UTF-8写入。主仓库原始Parquet、KB快照、Skill及模型日志哈希未变。

本轮提交 `T14: ship CCIE light cards with attribution`，本地注释标签 `v1.2.0` 指向包含本报告的T14提交；保留v1.1.1→cf4fcaf、v1.1.0→9d04140。未添加主仓库remote，未push。完成T14后停下等待审查。

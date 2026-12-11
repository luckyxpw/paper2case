# T11：使用指南与发布准备

## Done

- 已处理 `reviews/T10b_fix_review.md` 与 `reviews/T11_pre_review.md`（含追加交接要求）。T11 以审查文件为任务规格；`docs/CODEX_PROMPTS.md` 尚无 T11 段落。
- 审查方文件先单独提交：`81c68d9`（`docs: T11 pre-review`）；追加的 PLAN §12、STATUS、AGENTS 和审查追加说明提交为 `d2318ae`（`docs: v2 backlog, STATUS handoff`）。执行方未修改 PLAN、STATUS、taxonomy 或 diagnostics 规格。
- 产品 Skill 新增第 0 步：首次触发先展示四阶段、五确认点的终端流程图，同条回复继续确认①；后续不重复。只询问用法时不检索；缺少 X/Y/设计/变异来源时列出缺项。明确声明的评测模式保持自动推荐选择；结构化运行时把图放在 `ledger_markdown` 开头。
- 新增 [图示使用指南](../docs/USAGE.md)，包含两泳道 SVG / Mermaid、五个确认点、仅审查分支、六个主要产出文件、逐阶段虚构培训补贴示例、台账解释、实测耗时、前提和能力边界。README 顶部嵌图并链接指南，更新发布状态、四例评测、自建 A 路 32 张卡与 Windows 验证范围。
- 保留可编辑 [draw.io 源文件](../figures/usage_flow.drawio)、[SVG](../figures/usage_flow.svg)，并按审查要求提供相同的 [文档 SVG](../docs/figures/usage_flow.svg)。[标准库生成脚本](../docs/figures/generate_usage_flow.py) 调用本机已有 draw.io Desktop 导出，支持 `--limit` / `--dry-run`，不安装依赖。已查看实际 PNG 渲染并修正边标签换行；最终中文、箭头、文件名均无重叠或裁切。SVG 使用三个基础颜色、中文回退字体、嵌入图表 XML，不嵌入字体文件。
- 去除运行代码的本机路径：Stata 按已挂载本地磁盘及系统 ProgramFiles 动态发现，保持配置覆盖与 PATH 回退；知识库输入指纹保存项目相对路径，库版本升至 5；三个历史报告生成器及绘图脚本说明使用相对位置或环境说明。实际 Stata 自动发现仍成功。
- 历史报告、评测附件和绘图清单中的操作路径改为相对路径或环境占位符。评测分数、历史指纹、研究想法、gold 标签、QuerySpec 及所有四份自建卡片文件保持不变；用例中的别名审计定位路径也改为相对路径。原始路径备份仅留 `cache/T11/path_backups/`。评测附件里的路径是历史定位记录，旧临时工作目录并不随仓库分发。
- 修复旧 T05 分发报告泄漏：4 条 CCIE grep 卡片及 30 行 CCIE 方法频率（另有 Markdown 重复副本）改为仅留本地忽略文件。报告生成器同步过滤，新增非变异性单测；自建卡与逐字引文未删改。
- 在仓库外本地 clone 后叠加候选 diff 和明确列出的新文件，重新创建虚拟环境，完成安装 dry-run、doctor 和直接 stdio MCP 探测；没有复制原环境、原始数据、CCIE、索引或数据库。未做真实安装，用户级注册及 Skill 文件哈希前后相同。主仓库没有 remote，临时 clone 自动生成的本地 origin 已立即移除，未 push。

## Stats

| 检查 | 结果 |
|---|---|
| 最终全套 pytest | **437 passed，312.91 秒** |
| 流程前缀 / 分发过滤定向回归 | 19 passed；早期 KB / Stata / 评测回归 33 passed |
| Skill quick_validate | 通过 |
| 新 LLM 调用 | **0**；usage 保持 379 条，文件 SHA-256 未变 |
| 无 CCIE 新库 | 32 设计卡、582 威胁卡、4 批评卡、74 篇；9856 行威胁基率、0 行 CCIE 方法基率 |
| MCP 工具目录 | 10 个工具 |
| A / B / D 探测 | 分别返回 5 / 5 / 1 行 |
| 新环境离线 uv sync | 153.08 秒；使用已有 Python 3.11 与 uv 包缓存 |
| install dry-run / MCP 自动构库与 A/B/D | 16.09 / 48.03 秒 |

详细证据见 [clone 冒烟记录](T11_clone_smoke.json)、[分发与引文审计](T11_distribution_audit.json)、[文件与指标核验](T11_verification.json)。临时副本和完整命令日志保留在本机；可分发 JSON 用 `${PROJECT_ROOT}`、`${SMOKE_ROOT}` 等占位符记录位置，不是新增的配置变量。

### 逐字引文规模

口径为四份**实际随仓库分发**的自建 Parquet 中全部 `evidence[].quote`，用 Python `len()` 计 Unicode 码点，包含空格、换行；重复存储逐条累计。评论威胁按 provenance 的来源论文归属，批评卡按 `evidence_sources` 逐条归属，避免错归原文。低置信度文件虽不进入正常检索，仍已跟踪，故计入分发总量。

| 文件 | 卡数 | 引文条数 | 字符数 |
|---|---:|---:|---:|
| cards_design_self.parquet | 32 | 304 | 53,833 |
| cards_threat.parquet | 582 | 1,432 | 262,817 |
| cards_threat_lowconf.parquet | 381 | 820 | 155,878 |
| cards_critique.parquet | 4 | 22 | 3,006 |
| **合计** | **999** | **2,578** | **475,534** |

来源共 74 篇；每篇内部按完全相同字符串去重后，总计 407,479 字符。每篇累计最大值为 `acemoglu2008medicare` 的 **16,008 字符**（该篇去重后 12,493），全库单条最长 **625 字符**。**74 篇各自的累计量、去重量及单条最大值**均列在审计 JSON 的 `quotes.per_paper`。这只是公开决策所需的库存统计，没有删减卡片，也不把该统计当作许可结论。

### 路径与载荷审计

起始文本扫描发现 91 个文件、848 处 Windows 本机绝对路径。最终进一步检查 Parquet 字符串与 DOCX XML；只保留六份文档中的八处示例 / 历史环境说明：README、CODEX_PROMPTS、STATUS、人工下载清单 DOCX、T02 与 T11 审查文件。它们不参与运行时定位；具体文件与出现次数在审计 JSON 中。没有更改审查方文件或人工 Word 清单。

候选跟踪树中未发现 CCIE 卡片 / 方法频率载荷、原始论文 PDF、抽取文本、数据库、索引、缓存或常见密钥格式。`data/text/.gitkeep` 是空目录占位；历史规模报告仅保留 CCIE 数量汇总。六份既有二进制数据 / 文档的字符串也纳入检查。四份卡片 SHA-256 与任务前逐字节一致，十份历史评测附件的汇总指标和指纹一致。

## Samples

以固定的 education / wages、IV-WEAK 查询执行实际 stdio 调用，不使用 LLM：A 返回五个同题候选，B 返回五个同构威胁，D 返回一条 IV-WEAK 描述性基率；返回 card_id 与基率 n / 警告保存在 clone 冒烟 JSON。探测断言 `p2c.__file__` 来自临时副本，并确认没有 CCIE 原始目录。

流程前缀单测从实际 Skill 读取终端图，再前置于含 medium 与 low 威胁的台账：解析结果仍只包含达到 medium 的母题；只有流程图时返回空集合。分发单测确认本地原始对象与自建证据不变，CCIE 卡片和方法频率不会进入公共结果。

## Failures

- 按 README 执行首次 `uv sync --python 3.11` 时，Python 下载重试后超时，得到不完整 tar。改用本机已有 Python 3.11 后，PyPI 的 `httpx-sse` 下载仍超时。最终使用已有 uv 包缓存，以 `uv sync --offline --python <已有解释器>` 成功创建副本环境；没有复制现有 venv。**全新网络下载链路未验证成功**，失败与成功记录均保留，未改 lockfile 或替换依赖。
- 副本两次 doctor 都返回 1，符合未安装副本的状态：用户 MCP 仍注册原项目，已安装 Skill 仍为此前版本；首次启动前也没有副本数据库 / 索引。直接启动 MCP 后数据库和索引完整，但没有用真实安装把这些诊断改成绿色。后续要启用本轮 Skill，可从主仓库按 README 重新安装。
- 当前树已清理旧 T05 CCIE 载荷，但 **既有 Git 历史仍包含这些旧报告内容**。本轮没有改写历史，也没有把当前树干净等同于全部历史干净。

## Deviations

- 审查流程图原文的“当前目录/data/”细化为“研究输出目录的 data/”，对应现有执行器实际使用的 `paper2case_outputs/<slug>/data/`；阶段数与确认编号不变。
- 根据工作区绘图规则，把 `.drawio` 与主 SVG 放在根 `figures/`，另复制审查要求的 `docs/figures/usage_flow.svg`；保留独立源文件。使用 draw.io Desktop 32.6.10，本机 `--help` 确认导出、light theme 与嵌入 XML / 禁用字体嵌入参数。
- 报告分发过滤是本次审计发现的实际问题修复，检索接口的返回不变；只有可分发示例省略 CCIE 载荷，完整结果仍仅留本地。
- 此轮验证了指令、结构化台账解析与直接 MCP；没有为文档变更重跑付费 / 订阅 LLM 评测，没有改变先前四例评测结论。

## Open questions

无实现阻塞项。若准备公开完整 Git 仓库，需要另行决定如何处理旧 CCIE 报告历史，或只分发经核对的当前快照；本任务不改写历史。自建引文的公开范围由用户依据上述库存统计决定。网络首次下载与 macOS/Linux 仍待外部条件下验证；v2 范围见 PLAN §12。

## How to verify

在项目根目录执行：

```powershell
.venv\Scripts\python.exe -X utf8 -m pytest -q
.venv\Scripts\python.exe -X utf8 -m p2c serve --dry-run
.venv\Scripts\python.exe -X utf8 -m p2c install --target codex --dry-run
.venv\Scripts\python.exe -X utf8 docs/figures/generate_usage_flow.py --dry-run
git diff --check
git show --no-patch v1.0.1
git rev-parse 'v1.0^{}'
git remote -v
```

本轮提交信息为 `T11: usage guide and release prep`，本地附注标签 `v1.0.1` 指向该提交；`v1.0` 保持 `5a9c8e72e4155a3cda23bae0fff79005ae83f19b`。没有 push。

PLAN 因审查方追加 §12 从 `e9f5001b843df72a3899be37ad99d43079b060ccab439ea65fae2c1524bd1ded` 变为 **`c5af28d69d30fb4e5aafcf4bfdbd63f6a82d76f9ef049580eb83d851b455c36d`**；当前正文与 `d2318ae` 一致。taxonomy 与 diagnostics 的 SHA-256 未变，完整值见核验 JSON。

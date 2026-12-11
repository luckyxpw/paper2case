> QHU第三届AI Agent参赛项目

# Paper2Case

Paper2Case 为 DID、IV 和 shift-share 研究设计检索论文先例、同构识别威胁与描述性基率，并生成带来源的威胁台账。只有研究想法、尚未选定设计时，也可先获取 2–3 个条件性候选，在确认⓪选定后继续审查。

![你提供想法、AI 审查设计；你提供数据、AI 运行并报告](docs/figures/usage_flow.svg)

第一次使用请看 [图示版使用说明](docs/USAGE.md)。

人工 PDF 语料清单为 81 篇，查询流程已接入 Stata 方案、执行与台账回填（T09）。实际入库数量受逐篇质量门槛约束，见 `reports/T13_method_papers.md`。目前只在 Windows 上实测过。

## 使用者：从安装到台账

需要 Git、[uv](https://docs.astral.sh/uv/getting-started/installation/)、Python 3.11，以及已经登录的 Codex CLI 或 Claude Code。下面以 PowerShell 为例；项目仓库为 [luckyxpw/paper2case](https://github.com/luckyxpw/paper2case)。

```powershell
git clone https://github.com/luckyxpw/paper2case.git paper2case
cd paper2case
uv sync --python 3.11
uv run python -m p2c install --target codex --dry-run
uv run python -m p2c install --target codex
# 或：uv run python -m p2c install --target claude
# 两端都有时：uv run python -m p2c install --target both
uv run python -m p2c doctor
```

**A. 下载 Python 慢时**，优先使用本机已有的 Python 3.11，跳过解释器下载；把下面的路径换成实际位置。如果依赖包下载也慢，接着使用 B 路线。

```powershell
$python311 = "<本机已有 Python 3.11 的 python.exe 绝对路径>"
uv sync --locked --no-python-downloads --python "$python311"
```

**B. 下载 PyPI 包慢时**，在仓库目录按以下顺序从清华镜像安装锁定版本及其哈希，再安装项目本身；使用全新的 `.venv`，不需要更改 `uv.lock`。先按 A 设置 `$python311`。

```powershell
New-Item -ItemType Directory -Path cache -Force | Out-Null
uv export --frozen --no-emit-project --output-file cache/install-requirements.txt
uv venv --clear --python "$python311" --no-python-downloads
uv pip install --python .venv/Scripts/python.exe --require-hashes -r cache/install-requirements.txt --index-url https://pypi.tuna.tsinghua.edu.cn/simple
uv pip install --python .venv/Scripts/python.exe -e . --no-deps --index-url https://pypi.tuna.tsinghua.edu.cn/simple
```

依赖清单包含默认启动命令需要的全部依赖，保存在已忽略的 `cache/`；项目的 hatchling 构建后端也从同一镜像下载。完成后继续执行上面的 `p2c install` 和 `doctor`。参数已依据本机 uv 0.13.7 的 `uv help export`、`uv help venv`、`uv help pip install` 核对，另见 [uv 导出说明](https://docs.astral.sh/uv/concepts/projects/export/)和[清华镜像说明](https://mirrors.tuna.tsinghua.edu.cn/help/pypi/)。

安装默认是用户级：注册本仓库的 MCP 启动命令，并把同一份 `agent/skills/paper2case/SKILL.md` 分发给客户端。已有配置与同名 Skill 在覆盖前会备份，重复安装相同内容会跳过。仓库目录移动后，应重新运行安装命令。`doctor` 检查 CLI、MCP 注册、Skill 内容和知识库；它不是端到端质量认证。

如果 `doctor` 提示 PATH 上的 Codex 过旧，应更新该安装或使用它报告的桌面版可执行文件。离线后端优先查找配置指定、桌面自带、PATH 三处的二进制；这不会自动替换终端中输入 `codex` 时命中的旧版本。

仓库提供32张自建设计卡和约9,700张 CCIE 轻量设计卡（文件共9,717张），以及 CCIE 方法使用基率。MCP 首次启动会从这些卡片自动构建知识库，不调用 LLM；无需先运行 `p2c ccie`。`doctor` 会报告 CCIE 卡片张数，文件缺失或不可读时给出恢复提示。如需在本机刷新或重建 CCIE 派生文件，可选执行：

```powershell
uv run python -m p2c ccie --dry-run
uv run python -m p2c ccie
uv run python -m p2c kb build
```

可选刷新会下载固定版本的公开数据；原始下载、内部候选和原始审计保留本地。两份完整派生文件按下方来源与引用说明随仓库发布。现有去重规则会优先保留自建卡，合并后的设计卡共9,732张（9,700张 CCIE + 32张自建）。原始 PDF 由使用者自行合法提供，原文是否可用以 `pdf_exists` 为准。

增量扩库会合并 s1/s3/s1b 草稿和已核对的 comment pairs，处理已有 PDF，并复用完成的抽取结果：

```powershell
uv run python -m p2c corpus --provider codex_cli --dry-run
uv run python -m p2c corpus --provider codex_cli
uv run python -m p2c kb stats
```

该命令固定选择一个 CLI 后端，并发为 2，不修改持久配置。限流重试耗尽后停止发送剩余请求，保留断点；失败或证据不达标的来源在入库时隔离。`--limit N` 限制本次处理的论文，`--limit 0` 不写文件。重新放入可用 PDF 后可再次运行。

重建知识库后需重开客户端会话以加载新库；正在运行的 MCP 会话保持此前的数据版本。

T10 评测结果另存为 `eval/results_expanded_*.json`，主指标为台账预测且由实际工具返回支持的母题命中率。原始标签覆盖作为辅助指标；四种 retrieval 条件复用 T07 固定 QuerySpec，历史基线保持不变。

T10b 增量评测另存为 `eval/results_incremental_*.json`，旧三例沿用 T10 的固定 QuerySpec，新用例须先核对计划和排除别名。指标仅衡量母题级工具支持，不等于台账逐句论证已被证实。

完成安装后，在**自己的研究目录**中启动客户端，描述研究想法，例如：

> 我有地区—年份面板，想用分批实施的职业培训补贴研究企业就业。拟采用双向固定效应，担心原有趋势、提前反应和处理效应异质性。请使用 paper2case 审查设计。

Codex 交互式使用需要允许写入当前研究目录，例如：

```powershell
cd E:\MyResearch
codex --sandbox workspace-write
# 或在该目录启动 claude
```

`workspace-write` 允许工作区写入，但机器上的额外策略仍可能拒绝文件操作；若写入被拒绝，台账可能只出现在对话里。请使用客户端允许写入工作目录的设置，勿把“已输出正文”当成“文件已生成”。评测适配层可以保存结构化台账，报告会区分模型原生写入与适配层写入。[Codex 权限说明](https://learn.chatgpt.com/docs/agent-approvals-security) 说明了沙箱与审批的关系。

Skill 会整理 QuerySpec（包括双侧 JEL 猜测）、理想实验和差距，分栏检索同题先例与同构威胁，再按 estimation / inference / identification 层给出判断。审查阶段有三个确认点，每次会输出选项并等待你的回复。输出在当前目录的 `paper2case_outputs/<slug>/`，包括 `query_spec.json`、`retrieval.json` 和 `ledger.md`。

你选择执行分析后，Skill 继续生成 `plan.json` 和 `data_request.md`，确认方案④，再接入 `data/` 中的 CSV/DTA。变量与面板检查完成后确认映射⑤，才执行主结果和诊断。数据转换在 `work/` 副本完成。MCP 提供 `list_diagnostics`、`render_do_files`、`run_stata`、`check_results`；自动执行只接受已登记且未修改的生成模板，Python 按规则回填台账并生成 `report.md`。没有 Stata 时保留 do-file，提示“未检测到 Stata：已生成 do-file，可以手动运行”。

Codex 交互式调用 `run_stata` 时出现 MCP 审批提示是正常现象，核对后确认即可。需要预授权时，可按[官方 MCP 配置说明](https://learn.chatgpt.com/docs/extend/mcp?surface=cli)，在当前研究项目的配置中仅设置 `mcp_servers.paper2case.tools.run_stata.approval_mode = "approve"`；无需修改用户的全局权限。台账区分统计诊断的“通过/未通过”与主估计量对应的“已处理（估计量或设定）”，并列出具体处理方式。

需要 Stata 17+；可配置 `stata.exe`。SSIV v1 支持单期冲击长份额表，行业 ID 数值型；推断依赖冲击近似独立。未实现的 optional 模板、非模板代码、缺失结果和多工具 AR 的全局有界性均不自动认证。诊断通过 ≠ 识别成立。

研究描述可用中文；QuerySpec保留中文概念，并用 `x_query_en`、`y_query_en` 保存确认过的英文检索短语。传入A/B/grep的检索文本与扩展词使用英文，CJK或BM25全零提示由服务端附在warnings中。

台账先写不超过10行的“结论摘要”，再列威胁表、方案与来源明细。“[推断]”按条目标注。研究目录顶层保留交付文件及执行目录；助手的辅助脚本、抓取记录、草稿和修订前快照统一放入可删除的 `scratch/`。`work/` 由执行工具维护，保留核验过的数据副本、执行清单和执行前台账。

只能把核验过的 `paper_text` 证据作为原文引文；CCIE 摘要片段只是未核验线索。小样本基率必须连同 n 和警告解读，不能当成当前研究出错的概率。更换估计量不能自动解决 identification 层的假设问题，诊断通过也不等于识别成立。

Codex 用户级 Skill 使用 `.agents/skills`；Claude Code 使用 `.claude/skills`。安装位置依据各客户端的[Codex Skills 文档](https://learn.chatgpt.com/docs/build-skills)和 [Claude Skills 文档](https://code.claude.com/docs/en/skills)。更新后若当前会话没有识别到 Skill，重新启动客户端。

## 许可证

本项目代码以 [GNU AGPL v3.0 许可证](LICENSE)（GNU Affero General Public License v3.0）发布，版权声明为 Copyright (c) 2026 luckyxpw。任何修改并通过网络对外提供服务的部署，均须遵循 AGPL v3.0 开源对应源代码。

`kb/cards_design_ccie.parquet` 和 `kb/base_rates_method.parquet` 是 CCIE 派生数据，**不在本项目 GNU AGPL v3.0 许可证范围内**，版权归 CCIE 原作者。其来源、未核验范围、上游许可证现状与引用方式见[数据来源与引用](#数据来源与引用)；如原作者要求，本项目会移除这些文件。

## 数据来源与引用

CCIE（Causal Claims in Economics）是经济学论文因果主张与识别方法的结构化数据。本项目使用其标题、作者、年份、X/Y概念、方法、外生变异来源和JEL字段；筛选 DID、IV及事件研究、edge overlap ≥ 4 的记录，以同篇论文的合格记录形成一张轻量设计卡，事件研究并入 DID，shift-share 由现有方法规则识别。导入转换不调用 LLM。

随仓库提供 `kb/cards_design_ccie.parquet`（9,717张、evidence全部为空）和 `kb/base_rates_method.parquet`（465行）。来源固定为 [prashgarg/CausalClaimsInEconomics，commit b61a86736ccf6ec58428404f44ac32882808523a](https://github.com/prashgarg/CausalClaimsInEconomics/tree/b61a86736ccf6ec58428404f44ac32882808523a)。原始下载和含原始片段的本地审计不随仓库发布。

卡片内容来自 CCIE 原作者使用 LLM 抽取的结果，本项目没有逐篇核验，Agent 会将其标为“未核验线索”，不能当作已核验的论文原文引文。版权归原作者；如原作者提出要求，本项目会移除这些文件。本项目为非营利开源项目。

截至2026-11-22，在上述固定版本根目录未找到 LICENSE、CITATION.cff，README也未声明许可证或指定引用格式：**CCIE 仓库未声明许可证**。以下按仓库名、仓库所有者显示名、URL、固定commit和访问日期记录来源，未将其标为上游提供的引用格式。

文字引用：Prashant Garg（GitHub: prashgarg）. *CausalClaimsInEconomics*. GitHub, commit `b61a86736ccf6ec58428404f44ac32882808523a`，访问日期2026-11-22。参见[固定版本README](https://github.com/prashgarg/CausalClaimsInEconomics/blob/b61a86736ccf6ec58428404f44ac32882808523a/README.md)。

```bibtex
@misc{garg_causalclaimseconomics,
  author       = {Garg, Prashant},
  title        = {{CausalClaimsInEconomics}},
  howpublished = {GitHub repository},
  url          = {https://github.com/prashgarg/CausalClaimsInEconomics/tree/b61a86736ccf6ec58428404f44ac32882808523a},
  note         = {Commit b61a86736ccf6ec58428404f44ac32882808523a; accessed 2026-11-22}
}
```

## 扩库者：从 PDF 到可检索卡片

1. 把 PDF 放到 `data/raw/pdfs/`，更新 `data/manifest/papers_v1.csv`。`paper_id` 使用稳定的小写标识，填入实际版本的年份、标题、作者、角色、设计与 `pdf_path`。工作论文与发表版年份可以不同，不要仅凭 ID 中的年份判断。
2. Comment/Reply 组在 `comment_pairs_v1.csv` 中维护；人工核对版本后才将 `verified_by_user` 设为 `true`。先导入清单，再转文本。
3. 在 `configs/config.yaml` 中选择 LLM 后端。默认 `llm.provider: auto`、`llm.model: ""` 使用可用本机 CLI 的默认模型；也可明确选择 `codex_cli` 或 `claude_cli`。不要在源码中写模型名或密钥。

```powershell
uv run python -m p2c ingest-pairs --dry-run
uv run python -m p2c ingest-pairs
uv run python -m p2c text --dry-run
uv run python -m p2c text

# 先跑明确的小批次，核查卡片、物理页和证据，再扩大语料。
uv run python -m p2c extract --paper-id mypaper --dry-run
uv run python -m p2c extract --paper-id mypaper
uv run python -m p2c threats --paper-id mypaper --dry-run
uv run python -m p2c threats --paper-id mypaper
uv run python -m p2c critique --limit 1 --dry-run
uv run python -m p2c critique --limit 1
uv run python -m p2c kb build
uv run python -m p2c kb stats
```

方法论文主要生成 generic 威胁卡，应用/原文生成设计卡与实例威胁卡，评论者的威胁保留 `raised_by=comment` 和实际来源。抽取失败或证据不合格时应先处理报告，不能把低置信卡直接混入保留集合。语料中的坏字码、版本错配和付费墙都需要人工处理，本工具不会抓取付费墙正文。

CLI 调用使用订阅额度，仍可能限流；实际耗时取决于论文长度、三轮威胁抽取、排队和重试，不宜用固定“每篇几秒”估计。阶段抽取的 CLI 超时默认 300 秒；查询端评测独立使用 `eval.e2e_timeout_seconds: 1200`，不改变抽取设置。CLI 不保证支持 temperature/max_tokens，实际参数处理与 token 计数见 `cache/llm/usage.jsonl`。完成输出与网关请求会缓存，重跑会尽量跳过相同工作；修改模型、输入或配置前应查看 `--dry-run` 与任务报告。

本机 T07 的三次 Claude 审查查询各耗时约499–733秒，交互可能需要等待数分钟。T09-fix 的同例对照中，get_card 从5次减至3次，但耗时从499秒增至611秒，本次未观察到加速。双端四个执行演示均已完成；实际耗时、设定差异和修正记录见 [T09-fix 报告](reports/T09_fix_motif_status.md)。

`data/raw/`、`data/text/`、`cache/`、DuckDB 与索引留在本机。人工维护的 `specs/` 和 `docs/PLAN_v1.md` 需由审查方修改；卡片 JSON Schema 从 `src/p2c/schemas.py` 导出。

## 使用 DeepSeek

### 离线抽取

DeepSeek 是可选的 API 后端，需要自己的 API key。默认 `llm.provider: auto` 仍使用本机 CLI。先在 PowerShell 设置环境变量，然后**关闭并重新打开终端**；`setx` 不会更新当前终端的环境：

```powershell
setx DEEPSEEK_API_KEY "<你的 key>"
```

在 `configs/config.yaml` 的现有 `llm` 段修改以下字段，保留其余设置：

```yaml
llm:
  provider: deepseek
  model: deepseek-flash  # 也可选择 deepseek-v4-pro；API 模型不能留空。
  base_url: https://api.deepseek.com/beta
  thinking: false
```

抽取使用 beta 端点的 strict function calling，结果还会经过本地 Pydantic 校验。当前官方接口的 thinking 模式不支持强制指定函数，因此离线抽取要求 `thinking: false`；开启时会在本地报错。关闭 thinking 后，威胁抽取的 temperature 0.7 才能生效。依据 [strict 工具调用](https://api-docs.deepseek.com/guides/tool_calls/)、[thinking 参数](https://api-docs.deepseek.com/guides/thinking_mode/)及[强制函数的限制](https://api-docs.deepseek.com/api/create-chat-completion/)。

完成 PDF、清单与转文本准备后，可先检查单篇计划：

```powershell
uv run python -m p2c extract --paper-id mypaper --dry-run
uv run python -m p2c threats --paper-id mypaper --dry-run
uv run python -m p2c critique --limit 1 --dry-run
```

确认后再按扩库流程运行实际抽取；已有合格输出会跳过，重复请求复用缓存。上述 `extract`、`threats`、`critique` 读取配置中的 API 后端；`corpus --provider` 增量编排目前仍只接受 CLI 后端。`p2c doctor` 的 `deepseek` 项仅显示 key 是否存在、是否选中该后端，不联网或显示 key。

价格按 token 计费。2026-11-26 官方美元价格量级如下，区间对应非高峰与高峰时段，缓存命中的输入另按更低费率计费：

| 模型 | 每百万未命中缓存的输入 token | 每百万输出 token |
|---|---:|---:|
| deepseek-flash | $0.15–0.30 | $0.60–1.20 |
| deepseek-v4-pro | $0.66–1.32 | $1.98–3.96 |

实际费用取决于输入、输出、缓存和时段，最新标准见 [DeepSeek 官方价格页](https://api-docs.deepseek.com/quick_start/pricing/)。

### 查询端：Claude Code（未实测）

在已能使用 Paper2Case MCP 和 Skill 的终端中，按 [DeepSeek 的 Claude Code 指南](https://api-docs.deepseek.com/quick_start/agent_integrations/claude_code/)配置兼容端点；key 仍从环境变量读取：

```powershell
$env:ANTHROPIC_BASE_URL = "https://api.deepseek.com/anthropic"
$env:ANTHROPIC_AUTH_TOKEN = $env:DEEPSEEK_API_KEY
$env:ANTHROPIC_MODEL = "deepseek-flash[1m]"
$env:ANTHROPIC_DEFAULT_OPUS_MODEL = "deepseek-flash[1m]"
$env:ANTHROPIC_DEFAULT_SONNET_MODEL = "deepseek-flash[1m]"
$env:ANTHROPIC_DEFAULT_HAIKU_MODEL = "deepseek-flash"
```

在同一个终端、自己的研究目录中启动客户端。这些变量只影响当前终端及其子进程。此查询端组合**未实测**，查询质量取决于模型调用 MCP 工具和遵守 Skill 的能力。

### 查询端：Codex（未实测）

将以下键合并到用户级 `~/.codex/config.toml`，保留已有 MCP 注册。两个顶层键放在第一个 `[section]` 之前：

```toml
model = "deepseek-flash"
model_provider = "deepseek"

[model_providers.deepseek]
name = "DeepSeek"
base_url = "https://api.deepseek.com"
env_key = "DEEPSEEK_API_KEY"
wire_api = "responses"
```

`env_key` 指定读取哪个环境变量，key 本身不写入 TOML。配置键依据 [Codex 自定义 provider 文档](https://developers.openai.com/codex/config-advanced/#custom-model-providers)，Responses 兼容端点依据 [DeepSeek 的 Codex 指南](https://api-docs.deepseek.com/quick_start/agent_integrations/codex/)。这里配置的是查询客户端；离线抽取继续读取上面的 YAML。重开 Codex 后在自己的研究目录调用 Paper2Case。此查询端组合**未实测**，查询质量取决于模型调用 MCP 工具和遵守 Skill 的能力。

## 开发验证与评测

```powershell
uv run pytest -q
uv run python eval/run_eval.py --mode retrieval --phase baseline --dry-run
uv run python eval/run_eval.py --mode retrieval --phase baseline
uv run python eval/run_eval.py --mode e2e --runtime codex --phase baseline
uv run python eval/run_eval.py --mode e2e --runtime claude --phase baseline
```

T12 的设计建议评测使用单独阶段：

```powershell
uv run python -m p2c eval --phase design_suggestion --mode retrieval --runtime codex --dry-run
uv run python -m p2c eval --phase design_suggestion --mode e2e --runtime codex --dry-run
uv run python -m p2c eval --phase design_suggestion --mode rescore --runtime codex --dry-run
```

去掉 `--dry-run` 才正式运行；支持 `--limit N`。这一阶段评估两份已核对的 `idea_only` 用例，并用原四例作 e2e 回归。每例调用记录单独保存，续跑复用已尝试的结果；额度或超时失败后停止发起剩余请求。`rescore` 只读既有调用日志与工具 trace，不追加模型调用；生成配置或输入改变后，不会自动重跑已尝试的用例。其他旧评测阶段仍只处理原有 retro 用例。新用例没有评论原文台账金标，只评设计命中、引用合规和泄漏，不把它们混入原四例的台账命中率。

回溯用例必须经人工核对，`needs_review` 或 `alias_needs_review` 为 true 时正式评测会停止。当前四条用例已核对：原三例见 `reviews/T06_review.md`，police 的用例核对与 primary 调整见 `reports/T10b_incremental.md`、`reviews/T10b_review.md`。检索评测分别对人工核对与自动 QuerySpec 跑“原样 / 清空 suspected_motifs”两种设置，并报告联合标签 `gold_motifs` 与 critique 主标签 `gold_primary` 的命中。存储兼容字段 `gold_query_spec` 在报告中称为“人工核对 QuerySpec”。

端到端评测在仓库外临时目录运行，确认点自动采用推荐项；这一行为仅用于明确声明的评测模式。结果写入 `eval/results_<phase>_*.json`，对照报告见 `eval/results_v1.md`。原始工具记录可能包含 CCIE 数据，仅留在本地缓存；超时与写入失败单独报告，不能算作通过。`--phase repaired` 用于修复后的对照，当前评测数量小，不应外推为整体质量保证。

未指定 `--phase` 时默认使用修复后的 `repaired` 口径：`high/medium`、`medium/high` 都达到 medium，`low/medium` 则不计入。显式 `--phase baseline` 仅用于复现旧的单值严重度解析器与本轮修复前结果。

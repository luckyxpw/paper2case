# T00 脚手架

执行日期：2026-11-07（Asia/Shanghai）。工作区根目录已显式核对为 `.`。范围仅限 T00，尚未执行 T01 的下载、导入或选文。

## Done

- [x] 阅读 `AGENTS.md`、`docs/PLAN_v1.md`、`docs/CODEX_PROMPTS.md` 与人工维护的 taxonomy。
- [x] 初始化 Git，建立 PLAN §2 的目录。后续任务的实现、prompt、manifest 内容、查询端 Skill 和 MCP 配置留给对应任务；空目录以 `.gitkeep` 保留。
- [x] `.gitignore` 忽略 `data/raw/`、`cache/`、`kb/*.duckdb`（含 WAL）、`kb/index/`、`.env`、`.venv/` 和本地工具目录 `.tools/`。
- [x] 建立 Python 3.11 项目、`pyproject.toml`、`.python-version` 和 `uv.lock`。安装项目技术栈及两个 provider SDK，`uv sync` 与 `uv sync --locked` 均成功。
- [x] `config.py` 用 Pydantic 校验 YAML，提供 `config.yaml` / `config.example.yaml`。含 provider/model/temperature、`n_runs=3`、`max_chars=300000`、`min_ratio=90` 及全部项目路径。相对路径以项目根目录为基准，不受 shell 当前目录影响；配置不接受 API key 字段。
- [x] `taxonomy.py` 校验母题 ID 唯一、design 枚举及字段；`motifs_for("SSIV")` 返回 SSIV + IV + ANY，DID/IV 均包含 ANY 兜底。
- [x] `schemas.py` 实现 Evidence / DesignCard / ThreatCard / CritiqueCard / QuerySpec；另提供 ExtractionMeta、DesignExtraction、ExtractedThreat、ThreatExtraction、CritiqueExtraction。MotifId 枚举只从已校验 taxonomy 生成。
- [x] 校验卡片 ID 与所属论文/母题一致，证据非空、页码正数、agreement 在 [0, 1]；GEN-OTHER 必须有非空标签，SSIV 可以使用 IV 母题。保留引文的原始空白和字符，不做自动改写。
- [x] `python -m p2c schemas export` 已生成 10 份 JSON Schema 至 `specs/schemas/`；重复导出跳过内容相同的文件，支持 `--limit`、`--dry-run`。
- [x] `llm.py` 提供 OpenAI / Anthropic provider 抽象，由配置选择；发送 JSON Schema 并严格执行 Pydantic JSON 校验；首次失败后最多重试 2 次，总计最多 3 次，SDK 内部自动重试设为 0。
- [x] 按 SHA-256 缓存；成功缓存可跨 client 复用且先于 SDK/密钥初始化读取。缓存内容再次经过 Pydantic 校验；缓存损坏时报错，不静默重复付费。
- [x] 每次 provider 尝试写 `usage.jsonl`，含失败/截断/拒绝输出的用量；接口异常无法获得 token 时记录 null，不伪造为 0。缓存命中不重复写入付费用量。异常只记录类型，不记录可能包含密钥的 SDK 异常文本。
- [x] Typer 入口提供 `schemas, ccie, text, extract, kb, serve, eval`。所有执行入口支持 `--limit N` / `--dry-run`。未来任务占位命令 dry-run 返回成功，真实执行明确返回退出码 2，避免误报完成。
- [x] 单测使用 mock，禁止真实 HTTP/LLM 调用；覆盖 taxonomy、Schema 导出/约束、配置路径、CLI、缓存、重试、usage 和两个 SDK 的请求参数。
- [x] 最终验证 74 项测试全绿；全部技术栈依赖可导入，10 份导出 Schema 通过 JSON Schema Draft 2020-12 结构检查；受保护文件 SHA-256 与实现前一致。

## Stats

| 项目 | 结果 |
|---|---|
| Python | 3.11.18，项目内 `.venv/` |
| uv | 0.13.7，项目内 `.tools/bin/uv.exe` |
| uv 锁定/同步包数量 | 61，含本项目 |
| taxonomy 母题 | 37 = DID 15 + IV 14 + SSIV 7 + ANY 1 |
| 查询分面可用母题 | DID 16；IV 15；SSIV 22 |
| JSON Schema | 10 份 |
| 最终 pytest | 74 passed in 38.27s |
| 真实 LLM 请求 / 真实 token / 模型费用 | 0 / 0 / 0；未发送论文或调用模型 |

LLM 的 token 数仅在 mock 测试中使用构造值检验记账，不作为真实消耗。

## Samples

以下为确定性的代码/结构样例，无论文数据、无虚构科研结果，本任务不涉及随机抽样。

`ThreatExtraction` 的顶层结构是 `{"threats": [...]}`；无明确威胁时允许 `{"threats": []}`。每条非空威胁必须提供真实 taxonomy 中的 `motif_id`，不能返回任意字符串。GEN-OTHER 不提供标签时校验失败。

`motifs_for("SSIV")` 包含 `SSIV-SHARES`、`SSIV-SHOCKS`、`IV-EXCLUSION`、`IV-WEAK`、`GEN-OTHER`；不包含 DID 母题。

缓存协议：

```text
sha256(model + effective_system + user + canonical_json(original_pydantic_schema))
cache/llm/<hash>.json
cache/llm/usage.jsonl
```

`effective_system` 为原始 system 文本加确定性的 provider、temperature、max_tokens、run_id 元信息。相同调用与 run_id 复用缓存；不同 run_id 对应独立抽取，避免 T03 的三次运行互相命中。模型、provider、文本、Schema 或采样参数改变均会产生不同缓存。

`usage.jsonl` 字段包括 created_at、request_hash、provider、model、run_id、attempt、success、error_type、input_tokens、output_tokens、cache_read_input_tokens、cache_creation_input_tokens。API 异常的 token 为 null；OpenAI 的缓存读取 token 是其输入 token 的子集；Anthropic 的 cache_read/cache_creation 为 SDK 单列字段，后续估价时应按 provider 解释，不能直接混合相加。

## Failures

- 初始机器仅可见全局 Python 3.12，PATH 中未找到 uv。已用现有 Python 将 uv 安装到本项目 `.tools/`，再用 uv 下载项目内 Python 3.11 并创建 `.venv/`，未修改全局 PATH 或其他项目环境。
- PowerShell profile 会将启动目录切换到其他项目；首次只读检查因此未找到项目文件。后续使用无 profile 的 PowerShell，并在命令内显式 `Set-Location -LiteralPath '.'`。所有写入均在已核对的工作区内。
- `llm.model` 有意留空。加载配置、CLI、Schema 和全部 mock 测试均可运行；真实 LLM 请求会在调用前提示配置模型，不替用户选择付费模型。
- 机器未配置 Git user.name / user.email。本次提交使用命令级 `Codex <codex@localhost>` 身份，不修改用户全局 Git 配置。

## Deviations

- QuerySpec 在 PLAN §8 的字段之外增加 `exclude_paper_ids: list[str] = []`，承接 PLAN §7/§9 已要求的防泄漏参数，避免查询结构丢失排除条件；未实现检索逻辑。
- 抽取响应只包含论文内容；card_id、paper_id、source、extraction_meta、agreement 等由未来抽取/聚合代码补齐。ThreatExtraction 不要求 LLM 生成多次抽取后的 agreement。
- Provider 传输 Schema 将不共同支持的格式/长度/数值约束写入 description，并把对象字段设为 required（可空字段仍接受 null）；返回后使用原始 Pydantic 模型严格校验全部约束。导出的领域 JSON Schema 保留完整约束。
- 本地 uv 的引导安装使用现有 Python/pip，仅安装工具到被忽略的 `.tools/`；项目依赖由 uv 管理，未使用全局 pip 安装项目依赖。

API 结构对照了 [OpenAI 官方 Structured Outputs 文档](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=responses)与 [Anthropic 官方 Structured outputs 文档](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)。OpenAI Docs 技能仅用于接口核对。两个 SDK 的已安装接口也已检查；真实账号下的模型可用性未验证。

## Open questions

1. T01 的 `ccie_light` 来源没有 PDF 页码/逐字证据，而 PLAN §4.1 要求 DesignCard 至少一条 Evidence，并要求 extraction_meta.model。T00 按原规格保留严格约束。进入 T01 时需由审查方明确轻量卡的证据/来源约定；不能把元数据片段伪装为已核验的论文原文。
2. 实际抽取前需选定 `llm.provider`、`llm.model`，并在环境变量中配置对应密钥。当前没有真实调用，因此不报告模型成本或效果估计。

## How to verify

在 PowerShell 中执行（本机 uv 未加入 PATH，因此使用项目内工具的明确路径）：

```powershell
Set-Location -LiteralPath '.'
$env:UV_CACHE_DIR = '.\.tools\uv-cache'
$env:UV_PYTHON_INSTALL_DIR = '.\.tools\python'
$env:UV_PYTHON_BIN_DIR = '.\.tools\bin'
& '.\.tools\bin\uv.exe' sync --locked
& '.\.venv\Scripts\python.exe' -m p2c --help
& '.\.venv\Scripts\python.exe' -m p2c schemas export
& '.\.venv\Scripts\python.exe' -m p2c schemas export --limit 2 --dry-run
& '.\.venv\Scripts\python.exe' -m p2c ccie --limit 10 --dry-run
& '.\.venv\Scripts\python.exe' -m pytest -q
git status --short
```

装有 uv 的其他机器可直接 `uv sync --locked` / `uv run python -m pytest -q`。本地 `.tools/` 和 `.venv/` 不提交。

受保护的原始文件 SHA-256（实现前记录，最终核验必须相同）：

```text
docs/PLAN_v1.md:
82ff75cc55906ef40fecf07a954cdd8931297d0d9ce2c9f2619dd83050e7aae6
specs/threat_taxonomy_v1.yaml:
3db04ae990cfddaa90ebd9eef115bc0164a2333670db190430f0727555123f8a
```

除授权生成的 `specs/schemas/*.json` 外，未更改任何 specs 内容，也未修改 PLAN。

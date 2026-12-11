# Paper2Case v1 规格（一周版）

## 0. 范围

| 项 | v1 做 | v1 不做（v2+） |
|---|---|---|
| 设计类型 | DID（含交错/事件研究/连续处理）、IV（含 shift-share，记为 SSIV） | RDD、RCT、合成控制、结构估计 |
| 自建语料 | 100–150 篇（见 §3） | 扩库 |
| 卡片 | 论文设计卡、威胁—应对卡、批评卡（仅正式发表的 Comment/Reply）、基率表 | 变异来源卡、引用图、引用批评 |
| 检索 | A 同题先例、B 同构威胁、D 基率惯例、grep 兜底 | C 变异来源、E 反例与批评（v1 仅在 `get_card` 中附带已关联批评卡） |
| 查询端 | 运行时无关：同一份 Skill + 本地 MCP server，**Codex CLI 和 Claude Code 都能用**（见 §1.5） | Web 前端 |
| 使用门槛 | 本机装有 Python/uv，以及 Codex 或 Claude Code 二者之一；**不需要 API key**。执行层另需 Stata 17+（没有 Stata 时流程止于台账和 do-file） | — |
| 外部数据 | CCIE（Causal Claims in Economics）：轻量设计卡 + 方法使用基率 + prompt 模板 | OpenAlex / Semantic Scholar |
| 执行层 | **v1 做（见 §8.5）**：方案定稿 → 数据清单 → 用户放入数据 → 用模板生成 Stata do-file，批处理运行 → 结果自动判定并回填台账 | 交互式 Stata 会话、无 Stata 时的 Python 执行（StatsPAI）、仅有 R 实现的方法（如连续 DID 的 contdid） |

## 1. 分工与工作流

- **Codex**：按 `docs/CODEX_PROMPTS.md` 的 T00–T07 逐个执行，每个任务交付代码 + 测试 + `reports/Txx_*.md` + commit。
- **Claude Code**：审查每份报告和 diff，对照 §10 验收标准给出“通过 / 需修改（附具体修改指令）”。
- **用户**：选文、放 PDF、核对 Comment/Reply 清单和评测用例，在 GATE 处放行，并把审查意见转交 Codex。

循环：`Codex 执行 Txx → 报告 → 用户把报告交给 Claude 审查 → 修改意见交回 Codex → 通过后进入下一任务`。

## 1.5 运行时适配（Codex / Claude Code）

**目标**：使用者本机只要装了 `codex` 或 `claude` 其中一个，就能完成查询，也能自己扩充知识库，不需要任何 API key。

### (a) 离线抽取：LLM 后端可以是本机 CLI
`llm.provider ∈ {codex_cli, claude_cli, openai, anthropic, deepseek}`，**默认 `codex_cli`/`claude_cli`**（按本机检测到哪个），API 三种作为可选项保留（deepseek 于 2026-11-26 按用户要求加入，走 strict function calling，见 reviews/T18_pre_review.md）。
- 通过子进程调用无头模式。claude 用 `claude -p`，codex 用 `codex exec`。论文文本经 stdin 或临时文件传入，要求按 JSON Schema 输出（各 CLI 的结构化输出参数可能是 `--json-schema` / `--output-schema`），返回后照样用 Pydantic 校验和缓存。
- **具体参数以本机 `--help` 为准**，不要凭记忆写死；检测到的 CLI 版本要记入 usage.jsonl 和报告。
- **隔离**：子进程的 cwd 设为空的临时目录，禁用工具（只读或无工具、不联网），并且不加载项目指令。原因是本仓库的 AGENTS.md 是开发规则，不能混进抽取 prompt。
- CLI 后端不接受 temperature，忽略这一项即可，默认采样本身有随机性，3 次运行的 agreement 仍然有效。有 token 用量就记录，拿不到记 null。
- 订阅有限流：`llm.max_concurrency` 对 CLI 后端默认 2；遇到限流按退避重试，计入重试次数。

### (b) 查询端：一条命令安装到用户级
`python -m p2c install --target {claude,codex,both} [--scope user|project]`，**默认 user 级**：
- 注册 MCP server（stdio，命令是 `uv run --project <repo> python -m p2c serve`）。Claude Code 写入用户级 MCP 配置；Codex 写入 `~/.codex/config.toml` 的 `[mcp_servers.paper2case]`，或调用 `codex mcp add`。以本机版本的文档或 `--help` 为准。
- 安装 Skill：**单一来源** `agent/skills/paper2case/SKILL.md`，采用 Agent Skills 通用格式（frontmatter 只有 name、description，正文是 Markdown），复制或链接到 Claude Code 和 Codex 各自的 skills 目录。如果所装 Codex 版本不支持 skills，退而写入 `~/.codex/AGENTS.md` 中的一段指令，或生成 `codex` 的 prompt 文件。
- 提供 `python -m p2c doctor`：检测 CLI 是否存在及版本、MCP 是否已注册、Skill 是否已安装、kb 是否存在。
- **默认 user 级的原因**：使用者在自己的研究目录里用这个 agent，不在本仓库里用，这样就不会读到本仓库给开发用的 AGENTS.md。

### (c) Skill 文本必须与运行时无关
- 不能依赖任何一方特有的工具名（例如 AskUserQuestion）。确认点统一写成“输出当前结果和选项，然后**停止，等待用户回复**”。
- 只依赖 MCP 工具、读写文件和普通对话；台账一律写到当前工作目录的 `paper2case_outputs/`。

### (d) 知识库分发
- 自建卡片（`kb/cards_*.parquet`）随仓库发布，使用者无需重新抽取就能查询。启动 MCP 时如果发现 `kb.duckdb` 不存在，就自动 `kb build`（不调 LLM）。
- ~~CCIE 轻量卡不随仓库分发（许可证不明）~~（2026-11-21 用户决定改为随仓库发布）：项目为非营利开源，CCIE 轻量设计卡 `kb/cards_design_ccie.parquet` 与方法使用基率 `kb/base_rates_method.parquet` 随仓库发布，README 写明数据来源（固定 commit）、原作者引用与“如原作者要求即移除”的说明。CCIE 原始下载文件（`data/raw/ccie/`）和含原始片段的本地审计报告仍不进 git。`python -m p2c ccie` 保留，用于本机刷新或重建。

## 2. 目录结构

```
paper2case/
  AGENTS.md
  pyproject.toml
  configs/config.yaml               # llm.provider / llm.model / n_runs / 路径 / 阈值
  specs/threat_taxonomy_v1.yaml     # 人类维护
  specs/schemas/*.json              # 由 schemas.py 生成
  docs/
  data/
    manifest/papers_v1.csv          # 人类维护（Codex 提供候选生成脚本）
    manifest/comment_pairs_v1.csv   # 人类维护
    raw/pdfs/  raw/ccie/            # 不进 git
    text/<paper_id>.jsonl           # 按页切分的文本
  prompts/design_system.md  threats_system.md  critique_system.md
  src/p2c/
    __main__.py  config.py  schemas.py  taxonomy.py  llm.py  textutil.py
    ingest/ccie.py  ingest/pdf2text.py  ingest/candidates.py
    extract/design.py  extract/threats.py  extract/critique.py  extract/aggregate.py  extract/evidence.py
    kb/build.py  kb/base_rates.py
    retrieval/common.py  a_same_question.py  b_isomorphic.py  d_base_rate.py  grep.py
    server/mcp_server.py
  kb/                               # parquet 卡片 + kb.duckdb
  cache/llm/
  eval/cases_v1.jsonl  eval/run_eval.py
  outputs/                          # 查询端生成的威胁台账
  reports/
  tests/
  agent/skills/paper2case/SKILL.md  # Skill 单一来源（运行时无关），由 p2c install 分发
  src/p2c/install.py  src/p2c/llm_cli.py   # 运行时适配（§1.5）
```

## 3. 语料与选文（目标约 130 份文档）

`data/manifest/papers_v1.csv` 的列：
`paper_id, role, design, title, authors, year, venue, doi, pdf_path, ccie_paper_id, notes`

- `role ∈ {method, original, comment, reply, applied}`
- `design ∈ {DID, IV, SSIV}`
- `paper_id` 统一用 `<firstauthor><year><shorttitle>` 的 slug，例如 `card1994minwage`

| 组 | 数量 | 用途 | 来源 |
|---|---|---|---|
| S1 方法论文 | 约 25 | 通用威胁卡（`card_kind=generic`），母题的权威表述 | taxonomy 里的 refs |
| S2 Comment/Reply 组 | 8–10 组（约 25 份） | 批评卡 + 由 comment 提出的威胁卡；同时作回溯评测 | 下表 |
| S3 应用论文 | 约 80（DID 40 / IV 25 / SSIV 15） | 实例威胁卡（作者自述的威胁与应对） | CCIE 候选 + 人工挑选；优先用有公开全文的 WP 版本 |

**S2 种子清单（需用户逐条核对出处与年份后再填入 `comment_pairs_v1.csv`）**

| 原文 | 批评 | 回复 | 设计 | 预期母题 |
|---|---|---|---|---|
| Card & Krueger (1994, AER) 新泽西最低工资 | Neumark & Wascher (2000, AER) | Card & Krueger (2000, AER) | DID | DID-MEASUREMENT, DID-CONTROL-CHOICE |
| Levitt (1997, AER) 选举周期与警力 | McCrary (2002, AER) | Levitt (2002, AER) | IV | ANY-DATA-ERROR, IV-WEAK |
| Hoxby (2000, AER) 河流与学区竞争 | Rothstein (2007, AER) | Hoxby (2007, AER) | IV | ANY-DATA-ERROR, IV-SPECIFICATION-SEARCH |
| Acemoglu, Johnson & Robinson (2001, AER) | Albouy (2012, AER) | AJR (2012, AER) | IV | ANY-DATA-ERROR, IV-WEAK, IV-EXCLUSION, IV-INDEPENDENCE |
| Miguel, Satyanath & Sergenti (2004, JPE) 降雨与冲突 | Ciccone (2011, AEJ: Applied) | Miguel & Satyanath (2011, AEJ: Applied) | IV | IV-INSTRUMENT-SPEC, ANY-DYNAMICS |
| Donohue & Levitt (2001, QJE) 堕胎与犯罪 | Foote & Goetz (2008, QJE) | Donohue & Levitt (2008, QJE) | DID（面板） | ANY-DATA-ERROR, DID-MEASUREMENT, DID-INFERENCE |
| Kearney & Levine (2015, AER) *16 and Pregnant* | Jaeger, Joyce & Kaestner (2020, JBES) | Kearney & Levine (2020, JBES) | IV/SSIV 类 | IV-EXCLUSION, DID-PT-TREND |
| Dube, Lester & Reich (2010, REStat) | Neumark, Salas & Wascher (2014, ILR Review) | Allegretto, Dube, Reich & Zipperer (2017, ILR Review) | DID | DID-CONTROL-CHOICE |

`comment_pairs_v1.csv` 的列：`pair_id, original_paper_id, comment_paper_id, reply_paper_id, design, expected_motifs, verified_by_user(bool)`

## 4. 卡片 Schema（`src/p2c/schemas.py`，Pydantic v2）

公共结构 `Evidence`：`{quote: str (原文逐字), page: int | None, verified: bool, origin: paper_text | ccie_snippet}`
- `origin=paper_text`（默认）：page 必填，参与证据核验。
- `origin=ccie_snippet`：仅用于 `source=ccie_light` 的卡片，quote 取自 CCIE 的 claim_snippets；page 为 None，verified 恒为 False，**不计入证据通过率**。
- `source=ccie_light` 的 DesignCard 允许 evidence 为空（CCIE 无可用片段时）；extraction_meta 填 `model="external:ccie"`、`run_id="ccie_eo4"`。`source=self` 的卡片仍要求至少 1 条 paper_text 证据。

### 4.1 DesignCard
```
card_id            "D:<paper_id>"
paper_id, source   source ∈ {self, ccie_light}
title, authors[], year, venue, doi?, ccie_paper_id?
research_question
x_concept, y_concept            # 处理/结果的概念层表述（不是变量名）
x_variable, y_variable          # 具体度量
x_jel[], y_jel[]                # self 卡必填（各 1–3 个 3 位 JEL，如 J31）：论文印有 JEL 时优先采用，否则由 LLM 推断；ccie 卡用 CCIE 映射
jel_source         ∈ {paper, inferred, ccie}
unit_of_analysis, sample_scope  # 国家、时期、层级
design             ∈ {DID, IV, SSIV}
design_subtype     自由文本 + 建议值：canonical_2x2 / staggered / event_study / triple_diff / continuous_treatment /
                   judge_iv / geographic_iv / weather_iv / historical_iv / bartik / immigrant_enclave / other
variation_source   文字描述（v2 归一成变异来源卡）
main_spec          方程或文字；含固定效应、聚类层级
key_result         方向 + 量级（文字）
evidence[]         ≥1 条
extraction_meta    {model, run_id, created_at}
```

### 4.2 ThreatCard（威胁—应对卡，核心）
```
card_id            "T:<paper_id>:<motif_id>[:n]"
paper_id, design
card_kind          ∈ {generic (方法论文), instance (应用论文/原文)}
motif_id           ∈ taxonomy 枚举 ∪ {GEN-OTHER}
layer              ∈ {estimation, inference, identification, unknown}；**由代码按 motif_id 从 taxonomy 填写，不让 LLM 生成**
                   （GEN-OTHER 为 unknown）
motif_other_label  当 GEN-OTHER 时必填
threat_statement   本文语境下的具体威胁（1–3 句）
mechanism          为什么会偏误；bias_direction ∈ {upward, downward, ambiguous, inference_only, unknown}
raised_by          ∈ {authors, comment, method_paper}
response_type      ∈ {diagnostic_test, robustness_check, alternative_estimator, alternative_design,
                      sensitivity_bound, argument_only, acknowledged_not_addressed, not_addressed}
response_detail    具体做了什么（检验名、结果）
response_outcome   ∈ {passed, mixed, failed, na}
severity           ∈ {high, medium, low}；severity_rationale（1 句）
data_requirements  做该应对需要什么数据
evidence[]         ≥1 条
agreement          k/n（多次抽取中该 motif 出现的次数）
```
严重度判定标准（写进 prompt）：
- **high**：如果威胁成立，会改变结论的符号或显著性，而且论文没有有效应对；
- **medium**：只影响量级，或只做了部分应对；
- **low**：已用标准诊断处理，并且通过了。

### 4.3 CritiqueCard
```
card_id            "C:<comment_paper_id>"
target_paper_id, critique_paper_id, reply_paper_id?
critique_type      ∈ {comment, reply, rejoinder}
venue, year, authors[]
motif_ids[]        批评涉及的母题
critique_summary   2–4 句
verdict            ∈ {overturned, weakened, survives, disputed}   # 依据 comment+reply 的综合判断
evidence[]
```
另外，comment 文档还要额外运行一遍 §5.2 的威胁抽取，生成 `raised_by=comment` 的 ThreatCard，`paper_id` 记为**被批评的原文**。

### 4.4 基率表（`kb/base_rates.parquet`，由卡片聚合，不调 LLM）
- `threat_rates`：`design × motif_id × field(JEL 首字母，可空) × as_of_year` → `n_papers_design, n_papers_with_motif, share, share_unaddressed, severity_dist, n_critiques`
- `method_usage`（来自 CCIE）：`design × field × period(5 年)` → `n_papers, share_of_empirical_papers`
- 每一行都要带 `source` 和 `n`；当 `n < 10` 时 `small_sample=true`。

## 5. 抽取流水线

### 5.1 文本
用 PyMuPDF 按页切分，写成 `data/text/<paper_id>.jsonl`（`{page, text}`），默认上限 `max_chars=300000`。正文 + 附录都保留，因为威胁和稳健性分析常常放在附录里。参考文献部分打上标记，送给 LLM 时剔除。

### 5.2 抽取阶段
| 阶段 | 输入 | 运行次数 | 输出 |
|---|---|---|---|
| design | 原文/应用论文 | 1 | DesignCard |
| threats | method/original/applied/comment | `n_runs=3` | 每次运行返回威胁列表 → `aggregate.py` 合并 |
| critique | comment + reply 成对输入 | 1 | CritiqueCard |

- **按阶段设置采样参数**：在 config 中为 design/threats/critique 分别配置 `temperature` 和 `max_tokens`。design 和 critique 用 0；threats 用 0.7，否则 3 次运行几乎相同，agreement 过滤就失去意义。temperature 允许设为 `null`，表示用 provider 默认值，因为部分推理模型不接受 temperature。threats 阶段的 `max_tokens` 至少 16000。
- Prompt 结构参考 CCIE 的 stage1/stage2：先要求详尽陈述，再给出严格的 JSON 枚举；要求逐字引用原文并给出页码；只能抽取作者或批评者**明确写出**的内容。
- **聚合（v3 混合规则）**：
  - **保留门槛**看母题层面：该 motif 在 ≥2/3 轮中出现，且至少有一条引文通过核验；
  - **同一 motif 内拆卡**看语句层面：语句簇在 ≥2 轮出现的，各成一张卡；没有任何语句簇达到 2 轮时，取证据最好的那个簇作为该 motif 的唯一一张卡（agreement 取母题频率，另存 statement_support_runs=1 作标记）；
  - 其余只在单轮出现的语句簇，以及母题只在 1 轮出现的情况，进入 `cards_threat_lowconf.parquet`；
  - motif_support_runs 与 statement_support_runs 两个字段都保留。
- **证据核验** `evidence.py`：引文规范化（空白、连字符、引号）后，与对应页 ±1 页的文本做 `rapidfuzz.partial_ratio`，≥90 视为通过。通过率要写进报告。
- **方法论文**（`card_kind=generic`）：抽的是“该母题的一般机制 + 推荐诊断与应对”，`response_*` 字段描述推荐做法。

### 5.3 CCIE 导入（不调 LLM）
1. 下载 `analysis_data/core/paper_level/stage1_paper_metadata.parquet` 和 `analysis_data/core/graph_aggregated/*.parquet`，**先输出数据字典**（列名、类型、示例、缺失率）。
2. 过滤 `causal_inference_method ∈ {DID, IV, Event Study}`、edge overlap ≥ 4 的边。Event Study 并入 DID，并标记 `subtype=event_study`。
3. 判定 SSIV：对 `sources_of_exogenous_variation`、`causal_identification` 做正则匹配
   `bartik|shift[- ]share|industry (mix|composition|shares)|exposure design|share[- ]weighted|enclave`。
4. 按论文聚合成轻量 DesignCard（`source=ccie_light`），x/y 取该论文前 3 条边的 cause/effect。
5. 生成 `method_usage` 基率。
6. 用标题与自建语料去重：`token_set_ratio ≥ 92` 且年份差 ≤ 3 → 回填 `ccie_paper_id`，检索时优先返回自建卡。

## 6. 知识库
`kb/build.py` 把所有 parquet 装入 `kb/kb.duckdb`，表包括：
`design_cards, threat_cards, critique_cards, base_rates_threat, base_rates_method, papers`。
同时构建 bm25s 索引，存放在 `kb/index/a/` 和 `kb/index/b/`。

## 7. 检索与 MCP 接口（`server/mcp_server.py`）

所有工具都支持 `as_of_year: int | None`（只返回年份 ≤ 该值的卡片）和 `exclude_paper_ids: list[str]`。这两个参数是回溯评测防泄漏的硬要求。

| 工具 | 签名要点 | 逻辑 |
|---|---|---|
| `list_taxonomy(design)` | 返回母题列表 | 供 Claude 把假设映射成 motif_id |
| `search_same_question` (A) | `x, y, x_jel[], y_jel[], design?, expansion_terms[], k=30` | 在 RQ+x+y+variable+关键词上算 BM25（归一化），加 `0.3·jel_match(x)`、`0.3·jel_match(y)`、`0.1·design_match`；JEL 前 3 位匹配记 1，前 2 位记 0.5。自建卡和 CCIE 卡合并排序，结果里标注 source |
| `search_isomorphic_threats` (B) | `design, motif_ids[], threat_text, query_fields[](JEL 首字母), cross_field_quota=0.3, k=30` | 设计分面：DID→{DID}；IV→{IV}；SSIV→{SSIV, IV}。命中 motif_ids 时 +1.0；在 threat_statement+mechanism+response_detail 上算 BM25。**跨领域配额**：前 k 条中至少 `ceil(k·quota)` 条来自 query_fields 之外的领域（库里有的话）。每条结果附带 `linked_critique_ids` |
| `get_base_rates` (D) | `design, motif_ids?, field?` | 查表，返回 threat_rates + method_usage + small_sample 警告 |
| `get_card(card_id)` | — | 完整卡片 + 证据 + 已关联批评卡（v1 版本的 E） |
| `grep_kb(pattern, card_types[], k=20)` | — | 在所有文本字段上做正则匹配，作为兜底 |

返回 compact JSON：每条结果只放判断所需的字段，全文用 `get_card` 取。LLM 重排在查询端由 Claude 完成，**MCP server 内不调 LLM**。

## 8. 查询端 Skill（`agent/skills/paper2case/SKILL.md`，Codex 和 Claude Code 共用，遵守 §1.5(c)）

下文的“确认 ①②③”一律实现为：输出结果和选项，然后停止，等待用户回复。

1. **查询理解**：把用户想法拆成 QuerySpec
   `{x_concept, y_concept, x_jel_guess[], y_jel_guess[], design, design_subtype, variation_source, unit, sample, suspected_motifs[], expansion_terms[], as_of_year?}`。
   接着写出理想实验，并做差距诊断（用户设计与理想实验之间差在哪里，对应哪些母题）。→ **确认 ①**
2. **检索**：调 A、B、D。如果 A 或 B 的结果少于 5 条，或得分都偏低，调 `grep_kb` 兜底。
3. **重排**：A 和 B 分栏重排，各取 top 8。B 按“威胁机制同构”而不是“话题相似”排序，并保留跨领域条目；每条用一句话说明相关性。
4. **判断**：
   - **需重构**：存在 high 严重度的 **identification 层**母题，而且在用户的数据或设计条件下，没有可行的设计层应对（换对照组、DDD、更外生的变异来源等），敏感性界定的结果也会推翻结论；
   - **可修补**：存在 high/medium 威胁，但都属于 estimation/inference 层（换估计量、换推断方法即可），或者是有标准应对可用的 identification 层威胁；
   - **可行**：其余情况。
   - 输出时按 layer 分组，并明确告诉用户：estimation/inference 层的问题换方法就能解决；identification 层的问题新估计量（如 csdid）解决不了。
   每条论断都要引用 card_id。
5. **修正方案**：从换设计、换变量、换问题三个方向各给 0–2 个方案。→ **确认 ②**
6. **威胁台账**：写入 `outputs/ledger_<slug>.md`。表格列为
   `母题 | 层(layer) | 具体威胁 | 机制/偏误方向 | 严重度 | 基率(n) | 先例卡片 | 建议应对(检验/包名) | 所需数据 | 状态`。→ **确认 ③** 后定稿。

规则：只能引用工具返回的卡片；没有卡片支撑的推断要标“[推断]”；基率 `small_sample` 时必须提示。

## 8.5 执行层：方案定稿 → 数据 → Stata 自动执行（v1 新增）

### 设计原则
- **执行器做薄，不依赖第三方 MCP**：核心路径用自带的批处理运行器 `p2c stata run <do>`（Windows 为 `StataMP-64.exe /e do x.do`，mac/Linux 为 `stata-mp -b do x.do`），只负责运行和解析 log，大约 100 行代码。理由：
  - 各种 Stata MCP 底层都是这么做的；
  - 批处理在 Codex 和 Claude Code 里表现一致；
  - 避开第三方项目的版本漂移和 AGPL 许可证问题。

  第三方 Stata MCP（如 SepineTam/mcp-for-stata、tmonk/mcp-stata）**只作为可选增强**，用户想交互式探索数据时自行安装，`p2c doctor` 可以检测到。
- **诊断代码来自模板，不让 LLM 自由发挥**：每个诊断都是 `specs/diagnostics_v1.yaml` 中登记过的、经模拟数据验证的 do-file 模板。agent 只负责选模板、填参数。模板覆盖不到时，agent 可以手写 do-file，但结果必须标注“[非模板]”，不参与自动判定。
- **结果由代码判定，LLM 只负责解读**：每个模板把结果写入标准化的 `results/<diag_id>.csv`，列为 `diag_id, stat, value, se, p, ci_lo, ci_hi, n, note`。`pass_rule` 由 Python 计算，LLM 只负责解读，并决定是否调整严重度。
- **不改动用户的原始数据**：所有处理都在 `work/` 下的副本上进行。

### 流程（接在 §8 第 6 步之后）
7. **研究方案定稿**：根据台账和用户在确认 ② 中选定的修正方案，生成 `plan.json`（schema 见下）和 `data_request.md`（给用户看的数据清单：每个变量的角色、层级、频率、格式，以及一个样例行）。→ **确认 ④**
8. **数据接入**：用户把数据放进 `paper2case_outputs/<slug>/data/`（支持 .dta/.csv；SSIV 需要份额表和冲击表两张）。agent 生成并运行 `01_datacheck.do`，检查变量是否齐全、`isid unit time`、面板是否平衡、处理时点的分布、缺失率；然后给出“用户变量名 → 角色”的映射草稿。→ **确认 ⑤**
9. **执行与回填**：
   - 先运行 `00_setup.do`，检测缺失的 Stata 包并安装；
   - 然后依次运行 `10_main.do` 和各个 `2x_diag_*.do`；
   - `check_results` 按 pass_rule 判定，把台账中的“状态”列更新为 通过 / 未通过 / 待定，并附上数值；
   - 最后生成 `report.md`：主结果表（esttab）、各诊断结论、仍未解决的威胁，并明确写出“诊断通过不等于识别成立”。

### `plan.json`（Pydantic 模型 `AnalysisPlan`）
```
slug, design ∈ {DID, IV, SSIV}, design_subtype, estimand
roles: {unit, time, outcome[], treat | first_treat | dose, instrument[], endog, controls[], cluster, weight?,
        shares_file?, shocks_file?, share_vars?, shock_var?}
main: {template_id, params}                       # 例如 DID 交错处理 → did_cs
diagnostics: [{diag_id, motif_ids[], params, why}] # 每条必须对应台账里的一个母题
data_requirements: [{role, description, level, required}]
```

### 新增 MCP 工具（同样是纯函数加薄封装）
| 工具 | 作用 |
|---|---|
| `list_diagnostics(design, motif_ids[])` | 返回可用的诊断模板，以及它们覆盖的母题、所需角色、所需 Stata 包 |
| `render_do_files(plan_path)` | 校验 plan，再用模板生成 `do/` 下的全部 do-file |
| `run_stata(do_path, timeout)` | 批处理运行，返回退出状态、错误行（`r(###)`）和 log 摘要 |
| `check_results(workdir)` | 读取 `results/*.csv`，按 pass_rule 判定，回写台账 |

`p2c doctor` 增加检查项：Stata 可执行文件的路径和版本（可在 config 的 `stata.exe` 中指定；默认在常见安装目录和 PATH 中查找）。

### 输出目录
```
paper2case_outputs/<slug>/
  ledger.md  plan.json  data_request.md  report.md
  data/      # 用户放入，只读
  work/      # 处理后的副本
  do/        00_setup.do 01_datacheck.do 10_main.do 2x_diag_*.do
  logs/  results/
```

## 9. 评测（`eval/`）

`cases_v1.jsonl` 每条：
`{case_id, type: retro|own, idea_text, as_of_year, exclude_paper_ids[], gold_motifs[], gold_critique_card_id?, notes}`

- **回溯用例（8 条，对应 S2 各组）**：用 LLM 根据原文摘要和引言改写成“研究计划”口吻的 idea_text，去掉结果，不提批评；用户人工核对。`as_of_year` = 原文年份，`exclude_paper_ids` = 原文、comment 和 reply。
- **自有用例（3–5 条）**：用户自己的真实想法，没有 gold 标注，只做主观打分。
- **指标**：
  - B-recall@10：用 gold QuerySpec 和自动 QuerySpec 各跑一次，看 gold_motifs 是否进入前 10；
  - 端到端：`--runtime claude|codex`，分别用 `claude -p` / `codex exec` 无头模式跑 Skill（在 prompt 中声明“评测模式：确认点自动选推荐项”），生成台账后检查 gold motif 是否出现、且严重度 ≥ medium。两个运行时都要跑，并分别报告结果。
- **v1 目标**（指导性，不是硬门槛）：B-recall@10 ≥ 6/8；端到端 ≥ 5/8。

## 10. 任务与验收标准

| 天 | 任务 | 验收标准（审查时逐条核对） |
|---|---|---|
| D1 | **T00 脚手架** | `uv sync` 成功；`python -m p2c --help` 可用；schemas.py 能导出 JSON Schema；taxonomy 加载并校验（id 唯一、design 合法）；llm.py 缓存和用量记录有单测（mock） |
| D1 | **T01 CCIE 导入 + 候选清单** | 交付数据字典；报告列出 DID/IV/SSIV 轻量卡数量、年份/领域分布；随机抽 10 张卡贴进报告；SSIV 正则命中样例 20 条；method_usage 表生成；`candidates.py` 输出 S3 候选 CSV（含 title、year、design、CCIE 置信度），供用户挑选 |
| D2 | **T01b CLI 后端** | `llm_cli.py` 实现 codex_cli/claude_cli 两个 provider，满足 §1.5(a)；单测 mock 子进程（覆盖成功、非 JSON 输出、schema 不符时重试、超时、限流退避）；给出**真实冒烟测试**：用每个本机可用的 CLI 对 1 段 2 页的文本跑一次 DesignExtraction 并通过校验；报告记录 CLI 版本和实际使用的参数 |
| D2 | **T02 文本 + 设计卡** | pdf2text 处理全部已放入的 PDF，报告每篇的页数和字符数，并标出异常（扫描件、空文本）；design 抽取先 pilot 10 篇 → **GATE**；证据核验通过率 ≥ 90% |
| D3 | **T03 威胁卡** | pilot 10 篇（含 ≥3 篇方法论文、≥3 篇应用论文）→ **GATE**；报告每篇的母题分布、agreement 分布、GEN-OTHER 占比（< 15%）、证据通过率（≥ 90%）；附 10 张卡全文供审查。放行后跑全量 |
| D4 | **T04 批评卡 + 知识库 + 基率** | 每个 comment pair 都有 CritiqueCard，motif_ids 与 expected_motifs 的对照表写进报告；kb.duckdb 建成；base_rates 带 n 和 small_sample；有 `p2c kb stats` 命令 |
| D5 | **T05 检索 + MCP** | 5 个工具有单测（含 as_of_year/exclude 防泄漏测试、跨领域配额测试）；`p2c install --target both` 后，在**任意其他目录**启动 Codex 和 Claude Code 都能列出 6 个工具（附截图或命令输出）；`p2c doctor` 可用；报告附 3 个示例查询的原始返回 |
| D6 | **T06 Skill + 评测框架** | SKILL.md 按 §8 实现，不含任何运行时特有的工具名；在 Codex 和 Claude Code 中各手动跑通 1 个示例查询；cases_v1.jsonl 草稿交用户核对；`eval/run_eval.py` 能跑 B-recall，并支持端到端模式 |
| D7 | **T07 评测 + 修复 + 文档** | 交付评测结果表；失败用例逐条归因（抽取漏了 / 检索没召回 / 重排误判）；README 写明从零跑通的命令；打 tag `v1.0` |
| D3–D5 穿插 | **T08 诊断模板库**（不依赖知识库，利用 GATE 等待时间做） | 实现 `specs/diagnostics_v1.yaml` 的全部 core 诊断模板；每个模板在**已知真值的模拟数据**上运行，能恢复设定的效应，或正确检出植入的问题（例如植入预趋势后 HonestDiD 区间应覆盖 0）；`00_setup.do` 能检测缺失的 Stata 包并安装；`p2c stata run` 在本机 Stata 18 上跑通；报告附每个模板的 log 摘要 |
| D8 | **T09 执行层接入 Skill** | Skill 增加 §8.5 的步骤 7–9 和确认点 ④⑤；新增 4 个 MCP 工具，并有单测；用 mpdta（csdid 自带的示例数据）和一份模拟 SSIV 数据，在 Codex 和 Claude Code 中各端到端跑通一次：从研究想法到 report.md |

## 11. 任务报告模板（`reports/Txx_<name>.md`）
```
# Txx <名称>
## Done        做了什么（对应验收标准逐条打勾）
## Stats       关键数字（数量、通过率、token 用量/估算成本）
## Samples     随机样例（固定 seed）
## Failures    失败/异常清单及处理
## Deviations  与 PLAN 不一致之处及理由
## Open questions  需要人类/审查方决定的问题
## How to verify   审查方可直接运行的命令
```

## 12. v2 待办

（2026-11-18 审查方汇总：v1 已发布 v1.0；下列条目来自原 §12 和 T07–T10b 各审查文件中“记入 v2”的内容。）

**检索**
- C 路：变异来源卡与检索；E 路：独立检索与引用批评（Semantic Scholar 引文上下文）；OpenAlex 对齐与引用图。
- embedding 与 BM25 混合检索。
- B 路前 k 母题多样性：每篇论文每个母题最多 1 张卡，或采用 MMR 去重（T10b：同一母题的重复卡挤占前 10）。
- 不传 suspected_motifs 时 generic 方法卡检索不到；automatic QuerySpec 优于 reviewed 的原因待研究（T10）。

**语料与分类**
- 扩库至 1000+ 篇；RDD/RCT；引用批评卡（不再只收正式 Comment/Reply）。
- 领域优先级（2026-11-22 用户决定）：先扩充中国环境规制与产业政策、中国农业与农村经济两个领域的 DID/IV 实证论文（T16 候选清单起步）；用户决定收录中文期刊论文（《经济研究》《管理世界》《中国农村经济》等），目标与英文同等规模（每个领域约 20 篇中文）；用户可一次下载完，抽取时先试点 3–5 篇，通过 GATE 后再抽其余。卡片中参与检索的字段用英文，原文引文保留中文。
- 理清 IV-INSTRUMENT-SPEC 与测量效度之间的分类边界。

**执行层**
- DID-ANTICIPATION 改用基于公告日的模板判定，从 did_cs 的 rule_tests 中移除（T09-fix）。
- SSIV 冲击层面第一阶段的 IV-WEAK 判定规则与阈值（T09-fix）。
- 提速：用 pystata（Stata 17+ 官方 API）维持常驻会话，避免每个脚本都重启 Stata、重读数据；互相独立的诊断并行运行（须先检查 Stata 许可证允许的并发实例数，不默认开启）。
- 数据齐全时允许合并确认点 ④⑤（会减少一次用户确认，须用户拍板）。
- StatsPAI 作为没有 Stata 时的 Python 后端；可选接入第三方 Stata MCP 做交互式会话；连续 DID 等仅有 R 实现的方法；借鉴 IV Co-Scientist 的“提出—批评”模式生成工具变量候选。

**性能与平台**
- 查询端耗时主要来自 AI 往返：Claude 端 8–12 分钟以上，需减少 get_card 和确认点之间的往返。2026-11-22 用户自测 Codex 端每个确认点约 10–14 分钟。
- macOS/Linux 实测（v1 只在 Windows 上验证过）。

**评测**
- 回顾案例只有 4 例，需要扩充；主指标只在母题层面计命中，需要考虑逐条论证层面的评测。

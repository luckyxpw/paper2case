# T06 查询 Skill 与评测框架

## Done

已处理 reviews/T05_review.md。审查方文档已先单独提交：3bd5255（含待下载论文清单 DOCX 与审查记录）。本任务在用例核对 GATE 停下，未进入 T07。

- 单一来源 agent/skills/paper2case/SKILL.md：运行时无关的六步流程、三个普通对话确认点、必填双侧 JEL、A/B/D 与 grep 兜底、按 layer 判断、引用约束、小样本警告、固定台账目录。frontmatter 只有 name 与 description。
- install 支持用户/项目两种 Skill 分发、内容幂等、覆盖前备份；doctor 检查内容与源文件是否一致。已真实安装到两端用户级目录。
- B 的 generic 卡只按本次查询匹配母题和 taxonomy 适用性选择，不受来源论文 design 限制；instance 仍按设计过滤，年份与排除条件继续生效。
- eval/make_cases.py 只给 LLM 原文摘要/引言；批评、预期母题和 gold 标签不进入改写输入。gold 标签随后取实际 CritiqueCard。3 组 verified pairs 已生成。
- original/comment/reply 标题去除版本措辞后进行 token-sort/token-set 模糊匹配，并要求共享作者姓氏或显式清单别名；命中加入排除列表并待人工核对。完整 CCIE 元数据留在 cache/eval_aliases。
- eval/run_eval.py 支持 gold/自动 QuerySpec 的 B-recall@10 与两端 e2e；每次强制案例过滤条件。e2e 从台账表格读取 medium/high 行，不能用正文提及充数；按配置、输入与 KB 指纹断点续跑。
- 所有推理均通过 p2c.llm.LLMClient；新增工具可用的 CLI provider 与抽取 provider 分开，抽取仍禁止工具。运行目录位于仓库外。失败不会自动重复执行有副作用的 agent 回合。

## Stats

pytest：`371 passed`；Skill quick_validate 通过（Windows 以 -X utf8 执行）。
usage.jsonl：141 → 149；本任务 8 条网关事件，其中成功 5、失败 3。
已知计数合计：`{"input_tokens": 353175, "output_tokens": 46691, "cache_read_input_tokens": 372868, "cache_creation_input_tokens": 43240}`。超时调用的用量可能未知，不把未知写成零；两个 CLI 的 input/cache 口径不作跨端成本换算。订阅调用，无 API key；实际费用未作美元估算。
3 条草稿全部待审；三种正式评测入口均被 GATE 拦截。重跑 make_cases 三条均跳过，usage 行数不变。

## Samples

### 仓库外单例查询

同一人工构造 DID 想法：2010—2020 年地区分批采用职业培训补贴，拟用 TWFE 估计企业就业，关注趋势、提前反应与异质性。该单例用于安装/运行检查，不计入回溯评测成绩。

#### codex

状态：**completed**；耗时 0.39 秒；工作目录 `${LOCALAPPDATA}\Temp\p2c-query-skqoq2ht`。
原始机器摘要：`reports/T06_smoke_codex.json`；首次尝试摘要另见同名前缀 `_initial.json`。
首次真实 CLI 回合耗时 250.141 秒，状态 incomplete；上面的本轮耗时保留缓存回放/重试的实际口径。
artifact_writer=`runner_cache`，原生文件创建=False，cache=True。
实际必需 MCP 调用齐全=True；过滤违规=[]；JEL 传参违规=[]。
provider/selector/actual_model 分开报告：`{"provenance": {"provider": "codex_cli", "model_selector": null, "run_id": "T06_runtime_v1:codex:synthetic_did_v1"}, "default_model_selector": "gpt-6.1-sol", "actual_model": null}`。
对话结果摘要：判断为有条件可修补：交错 TWFE 和事件研究污染可用异质性稳健估计应对，但平行趋势、提前反应和政策时点选择仍是未解决的识别假设，不能仅靠 csdid 解决。未执行数据分析或敏感性界定，没有证据声称识别成立或结论已被推翻。已实际完成 MCP 检索与 get_card 来源核验；只读沙箱拒绝写入，因此所需三个文件均未创建，ledger_markdown 提供完整待保存台账正文。未找到可核验的直接同题先例，基率样本很小。
三个确认点：确认①：自动选择“按草稿检索（推荐）”；JEL 为研究主题猜测，保留当前 QuerySpec。；确认②：自动选择“采用有条件修补方案（推荐）”：改用异质性稳健分组—时间 ATT，核实对照支持、公告时间及政策采用机制；其他选项为保留原 TWFE 或先补齐制度与时间数据。；确认③：自动选择“按当前台账定稿（推荐）”；内容定稿，因只读沙箱未落盘；其他选项为修订台账。
台账 medium/high 母题（仅检查解析，不计算正式成绩）：ANY-BAD-CONTROLS, DID-ANTICIPATION, DID-ES-CONTAMINATION, DID-INFERENCE, DID-PT-PRETEST, DID-PT-TREND, DID-SELECTION-TIMING, DID-TWFE-STAGGERED
实际台账：`${LOCALAPPDATA}\Temp\p2c-query-skqoq2ht\paper2case_outputs\study\ledger.md`。原始工具记录和完整输出仅存本机 cache/，避免分发 CCIE 行级返回。

#### claude

状态：**failed**；耗时 301.875 秒；工作目录 `${LOCALAPPDATA}\Temp\p2c-query-9h9e99km`。
原始机器摘要：`reports/T06_smoke_claude.json`；首次尝试摘要另见同名前缀 `_initial.json`。
首次真实 CLI 回合耗时 311.75 秒，状态 failed；上面的本轮耗时保留缓存回放/重试的实际口径。
失败原因：`LLM request failed after 1 attempts (497e3292d211): CLITimeout`；未宣称端到端通过。原始回合记录保留在 `.\cache\eval_runtime\85664978cfcc34c7`。

### 跨设计方法卡

IV / IV-EXCLUSION 查询实际召回：
```json
[
  {
    "card_id": "T:borusyak2025ssguide:IV-EXCLUSION",
    "source_design": "SSIV",
    "motif_id": "IV-EXCLUSION"
  }
]
```

### 待审用例

详见 reports/T06_cases_review.md 与 eval/cases_v1.jsonl。rainfall 排除列表明确包含 ccie-dp7081 及其元数据版本 ID。

## Failures

- rainfall 改写的第一次 CLI 返回被现有解析器分类为 CLIRateLimit，随后第二次成功。失败记录缺少具体诊断文本，因此不能进一步断言服务端原因。
- 原始改写篇幅过长，并扩展出诊断讨论；执行方删减为研究计划，保留 raw hash 与 post_edit 审计。生成 prompt 已收紧为短计划，不加入诊断或现代估计器。
- 初次引言分段器将编号列表/长脚注误作第二节，三条初稿实际输入只覆盖引言前段（物理页已如实保留）。已修正为短的单行章节标题并加入回归测试；对本地三篇重新选段的结束位置分别为物理第8、4、7页。现有计划经删改后仍待人工核对，没有冒充为用修正后的完整引言重新生成，也未追加推理调用。
- Codex 首轮完成真实 A/B/D、get_card 与台账 JSON，但未创建文件。模型将其解释为只读；独立写入探针实际返回的是命令在执行前被策略拒绝（blocked by policy），没有文件系统错误。未把模型解释当作操作系统只读的事实。
- 安全替代是由适配层把 Pydantic 校验后的数据序列化到固定三个文件，不执行模型生成代码；记录 artifact_writer。Codex 缓存回放验证了该路径，没有重跑已完成的检索。原生文件写入限制仍存在。
- Claude 首轮在 300 秒预算后超时，实际耗时 311.75 秒（包含结束进程树）；已读取 Skill、检索 A/B/D、核验卡片，并尝试归档大型 JSON。后续提示改用适配层直接归档真实工具返回，减少重复抄写。每轮实际结果见上述机器摘要，超时不计作通过。

Claude 第二轮仍在 300 秒预算后超时（301.875 秒），未取得完整结构化终答，不计为端到端通过。两轮均只跑人工单例，未触碰待审用例的正式评测。
重复试跑时首轮 Claude 原始 trace 被旧的固定文件名覆盖；首次机器摘要与工作目录保留，完整首轮 stdout 无法恢复。日志文件现改为唯一名称，后续回合不会覆盖已有记录。Codex 成功回合的完整 raw_output 仍在其网关缓存中。

## Deviations

PLAN §8 的旧 outputs 路径按 §1.5(c) 与审查意见统一为 ./paper2case_outputs/<slug>/。仅做 §8 的六步，未提前接入 T09 执行层。
回溯用例目前为已核验的三组，而非目标八组。没有自造其余论文用例或用户自有想法。
原生文件工具受限时采用结构化数据落盘，原生执行与适配层写入分别报告。跨运行时全流程实测的失败/超时如实保留。
当前 Codex 0.167.0-alpha.4.1 已验证支持用户级 .agents/skills，未更改全局 AGENTS.md。旧版不支持 skills 的替代安装仍未验证；本次安装对象不触发该退路。

## Open questions

GATE：请核对三个研究计划、gold QuerySpec、gold_motifs、工作论文年份以及 CCIE 别名。rainfall 的 gold 缺 ANY-DYNAMICS 是上游 CritiqueCard 的现状，未擅自增加。
Codex 原生写入策略与 Claude 运行时完成情况需结合上述记录判断；不能仅凭 MCP 连通性视为产品端到端全部通过。
本次不处理 T05 已列出的跨阶段抽取 checkpoint 指纹问题，也未修改 taxonomy 的测量有效性边界。

## How to verify

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m p2c install --target both --dry-run
.\.venv\Scripts\python.exe -m p2c doctor
.\.venv\Scripts\python.exe eval/make_cases.py --limit 3
.\.venv\Scripts\python.exe eval/run_eval.py --mode retrieval --dry-run
.\.venv\Scripts\python.exe eval/run_eval.py --mode e2e --runtime codex --dry-run
# 当前正式调用会被 GATE 拦截；仅在人工核对后移除 needs_review / alias_needs_review 标记。
# 冒烟会执行订阅 CLI；不要把未完成回合的重复调用当作免费重放。
.\.venv\Scripts\python.exe -m p2c eval --mode smoke --runtime codex --limit 1 --dry-run
```

### CLI 与官方依据

本机 codex exec --help / claude --help 先于实现核对：结构化输出、无头模式、工具限制、权限与用户设置来源均来自实际帮助；两端实际版本记录见 T06_install.json。
[Codex Skills](https://learn.chatgpt.com/docs/build-skills) 的用户 .agents/skills 与项目 .agents/skills；[Codex 非交互模式](https://learn.chatgpt.com/docs/non-interactive-mode) 的 JSON Schema 与 workspace-write；[Codex 权限](https://learn.chatgpt.com/docs/permissions)。
[Claude Skills](https://code.claude.com/docs/en/skills) 的用户/项目目录；[Claude 无头运行](https://code.claude.com/docs/en/headless) 的 -p、工具授权与结构化输出。本机版本的参数以 --help 为准，未启用需要 API key 的 bare 模式。
Skill 创建应用了 skill-creator；OpenAI 相关目录与参数查证应用了 openai-docs。

### 只读规格 SHA-256

```json
{
  "docs\\PLAN_v1.md": "e9f5001b843df72a3899be37ad99d43079b060ccab439ea65fae2c1524bd1ded",
  "specs\\threat_taxonomy_v1.yaml": "57a7a240a5832dcd0e553f398b913d03d99795492f55e9cdde39ed624c7b9ac8",
  "specs\\diagnostics_v1.yaml": "0c1d26285367defe694ccab1336c71a238484b0b8c17c8063e018124df4713fb"
}
```

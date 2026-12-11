# T12：设计建议模式与 idea_only 用例草稿（GATE：待审）

本轮已执行到 `reviews/T12_pre_review.md` 指定的“用例草稿”门禁。两份草稿均保持 `needs_review=true`、`alias_needs_review=true`；等待审查方在 `reviews/T12_cases_review.md` 核对后再实施正式评测。本轮没有调用 LLM、没有运行 Codex e2e，也没有计算正式 T12 分数。

## Done

- 已处理 `reviews/T11_fix2_review.md` 与 `reviews/T12_pre_review.md`。先以 `df81bc7`（`docs: T11-fix2 review, T12 pre-review`）单独提交审查方文件及 STATUS，执行方未修改审查正文或 STATUS。
- 完成前置 T11-fix3，单独提交 `87e1bd8`（`T11-fix3: venv clear, report encoding`）：README 的备用安装路线使用 `uv venv --clear`；按已存的测试 JSON 修复 T11-fix2 报告 Stats 第一行字面的问号乱码。三份同批文件的问号替代及 U+FFFD 检查均为 0。
- 依据本机 `uv help venv` 的 `--clear` 说明，在 `cache/T12/fix3_existing_venv/` 先创建 venv、写入模拟失败残留，再执行 `uv venv --clear --python <已有 Python 3.11> --no-python-downloads`。已有 venv 的重建退出 0，用时 0.25 秒，残留文件已移除；未重做完整联网安装。
- 产品 Skill 增加第 0.5 步：X、Y 齐全且设计未定、变异缺失/明显不可行或用户要求设计建议时触发；X/Y 缺失仍在确认①补齐，完整设计正常进入原流程。先不传 design 检索，再按设计和变异归类，逐候选检索威胁，保存候选并在确认⓪停下。
- 明确无依据变异及应用延伸标“[推断]”、CCIE 为未核验线索、IV/SSIV 排他性风险、覆盖不足原样提示及 v1 外设计边界。新增按需读取的 [候选文件格式](../agent/skills/paper2case/references/design-options.md)，约定候选、实际参数/返回卡片、推荐及选择记录。
- 同步更新 README、USAGE、终端流程图、Mermaid 与原生 SVG。图保持四阶段及两泳道，增加⓪支线和完整设计直通路径，原台账结束支线保留。独立 `.drawio`、主 SVG 与文档副本保留，两个 SVG 完全一致。
- 亲自查看 MuPDF 和 draw.io 最终 PNG：中文字形、⓪–⑤、文件名和箭头可读，无文字重叠或裁切；draw.io 中中文粗体层级正常。MuPDF 的中文后备字重限制仍存在，不把拉丁文字变粗等同于中文已变粗。
- 起草两份 `idea_only` 用例，审计原文及 CCIE 别名并做只读覆盖预筛；草稿未并入 `eval/cases_v1.jsonl`。检索排序、知识库、分类体系、诊断模板及既有四例均未修改。

项目根目录：**`.`**。主要交付为 [产品 Skill](../agent/skills/paper2case/SKILL.md)、[USAGE](../docs/USAGE.md)、[流程图源文件](../figures/usage_flow.drawio)、[SVG](../figures/usage_flow.svg)、[draw.io PNG](../figures/usage_flow_drawio.png)、[MuPDF PNG](../figures/usage_flow_mupdf.png)、[机器可读草稿](T12_idea_cases_draft.json)与[核验记录](T12_gate_verification.json)。

## Stats

| 检查 | 结果 |
|---|---|
| 全套 pytest | **442 passed，101.19 秒** |
| SVG / 台账解析定向回归 | 23 passed，8.20 秒 |
| Skill quick_validate / 候选 JSON 示例解析 | 通过 / 通过 |
| 原生 SVG 文字 / 粗体行 | 38 / 16 |
| SVG 尺寸 | 1136px × 1260px |
| foreignObject / switch / 警告文字 | 0 / 0 / 0 |
| 两份 SVG / 分支与直通路径 | 一致 / 通过 |
| 用例草稿 | 2；全部待审 |
| 本地 CCIE 图谱别名核查 | 46,014 篇去重论文 |
| 新 LLM 调用 / usage 条数 | **0 / 379** |
| 正式 T12 评分或 e2e | 未执行，受 GATE 约束 |
| 受保护文件及原四例 | SHA-256 未变 |

前置标签变更：本地 `v1.0.1` 从 `be0e044ba5829eedc82807aaa41dfa311b5ec6ec` 移到 T11-fix3 的 **`87e1bd8fef26ac371ff0d01f75c2de8b4676582b`**。T12 草稿提交不移动此标签；`v1.0` 保持 `5a9c8e72e4155a3cda23bae0fff79005ae83f19b`，尚未创建 `v1.1.0`。

## Samples：待核对的两份用例

**输入边界：**正式运行时只向模型提供 `idea_text` 及年度/排除过滤条件。下列原文身份、gold、样本核查、别名理由和覆盖预筛均为审查材料，不得传入模型；也不提供已填好设计的 gold QuerySpec。

### idea-immigration-wages

来源：Immigration and Inequality（2009），本地 `data/raw/pdfs/card2009immigration.pdf`，设计卡 `D:card2009immigration`。样本回查物理页：4, 18, 40, 41, 47。

候选研究描述（仅保留 X、Y、样本与背景）：

> 我想研究移民增加是否影响本地出生劳动者的工资水平和工资不平等。样本关注美国124个大都市区，计划结合1980、1990、2000年人口普查以及2005—2006年的调查资料，观察不同教育群体的劳动供给与工资。我还没有选定研究设计，请提出候选。

```json
{
  "case_id": "idea-immigration-wages",
  "type": "idea_only",
  "idea_text": "我想研究移民增加是否影响本地出生劳动者的工资水平和工资不平等。样本关注美国124个大都市区，计划结合1980、1990、2000年人口普查以及2005—2006年的调查资料，观察不同教育群体的劳动供给与工资。我还没有选定研究设计，请提出候选。",
  "as_of_year": 2009,
  "exclude_paper_ids": [
    "card2009immigration",
    "ccie-14683_nber",
    "ccie-w14683"
  ],
  "needs_review": true,
  "alias_needs_review": true
}
```

审查用主标签为 **SSIV**，与既有自建设计卡一致。预期候选包含移民历史聚居结构与后续流入结合的设计；这条预期仅用于评审，不进入初始研究描述。元数据标题与作者匹配提出 `ccie-14683_nber`，图谱同标题复核补上 `ccie-w14683`，两者均已与原文一起排除，别名仍待人工确认。

### idea-schooling-earnings

来源：Schooling and Labor Market Consequences of School Construction in Indonesia: Evidence from an Unusual Policy Experiment（2001），本地 `data/raw/pdfs/duflo2001inpres.pdf`，设计卡 `D:duflo2001inpres`。样本回查物理页：2, 3。

候选研究描述（仅保留 X、Y、样本与背景）：

> 我想研究小学教育供给的增加是否提高受教育程度和成年后的工资收入。样本是印度尼西亚1950—1972年出生、在1995年人口调查中观察到的男性，可以获得个人受教育和工资资料，并联系出生地区的教育资源信息。我还没有选定研究设计，请提出候选。

```json
{
  "case_id": "idea-schooling-earnings",
  "type": "idea_only",
  "idea_text": "我想研究小学教育供给的增加是否提高受教育程度和成年后的工资收入。样本是印度尼西亚1950—1972年出生、在1995年人口调查中观察到的男性，可以获得个人受教育和工资资料，并联系出生地区的教育资源信息。我还没有选定研究设计，请提出候选。",
  "as_of_year": 2001,
  "exclude_paper_ids": [
    "duflo2001inpres"
  ],
  "needs_review": true,
  "alias_needs_review": true
}
```

审查用主标签为 **DID**，与既有自建设计卡一致；按地区和出生队列比较是原文方法背景，不能塞回 idea_text。IV 也是可能的次候选，但在当前评分定义下，只有 IV 不等于命中主标签 DID，请审查方确认口径。本地元数据、轻量设计卡及 46,014 篇图谱记录未发现同文别名；不据此声称全局不存在，`alias_needs_review` 仍为 true。

### 只读覆盖预筛

以下只是为判断年度截点下是否存在可用来源而调用现有纯检索函数，`design` 实参省略、k=30。查询参数保存在 JSON 的 `review_only.preflight`；模型正式运行时自行形成查询，不接收这些预筛提示。返回 30 条不代表 30 条均为合格同题先例，也不是正式检索或设计建议评分。

| 用例 | as_of_year | 可见设计卡池 | 返回条数 | 未被排除的早期自建来源举例 |
|---|---:|---:|---:|---|
| idea-immigration-wages | 2009 | 3001 | 30 | D:card2001immigrant（2001，SSIV） |
| idea-schooling-earnings | 2001 | 802 | 30 | D:angrist1991qob（1991，IV） |

已断言所有返回的 available_year 不晚于截点，原文及提出的别名未返回。两个推荐选题均有早期设计来源，因此未替换选题。完整 CCIE 候选标题、作者及返回载荷只保留在忽略的 `cache/T12/idea_cases_facts.json` 等本地文件；可分发草稿仅保留审查所需 ID、匹配诊断与汇总。

## Failures

本轮运行和测试未出现未解决的错误。T11-fix3 修复的字面问号乱码已逐字读回；未把终端显示当作文件已修复的依据。

MuPDF 可显示中文，但其内置后备字体没有独立中文粗体；粗体以 SVG 显式属性和 draw.io 渲染复核。未导入 CCIE 的环境只有 32 张自建设计卡；新 Skill 会按实际返回提示覆盖不足，不把本机的覆盖规模外推到所有安装。

## Deviations

- 按审查文件顺序先提交 T11-fix3 并移动 `v1.0.1`，再做 T12；没有把未完成的 T12 标为 v1.0.1 发布内容。
- 本轮遵守用例 GATE，只交 Skill、文档、图件及待审草稿。评分器、idea_only 的结构化响应/文件传输适配和正式 Codex 评测留待用例批准后实施，未使用原来仅含三次确认记录的运行时冒充⓪评测成功。
- 没有给两份用例编造 gold QuerySpec 或威胁母题；待审主设计标签来自现有自建设计卡，不来自 LLM 猜测。
- 尚未向用户级安装目录部署本轮 Skill；正式评测前须加载这一版本，不能用旧 Skill 冒充新流程已验证。

## Open questions / GATE

请审查方在 `reviews/T12_cases_review.md` 核对两段研究描述、2009/2001 年度截点、排除列表及 SSIV/DID 主设计标签，特别是 Duflo 用例的 DID 主标签与 IV 次候选口径。批准前保留两个待审标记。

两篇均不在现有四个 comment pair 中，因此没有既定的 comment 原文威胁金标。请审查方指定新用例台账金标，或确认旧台账指标仅对既有四例作回归报告、两份新例评价设计命中与引用/排除合规；未确定前不把设计卡观点或模型推断当作 gold_motifs。本轮 JSON 已记录 `ledger_gold_status=requires_review_no_comment_pair`。

批准后只跑 Codex：主指标为候选中是否包含原文设计，另报推荐项是否一致；逐候选核对真实返回的 card_id 或“[推断]”标记，IV/SSIV 检查排他性风险；按完整工具 trace 与台账检查排除论文泄漏。正式 retrieval 另报不传 design 的前 30 条设计类型占比，旧台账指标按批准口径继续。

## How to verify

在项目根目录执行：

```powershell
.venv/Scripts/python.exe -X utf8 -m pytest -q
.venv/Scripts/python.exe -X utf8 "$env:USERPROFILE/.codex/skills/.system/skill-creator/scripts/quick_validate.py" agent/skills/paper2case
.venv/Scripts/python.exe -X utf8 docs/figures/generate_usage_flow.py --dry-run
git diff --check
git show --no-patch v1.0.1
git rev-parse 'v1.0^{}'
git remote -v
```

核验哈希和待审状态见 [T12_gate_verification.json](T12_gate_verification.json)，图件属性与渲染说明见 [usage_flow_checks.json](../figures/usage_flow_checks.json)。已有 venv 的清理测试命令、退出码和耗时保留在本地 `cache/T12/fix3_verification.json`；pytest 原始 JUnit 记录为 `cache/T12/pytest.xml`。均无新依赖安装或 LLM 计费。

执行到此按门禁停下，等待用例审查；没有 push，也没有创建 remote。

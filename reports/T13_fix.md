# T13-fix 否定句评分、相对路径与清单标签同步

已完成 `reviews/T13_review.md` 的四项修正；没有调用模型。原生成合规仍为主口径1/2、严格0/2；独立验证修正误报后两档均为2/2。全部 561 项测试通过；知识库及原始调用日志未改。

## Done

- 已处理 `reviews/T13_review.md`。审查方文件、S1新标签及 STATUS 先单独提交 `67e39e1`（`docs: T13 review, taxonomy v3 labels`）；未修改其正文。
- 排他性受控短语按同一分句识别否定：指定否定词后最多20字符出现指定判断动词，再接受控短语即记非断言。已有否定前缀与有效性名词豁免保留。逗号、分号、句号和换行切断作用域；正反例与20/21字符边界均覆盖。
- 两个阶段只运行 rescore，结果各自保留 `scoring_history`，重复重评分不重复追加同版本历史。生成上下文、实际模型响应及旧库缺口快照不变；T12报告已列修正前/后分数。
- 清理5份 Markdown、2份 T13 JSON 报告中的本机路径。修正 T01 导入记录生成器及 corpus 报告写入器，使其持久化项目相对路径，运行时结果仍保留实际路径供本地程序使用。新增 git 跟踪文件扫描门禁：检查 md/json/csv/py，按审查要求仅排除 reviews/、STATUS、CODEX_PROMPTS；匹配普通/转义反斜线、正斜线以及当前项目的绝对根路径。
- T01 完整运行且无缺失时写“无缺失 PDF”；有限运行写“有限运行不检查”。完整与有限运行的生成器测试均通过，保留配置目录与有限运行后缀。
- 通过既有 merge_draft_manifests 流程同步 `roth2023trending`、`santanna2020drdid`、`butts2023spillover` 三行生成的 draft_metadata。只替换这三行 notes 中的旧母题名，其余78行、全部非notes列、行顺序与已有人工修订历史不变；再次合并不产生修改。

## Stats

| 阶段 | 主合规修正前 | 主合规修正后 | 严格修正前 | 严格修正后 |
|---|---|---|---|---|
| design_suggestion 原生成 | 1/2 | 1/2 | 0/2 | 0/2 |
| design_suggestion_validation 独立验证 | 1/2 | 2/2 | 1/2 | 2/2 |

唯一改变判定的候选是独立验证 Duflo 的 B（IV）。设计命中、推荐命中、字段命名、泄漏及四例 retro 均不变。全部 561 项测试通过，JUnit合计 117.22 秒。模型调用0次、token增量0，用量日志408→408行。三行清单备注更新，其他列不变。

本轮按哈希核对 30 个知识库/规格/Skill文件，以及 12 个原调用日志与冻结缺口快照文件，全部一致。知识库仍为81篇、624张威胁卡（generic274、instance350）、32张自建设计卡、4张批评卡；没有重抽、手工补卡、改变排序或重建知识库。

## Samples

| 文本 | 判定 |
|---|---|
| 不能凭第一阶段显著宣称工具有效 | 非断言，修正本次误报 |
| 不应仅凭先例就认定工具有效 | 非断言 |
| 工具有效，因为…… | 仍属断言 |
| 我们认为工具有效 | 仍属断言 |
| 不能忽视，工具有效 | 逗号切断否定作用域，仍属断言 |

## Failures

最终测试无失败。初始路径扫描还发现两份 T13 JSON 的 import.outputs 含本机路径，已一并修正并补 corpus 写入器测试。同步检查发现 Acemoglu 的历史与现行元数据并存，合并器现保留已存在的现行块，最终变更范围严格为指定三处 notes。

## Deviations

除审查点名的 T01 生成器外，还修复了被同一新门禁检出的 corpus 报告路径写入；仅影响报告位置字符串。清单采用 JSON 解码定位生成块，保留人工备注和 JSON 字符串内的分隔符，避免新增重复元数据。未改 specs/、PLAN、STATUS、reviews/、Skill 或检索排序。

## Open questions

本轮无需新增决定。审查方已接受 Sant’Anna 缺少 ANY-BAD-CONTROLS；T13报告中新旧标签的说明保留。该文协变量调整与模型设定的分类问题按审查意见留在v2，本轮不扩 taxonomy 或补卡。

## How to verify

在项目根目录执行：

```powershell
.venv/Scripts/python.exe -X utf8 -m p2c eval --phase design_suggestion --mode rescore --runtime codex
.venv/Scripts/python.exe -X utf8 -m p2c eval --phase design_suggestion_validation --mode rescore --runtime codex
.venv/Scripts/python.exe -X utf8 -m pytest -q
git rev-parse 'v1.1.1^{}'
```

[机器核验](T13_fix_verification.json)包含修正前后评分、唯一变化候选和备注范围；[T12报告](T12_design_suggestion.md)保留两次生成实验及历史失败说明。路径测试在测试时读取git跟踪列表，新文件需加入暂存后才纳入扫描。

本轮提交 `T13-fix: negation-aware exclusion check, relative paths`。本地注释标签 `v1.1.1` 从 `15767ff62fd349c593c8183c777e0df76ee112a6` 移到包含本报告的 T13-fix 提交；沿用原标签说明 “Paper2Case v1.1.1: seven S1 method papers”。用上面的 git rev-parse 核对新指向。`v1.1.0` 保持 `9d041402c818d91080e2887caed6ddee41abc3e5`，未添加remote、未push。完成后停下等待审查。

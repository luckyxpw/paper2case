# T15 台账结论前置与研究中间文件目录

已完成T15：Skill要求ledger先写不超过10行的结论摘要，保留原威胁表及列顺序，再列设定、方案和来源；助手中间文件统一放入可删除的scratch目录。全部 567 项测试通过；两个既有阶段纯重评分与T13-fix后的结果逐字节一致，新增模型调用0次。

## Done

- 已处理 `reviews/T14_review.md`、`reviews/T15_pre_review.md`，并已读取下一任务 `reviews/T16_pre_review.md`。审查方五份文件及PLAN/STATUS先独立提交 `f2a221f`（`docs: T15/T16 pre-review, user test feedback`），未改其正文。
- 按skill-creator的窄范围修改指导更新现有Skill，第6步采用标题→结论摘要→原威胁表→研究设定及方案/选择→局限与来源明细的顺序。摘要不另放母题表；确认①–③先说结论、后给细节。
- 推断按表格行、方案、候选的推断部分各标一次；同一条目内不逐句重复。保留有依据部分的card_id，保留第0.5步第5条及第3步约束，缺口仍紧邻对应候选/母题。日期、状态、过滤条件和同一限定说明不重复。
- 研究顶层保留交付文件及data/do/work/results/logs；助手脚本、网页抓取、草稿、修订前快照、流程状态放scratch。work归执行工具所有，保留SHA核验副本、execution_manifest和ledger_before_execution；网上核实的制度事实将标题、发布机构、日期、官方链接保留在台账。
- README和USAGE同步说明输出结构与scratch可删除。没有修改检索、知识库、taxonomy、评分器、执行工具或已安装Skill；没有跑e2e。

## Stats

| 检查 | 结果 |
|---|---|
| 全套pytest | 567 passed，JUnit 265.21秒 |
| 定向兼容性测试 | 45 passed |
| skill-creator quick_validate | Skill is valid |
| design_suggestion主/严格合规 | 1/2、0/2，与T13-fix完全相同 |
| design_suggestion_validation主/严格合规 | 2/2、2/2，与T13-fix完全相同 |
| 两份rescore结果 | 字节SHA-256与原文件一致 |
| 模型调用 | 0；用量日志SHA-256不变 |

新Skill源码SHA-256：`9aeac1392fe75ef0253932e164cd94f0c6e0f49aa77faa9619c877c53baa8423`。两阶段完整摘要和结果文件哈希见 [T15_verification.json](T15_verification.json)。

## Samples

离线合成样例 [summary_ledger.md](../tests/fixtures/summary_ledger.md) 包含结论摘要、10列原表、按行一次的推断标签、A/B候选设计建议及来源局限，明确标为测试样例。

- evaluation.ledger_motifs仅识别表内medium以上的DID-PT-TREND；摘要里的DID-ANTICIPATION不计入。
- execution.ledger_motifs只识别表内DID-PT-TREND及DID-CONCURRENT，支持AnalysisPlan校验。
- check_results实际跑受控结果fixture后，仅改两条表格行的状态单元格，表头、前9列和摘要/方案/来源逐行不变；执行前原文保留到work/ledger_before_execution.md。
- disclosures对“设计建议”部分中的A、B标签分别就近识别IV-INDEPENDENCE缺口；主口径接受有明确标注的额外缺口，严格口径继续判缺卡，未放宽证据要求。

## Failures

最终测试无失败。未用模型验证新输出的实际写作质量，按预审由用户稍后在空目录自测；当前证据是文本契约、真实解析/状态回填与旧日志重评分兼容性。

## Deviations

没有修改评分器，因此T13-fix记录的否定动词“说”不在本轮处理。未自动覆盖用户级安装件。当前doctor核对Skill内容及references是否匹配，JSON字段为matches_source，并不直接显示SHA-256文本；本报告记录新源码哈希，可用Get-FileHash复核。本轮按“只改Skill、文档和测试”的范围保留doctor实现。

## Open questions

新文案仍需用户实际自测摘要是否便于理解、目录是否整洁。doctor若需要直接显示哈希值，可由后续审查另定；本轮的更新提示以内容匹配结果为准。

## How to verify

```powershell
.venv/Scripts/python.exe -X utf8 -m pytest -q
.venv/Scripts/python.exe -X utf8 -m p2c eval --phase design_suggestion --mode rescore --runtime codex
.venv/Scripts/python.exe -X utf8 -m p2c eval --phase design_suggestion_validation --mode rescore --runtime codex
Get-FileHash agent/skills/paper2case/SKILL.md -Algorithm SHA256
```

本轮提交 `T15: ledger summary first, scratch dir for intermediates`，本地注释标签v1.2.1先指向包含本报告的T15提交；v1.2.0保留da69080。没有push。执行期间新增了 `reviews/T15b_pre_review.md` 和 `reviews/T16_pre_review_addendum.md`，按其新顺序，提交后先做T15b，再继续T16，生成候选清单后停在GATE。

**已安装Skill是复制件。请更新后运行 `uv run python -m p2c install --target codex`，重开Codex，再用 `p2c doctor` 检查matches_source为true，并在空研究文件夹中重新测试。**

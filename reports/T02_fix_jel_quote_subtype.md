# T02-fix：JEL、连续引文、多 subtype 与版本年份

本轮状态：**STOP / 验收未全部通过**。6 篇重跑已完成，JEL 与逐篇证据检查通过，但 Gentzkow 的 subtype 比审查指定值多出 `event_study`。按照 [T02 审查意见](../reviews/T02_review.md)“有任何一项不满足就停下来提交报告”，本轮停在 T02-fix，不进入 S2 和 T03。

## Done

- 已处理 `reviews/T02_review.md` 的实现、重跑与验收报告要求。已读取 `reviews/T03_pre_review.md`、`reviews/T08_review.md`；T03 前置审查中的文档提交与乱码修复已执行，其余步骤待续。
- 审查方文件先行单独提交：`ea33509`，message 为 `docs: T02/T03/T08 reviews, PLAN jel rule, diagnostics params, comment pairs verified`。
- 新增 `jel_source`；self 卡的 x/y JEL 各要求 1–3 个不重复的真实三位代码。非法代码在 Pydantic 校验阶段失败，经过唯一 LLM 网关按原有重试上限重试。ccie_light 卡标为 `ccie`。
- 从 [AEA 官方 XML](https://www.aeaweb.org/econlit/classificationTree.xml) 生成 856 个三位 JEL 代码，保存在 `src/p2c/resources/jel_codes.json`，未修改人工维护的 specs。来源页为 [AEA JEL Classification System](https://www.aeaweb.org/econlit/jelCodes.php?view=jel)。原始 XML SHA-256：`5bf3d44ad066a8751c263b8f2e5e6a148a771904c7ff8516ba66a8adb4c68562`。可用 `p2c.jel.registry_from_aea_xml` 从同一 XML 重建。
- design prompt 要求逐字复制连续段落、禁止省略号拼接，避开含公式和数学符号的句子。DesignExtraction 与 threats 响应模型也拒绝省略号引文；T03 的完整 prompt 尚未执行。
- 多 subtype 保持字符串，使用 `; ` 分隔并校验受控词；新增 first_difference、on_off_treatment、non_binary_treatment。
- `extraction_meta.manifest_year` 保留发表年份；卡片 year 保持 PDF 版本年份。Stevenson 为 2003 / manifest 2006；Dobbie 为 2016 / manifest 2018。时间过滤逻辑仍留待 T05。
- 更新设计 checkpoint 指纹；prompt/schema/config/正文改变后备份旧 checkpoint 并重抽，未变则跳过。旧 self 卡和 checkpoint 保存在 `cache/design_backups/`，旧 CCIE 产物保存在其 previous_runs 目录。
- 新 schema 已导出到 `specs/schemas/`。本地 9,717 张 CCIE 卡已迁移 `jel_source=ccie`，manifest 仍为 10 行。
- 配置准备了 design 300,000 / threats 400,000 字符上限。尚未运行 threats。
- T08 仅补了 registry loader 对 `params_required` 的兼容读取：审查方已更新 specs，原 loader 会令 34 项现有测试在读取注册表时失败。**渲染前必填参数检查尚未实施，不将 T08-fix 标记为完成。**
- 乱码审计检查 manifest 下 5 个文件、reports 下 27 个既有文本文件。修复 `T01b_cli_backend.md` 的 5 处问号乱码和 `T01b_fix_codex_previous_failures.json` 的历史用户决定字段；JSONL 原始 CLI 证据保持原样。再次扫描未发现连续问号或替换字符。
- 实际运行末尾发现 Windows GBK stdout 无法输出引文软连字符。6 张卡及审计文件已成功落盘；CLI 输出流改为 UTF-8 后，复跑以 0 状态退出且未新增调用。

## Stats

- pytest：**281 passed**，包含本机 Stata 集成验证。
- 实际 provider：`auto → claude_cli`；实际模型 `claude-sonnet-5`，未更换或硬编码模型。
- 重跑 run_id：`T02_design_v2`；6 次成功网关请求，均为首尝试成功。
- 逐篇 JEL 非空且合法：6/6；逐篇证据通过率 ≥90%：6/6；总证据：**55/55（100%）**。
- 六篇并发重跑墙钟时间：**268.952 秒（约 4 分 29 秒）**，并发上限 2。逐篇耗时包含调用与本地处理，不代表独占服务端推理时间。

| paper_id | x_jel | y_jel | jel_source | PDF / manifest year | Evidence | Seconds |
|---|---|---|---|---|---|---:|
| angrist1991qob | I21, I28, J24 | J31, J24 | inferred | 1991 / 1991 | 9/9 (100%) | 99.656 |
| autor2013china | F16, F14, R12 | J23, E24, L60 | paper | 2013 / 2013 | 8/8 (100%) | 54.119 |
| card2001immigrant | F22, J61, J15 | J31, J21 | inferred | 2001 / 2001 | 9/9 (100%) | 110.592 |
| dobbie2018bail | K41, K42 | K42, J21, H24 | inferred | 2016 / 2018 | 9/9 (100%) | 85.521 |
| gentzkow2011newspapers | L82, N81, N82 | D72, N41, N42 | paper | 2011 / 2011 | 10/10 (100%) | 70.354 |
| stevenson2006divorce | K36, J12 | I31, J12, K42 | inferred | 2003 / 2006 | 10/10 (100%) | 58.187 |


CLI-reported token totals: input_tokens=15; cache_creation_input_tokens=286,769; cache_read_input_tokens=143,963; output_tokens=49,723. Total input including cache creation/read=430,747. Cache counts describe provider-reported token traffic, not unique paper tokens or a monetary charge.

复跑验证：6 篇全部 skipped，墙钟 0.560 秒；usage 事件数 23 → 23，parquet 修改时间未变。详见 [结构化验收结果](T02_fix_acceptance.json)。

## Samples

六张卡全文（含全部引文、JEL 来源、版本年份、实际 subtype）见 [T02_fix_design_cards.json](T02_fix_design_cards.json)。该文件完整列出所有六篇，没有抽样遗漏。底层可查询产物为 `kb/cards_design_self.parquet`。

Gentzkow 主规格已正确描述为一阶差分回归；失败项是受控标签比指定口径多一个，而非主估计量仍被抽成 event study。

## Failures

Gentzkow subtype 严格验收：

- 审查指定：`first_difference; non_binary_treatment; on_off_treatment`
- 实际输出：`first_difference; non_binary_treatment; on_off_treatment; event_study`

前三项及顺序均正确，但按审查指定字符串作严格比较不一致。未静默删除该标签，也未在本轮重新发起另一轮 prompt 调参抽取。保留原始模型结果供审查。

首轮 CLI 最终打印曾因 GBK 编码退出 1；已修复，所有实际结果及缓存均保留，UTF-8 复跑退出 0，未重复消耗额度。

## Deviations

审查文件是顺序执行的依据。本轮触发 T02-fix 停止条件，因此未完成以下已排定步骤：

1. T08 渲染前 params_required 检查与完整 T08-fix 提交；
2. S2 的 9 篇合并、乱码页检测、3 篇 original design；
3. 16 篇 T03 pilot、comment motif 对照及其 GATE 报告。

没有运行 reply、全量 threats、T04 或后续任务。完成实现与保存失败验收结果不等于 T02-fix 审查通过，因此不使用审查指定的成功提交 message。

## Open questions

Gentzkow 是否必须严格限定为上述三个标签，还是允许附带作为次要分析标签的 event_study。当前按严格口径停止；待审查明确后再修正或放行。

## How to verify

在工作区根目录使用 PowerShell：

```powershell
& '.\.venv\Scripts\python.exe' -m pytest -q
& '.\.venv\Scripts\python.exe' -m p2c extract --dry-run
& '.\.venv\Scripts\python.exe' -m p2c extract --paper-id stevenson2006divorce --paper-id gentzkow2011newspapers --paper-id angrist1991qob --paper-id dobbie2018bail --paper-id autor2013china --paper-id card2001immigrant
```

最后一条在输入、配置和 prompt 不变时应为 6 skipped；逐篇详细核验及请求哈希见 `reports/T02_design_audit.json` 和 `T02_fix_acceptance.json`。修改 prompt/schema 会主动使设计 checkpoint 失效，请勿为只读审查修改这些文件。

受保护文件 SHA-256（读取审查后重新记录，执行结束复核未变）：

```text
docs/PLAN_v1.md                  7f4d74789b7fdf030761ae31016fc6ebae626e2f40b4bbbb38d867e4b7fb8e55
specs/threat_taxonomy_v1.yaml     59da51275873fa253a6e055803ccfc3192ebe14b0fd333d7e7fd8e834e407c61
specs/diagnostics_v1.yaml         0c1d26285367defe694ccab1336c71a238484b0b8c17c8063e018124df4713fb
```

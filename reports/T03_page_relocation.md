# T03-pre 引文页码修正

## Done
在本轮“继续”的修复范围内加入保守页码重定位：原有引用页及其 ±1 页核验失败后，仅对不少于 40 个规范化字符、至少 6 个词、在已发送可用正文中只出现在唯一页面的连续精确引文修正页码。短句、改写、重复页面、未发送页及已排除页不满足修正条件。原始 quote 保留；原页码、原核验结果和修正依据保存在审计中。原有 verify_evidence 的 ±1 页和分数阈值保持。

设计 checkpoint 按校验器版本重新核验原始 LLM 缓存响应，不重跑模型。Acemoglu 两条引文由物理 13→15、14→16 页，规范化精确匹配均为 100 分。

## Stats
Acemoglu 9/9，Miguel 8/8，Donohue 8/8，三篇均为 100%。usage 事件数 26→26。pytest：303 passed。

## Samples
详见 T03_page_relocation_audit.json，包含原引用页、原失败分数、唯一精确匹配页与当前核验结果。

## Failures
无剩余 design 数值门槛失败。

## Deviations
此前规格只说明引用页 ±1 页核验，未明确页码元数据修正。此处作为用户“继续”所授权修复的一部分实施，额外条件为唯一、长、连续、规范化精确匹配，并全量保留原结果，供审查核对。未扩大模糊匹配窗口。

## Open questions
页码重定位政策在后续审查中一并核对。

## How to verify
运行 .venv/Scripts/python.exe -m pytest -q；重跑三篇 design 应全部 skipped，usage 不增加且 quality_failed 为空。后续继续原定 16 篇 T03 pilot，完成后在 GATE 停下。

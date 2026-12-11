# T08-fix params_required

## Done

已处理 reviews/T08_review.md；已处理 reviews/T02_fix_review.md 的 T02-fix 放行及执行顺序要求。审查方接受 Gentzkow 的次要 event_study 标签，保留原始卡片和提交历史。

注册表读取可选 params_required，渲染任何输出前逐项检查，缺参数会列出 diagnostic 与参数名。cluster 优先使用 roles.cluster，也接受 params.cluster 补充角色；0 是合法的时期值。industry_id 用作行业变量名，映射到模板的 shock_id；与旧 shock_id 冲突时明确报错。shock_period 要求单一整数，并写入生成脚本的说明；输入仍按 v1 的单期冲击表契约处理，不凭该数值自动筛选未知结构的数据。冲击层面模板检查行业 ID 为数值型。

## Stats

pytest 全套 290 passed，包含 29 个 Stata 统计验证用例。新增缺参测试覆盖 7 个必填项，检查报错发生后没有生成文件；另覆盖零时期、行业名映射、参数冲突、cluster 角色兼容。

## Samples

ssiv_shock_level 缺少 industry_id 时：Missing required parameters for ssiv_shock_level: industry_id。
ssiv_pretrend 的 cluster 可从 roles.cluster 取得，pre_period 必须严格早于 exposure_period。

## Failures

无。沿用审查方接受的多工具 AR 返回 na 口径；T09 查询端需说明“多工具情形未做全局 AR 判定”。

## Deviations

无。T09 AnalysisPlan 的参数表达留到 T09，不扩展当前任务。

## Open questions

无。

## How to verify

运行 .venv/Scripts/python.exe -m pytest -q。重点见 tests/test_stata_render.py 与 tests/test_stata_integration.py。

# AnalysisPlan

保存到 `paper2case_outputs/<slug>/plan.json`，同目录须有含标准十列表格的 ledger.md。以下结构中的值是示例，须按当前研究更换。

```json
{
  "slug": "study",
  "design": "DID",
  "design_subtype": "staggered",
  "estimand": "处理组总体 ATT；never-treated 对照",
  "roles": {
    "unit": "countyreal", "time": "year", "outcome": ["lemp"],
    "first_treat": "first_treat", "cluster": "countyreal", "controls": []
  },
  "main": {"template_id": "did_cs", "params": {"control_group": "nevertreated", "pretrends": 2, "post_periods": 2}},
  "diagnostics": [
    {"diag_id": "did_honest", "motif_ids": ["DID-PT-TREND"],
     "params": {"pretrends": 2, "post_periods": 2}, "why": "对趋势偏离做敏感性界定；目标是事件时间0"}
  ],
  "data_requirements": [
    {"role": "outcome", "description": "青年就业对数，年度", "level": "县—年", "required": true}
  ]
}
```

design 仅 DID、IV、SSIV；slug 仅小写字母、数字、下划线、连字符。变量名使用普通 Stata 名称，保留 `_p2c` 前缀。outcome 是非空数组，各结果变量分别生成脚本和 CSV。模板 roles / params_required 以 list_diagnostics 返回为准。roles 可选字段：unit、time、treat、first_treat、dose、endog、cluster、instrument[]、controls[]、weight、shares_file、shocks_file、share_vars[]、shock_var；当前模板不支持 weight，不能默默忽略。数据目录排除辅助表后必须恰好一份主数据。

IV 示例角色：outcome=["y"]、endog="d"、instrument=["z"]、cluster="cluster"。balance 模板另须 params.predetermined_vars（由用户确认是处理前变量）；固定效应可用 params.absorb 变量列表。模板参数只接受结构化数值和变量名，不传 Stata 命令。

SSIV 使用 main.template_id="ssiv_shock_level"；roles 至少 unit、outcome[]、endog、shares_file="data/shares.csv"、shocks_file="data/shocks.csv"。main.params 必须有 shock_period、industry_id、share_var、shock_var。份额表键为 unit×industry_id，冲击表键为 industry_id；只支持单一冲击时期，行业 ID 数值型，份额非负，不同单元的份额和可以不等于1。若有多期主数据，需先在 work/ 明确选取单一主估计期，不能直接把多期数据传给冲击层面主模板。ssiv_pretrend 需要含处理前时期的主面板，并显式给出 pre_period < exposure_period 和 cluster；请保留单期主结果与面板预趋势各自的数据契约，当前自动流程不混用两类数据。ssiv_shock_balance 还需要 unit、主结果数据和 params.predetermined_vars（不能仅看登记表的两个文件角色）。

主模板和各诊断 params 分别填写，不自动继承主模板的参数。所有 ssiv_* 模板均应显式传入相同的 industry_id、share_var、shock_var。只有 diagnostics[].motif_ids 指定的母题可据该诊断回填；它们须已在 ledger.md 表格中，且包含于模板覆盖列表。main 的统计规则只回填它登记覆盖且台账已有的母题；通过仅指该规则。

模板覆盖列表包括 motifs、rule_tests 和 handled_by_estimator。统计 pass_rule 仅能判定 rule_tests 中的母题（缺省等于 motifs）；诊断还需与 plan 显式映射相交。handled_by_estimator 仅对实际有效运行的 main 生效，状态为“已处理（估计量或设定）”，写明登记的处理方式，不由该模板或其他诊断的 pass_rule 改成通过/未通过。其他诊断输出仍在报告中保留。

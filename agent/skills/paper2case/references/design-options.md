# 设计候选文件

仅在 Skill 第 0.5 步触发时读取本文件。两个文件均放在当前研究的 `paper2case_outputs/<slug>/`，使用 UTF-8。Markdown 面向用户，JSON 保留同样的候选与来源，供确认选择及后续评测读取。它们不证明变异已存在或识别成立。

## design_options.md

写研究问题、过滤条件、按设计与变异归类的先例（卡片数、代表 card_id、CCIE 未核验提示）、2–3 个条件性候选、各项威胁与排他性风险、数据要求、排序理由、覆盖警告，以及确认 ⓪ 的三个选项。所有无卡片支撑的变异或应用延伸就地标“[推断]”。超范围的设计另列，不冒充可执行候选。

## design_options.json

字段约定如下。示例只展示一个候选的结构，实际候选数量及确认流程以 SKILL.md 为准；示例不是检索证据。

```json
{
  "schema_version": 1,
  "research": {"x": "研究的 X", "y": "研究的 Y", "sample": "用户提供的样本"},
  "filters": {"as_of_year": null, "exclude_paper_ids": []},
  "retrieval_calls": [
    {"tool": "search_same_question", "arguments": {}, "returned_card_ids": []}
  ],
  "precedent_groups": [],
  "coverage": {"qualified_precedent_count": 0, "has_ccie_light": false, "warning": "按实际覆盖填写"},
  "candidates": [
    {
      "option_id": "A",
      "design": "DID",
      "design_subtype": "候选的具体设定",
      "variation_source": "[推断] 仅在可核实相应政策变异时成立",
      "comparison": "明确处理与比较对象",
      "estimand": "说明目标参数与所需条件",
      "data_requirements": [
        {"variables": ["变量及角色"], "level": "观测层级", "time_span": "所需时间跨度", "availability": "未核实"}
      ],
      "basis": {"precedent_card_ids": [], "inference_note": "[推断] 说明没有先例支撑的部分"},
      "threats": [],
      "exclusion_risk": null,
      "rank": 1,
      "recommendation_reason": "比较数据条件、识别假设和剩余风险"
    }
  ],
  "recommended_option_id": "A",
  "out_of_scope_alternatives": [],
  "selection": {"status": "awaiting_user", "option_id": null, "source": null}
}
```

- `retrieval_calls` 逐条记录真实工具名、完整实参和实际返回的 card_id；同题初检实参中省略 `design`。不把打算调用的参数或模型记忆写成已调用结果。所有补充检索保留相同过滤条件。
- `precedent_groups` 每组写 `design`、`variation_source`、`card_count`、`representative_card_ids` 与 `verification_note`。代表卡片必须来自本轮工具结果，CCIE 注明未核验。
- 每个候选的 `threats` 记录实际 `motif_id`、`layer`、`card_ids` 和 `reason`。依据卡片必须由本轮实际取得；仅引用威胁卡不能冒充对变异来源的先例支持。
- 每项 `basis.precedent_card_ids` 只放支持该候选具体做法的设计卡；无依据的变异及应用延伸在 `variation_source`、`inference_note` 等相应文字中保留“[推断]”。IV / SSIV 的 `exclusion_risk` 必须是至少 30 个字符的具体风险说明，不写“工具有效”“已经有效”等断言；DID 可为 null。
- `recommended_option_id` 必须指向实际候选；若无法负责任地推荐则为 null，说明缺项并暂停。用户选择后更新 `selection.status="selected"`、`option_id` 和 `source="user"`；明确评测模式的自动选择用 `source="evaluation_recommended"`。用户自补方案先补齐候选再记录选择，不把未知设计写成已确认。
- 超出 v1 的方案只放在 `out_of_scope_alternatives`，逐项标“[推断]”，不要写成 DID / IV / SSIV 的实际支持或执行承诺。

# retro-police 用例草稿（用户已于 2026-11-18 核对通过）

`docs/CODEX_PROMPTS.md` T06 第 4 条要求“用例草稿交用户核对后，才能在 T07 正式跑评测”。本文件保留审批时提交的草稿。用户已于 2026-11-18 确认通过研究计划、QuerySpec 和排除列表；正式用例已清除待审标记，见 T10b_police_case_approved.json。

## 研究计划

本研究拟利用1970—1992年美国59个市长由直接选举产生的大城市面板数据，估计警力规模对犯罪率的因果影响。警力以人均宣誓警员数量衡量，结果变量包括暴力犯罪、财产犯罪及其七类分项犯罪率；警力、犯罪和人口数据拟取自联邦调查局的统一犯罪报告。

研究拟以市长和州长选举的时间安排作为警力规模的工具变量，利用选举周期所对应的城市警力变动识别其影响，并采用一阶差分利用城市内部的跨期变化。模型拟纳入人口、人口结构、教育和公共福利支出及州失业率等变量，并据估计开展增聘警员的成本收益评估。

## 过滤与 gold

- as_of_year=1996，严格早于原文 1997 发表年。
- 排除 levitt1997police、mccrary2002police、levitt2002police。
- 本地 CCIE metadata/轻量卡及 46,014 篇 graph 论文核查未找到同文别名；不把 2006 年 court-ordered hiring quotas 论文误作别名。
- Primary gold：ANY-DATA-ERROR, IV-WEAK；union 保留 IV-INFERENCE-LEVERAGE（审查方 2026-11-18 调整）。
- 比预期两项额外加入 IV-INFERENCE-LEVERAGE：McCrary 2002 物理第 6 页指出多个城市共享州长选举周期的 Moulton effect，显著性约高估 10%。该项来自 comment，不来自 reply。

## QuerySpec

```json
{
  "x_concept": "城市人均宣誓警员数量",
  "y_concept": "城市暴力犯罪率、财产犯罪率及七类分项犯罪率",
  "x_jel_guess": [
    "K42",
    "H76"
  ],
  "y_jel_guess": [
    "K42"
  ],
  "design": "IV",
  "design_subtype": "城市面板一阶差分工具变量设计",
  "variation_source": "市长与州长选举时间安排所对应的城市警力规模变化",
  "unit": "城市—年份",
  "sample": "1970—1992年美国59个市长由直接选举产生的大城市",
  "suspected_motifs": [
    "IV-EXCLUSION",
    "IV-INDEPENDENCE"
  ],
  "expansion_terms": [
    "警力规模",
    "宣誓警员",
    "暴力犯罪",
    "财产犯罪",
    "市长选举",
    "州长选举",
    "选举周期",
    "一阶差分",
    "police staffing",
    "crime rates",
    "electoral cycles"
  ],
  "as_of_year": 1996,
  "exclude_paper_ids": [
    "levitt1997police",
    "levitt2002police",
    "mccrary2002police"
  ]
}
```

原文仅使用摘要/引言（在 I. The Data 前停止），不含实证结果或批评内容；初次过宽输入生成的草稿已归档，未用于评测。

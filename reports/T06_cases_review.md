# T06 回溯用例草稿（GATE：待人工核对）

三条均为 needs_review=true、alias_needs_review=true，尚未跑正式评测。请核对研究计划、gold QuerySpec、gold_motifs、版本年份及别名；核对通过后再将对应标记改为 false。
原文和回复的稳定 paper_id 包含的年份可能晚于本地 PDF 版本年，cutoff 使用已核验的原文版本年。CCIE 完整候选标题/作者保留在本地 alias_evidence_path，不随库分发。
LLM 原稿经执行方删去结果、扩展诊断和现代估计方法建议；原始响应仍在各 request_hash 对应的本地缓存中，post_edit 字段已记录。

## retro-institutions

我计划研究制度质量对人均收入的因果影响，以历史上曾被欧洲国家殖民的经济体为样本、国家为分析单位。核心解释变量拟采用产权保护和政府征用约束等制度指标，结果变量为当前人均收入，工具变量为殖民时期欧洲移民面临的死亡率记录。研究设想是，历史死亡风险可能影响殖民者的定居选择和制度安排，而部分制度安排可能持续影响当前制度。计划用两阶段最小二乘法，先考察历史死亡率与当前制度的关系，再用制度的预测部分估计其对收入的影响，并结合地理和气候等变量明确识别假设。研究尚待实施，不预设效应方向、大小或显著性。

- as_of_year：2000
- gold_critique_card_id：`C:albouy2012institutions`
- gold_motifs：ANY-DATA-ERROR, IV-INDEPENDENCE, IV-EXCLUSION, IV-WEAK, IV-INFERENCE-LEVERAGE
- exclude_paper_ids：acemoglu2001institutions, acemoglu2012institutions, albouy2012institutions, ccie-14130_nber, ccie-16966_nber, ccie-7771_nber, ccie-8460_nber, ccie-w14130, ccie-w16966, ccie-w7771
- 原文物理页：[3, 4]
- 输入分段说明：Initial selector stopped early at a numbered premise or footnote; physical_pages and opening_sha256 accurately describe the model input. Selector v2 is fixed. This plan was post-edited and still requires human source review; no claim of regeneration from the full introduction.
- CCIE 别名候选明细（本地）：`.\cache\eval_aliases\retro-institutions.json`

```json
{
  "x_concept": "制度质量（产权保护程度、对政府权力的制衡）",
  "y_concept": "人均收入水平（经济发展绩效）",
  "x_jel_guess": [
    "P14",
    "O17"
  ],
  "y_jel_guess": [
    "O11",
    "O47"
  ],
  "design": "IV",
  "design_subtype": "基于历史自然实验的工具变量法（以殖民地定居者死亡率作为制度质量的工具变量）",
  "variation_source": "殖民时期欧洲移民在各殖民地所面临的死亡率的历史差异",
  "unit": "国家（原欧洲殖民地）",
  "sample": "曾被欧洲列强殖民的国家跨国样本",
  "suspected_motifs": [
    "IV-EXCLUSION",
    "IV-INDEPENDENCE",
    "IV-REUSED",
    "IV-INSTRUMENT-SPEC",
    "ANY-DATA-ERROR",
    "IV-SPATIAL"
  ],
  "expansion_terms": [
    "殖民地起源",
    "制度经济学",
    "产权保护",
    "跨国增长回归",
    "历史工具变量",
    "欧洲定居者死亡率",
    "殖民政策类型"
  ],
  "as_of_year": 2000,
  "exclude_paper_ids": [
    "acemoglu2001institutions",
    "acemoglu2012institutions",
    "albouy2012institutions",
    "ccie-14130_nber",
    "ccie-16966_nber",
    "ccie-7771_nber",
    "ccie-8460_nber",
    "ccie-w14130",
    "ccie-w16966",
    "ccie-w7771"
  ]
}
```

## retro-rainfall

我计划用撒哈拉以南非洲41个国家1981—1999年的国家—年份面板，研究经济增长对内部武装冲突的因果影响。解释变量拟为实际人均GDP增长率，结果变量为一国当年是否出现达到既定死亡门槛的内部冲突。由于冲突可能反过来影响经济表现，我计划利用当年及滞后的降雨变化作为经济增长的工具变量，采用两阶段最小二乘法，并考察国家和年份固定效应下的设定。降雨与收入的联系拟从雨养农业的重要性出发讨论；工具的相关性与排他性均作为待论证的识别假设。研究还拟比较不同国家特征下的效应，不预设结果。

- as_of_year：2004
- gold_critique_card_id：`C:ciccone2011conflict`
- gold_motifs：IV-INSTRUMENT-SPEC
- exclude_paper_ids：ccie-dp7081, ccie-dp7081_cepr, ciccone2011conflict, miguel2004conflict, miguel2011conflict
- 原文物理页：[1, 2, 3]
- 输入分段说明：Initial selector stopped early at a numbered premise or footnote; physical_pages and opening_sha256 accurately describe the model input. Selector v2 is fixed. This plan was post-edited and still requires human source review; no claim of regeneration from the full introduction.
- CCIE 别名候选明细（本地）：`.\cache\eval_aliases\retro-rainfall.json`

```json
{
  "x_concept": "人均GDP增长率（经济增长冲击）",
  "y_concept": "国内武装冲突的发生（冲突事件/内战）",
  "x_jel_guess": [
    "O40",
    "O55"
  ],
  "y_jel_guess": [
    "D74",
    "O55"
  ],
  "design": "IV",
  "design_subtype": "以降雨变动作为经济增长的天气冲击工具变量",
  "variation_source": "国家层面降雨量的年度外生波动",
  "unit": "国家-年",
  "sample": "撒哈拉以南非洲41个国家，1981-1999年",
  "suspected_motifs": [
    "IV-REUSED",
    "IV-EXCLUSION",
    "IV-INSTRUMENT-SPEC",
    "ANY-SPILLOVER",
    "IV-SPATIAL"
  ],
  "expansion_terms": [
    "rainfall shocks",
    "weather instrument",
    "economic growth",
    "civil conflict",
    "sub-Saharan Africa",
    "income shocks",
    "agricultural income"
  ],
  "as_of_year": 2004,
  "exclude_paper_ids": [
    "ccie-dp7081",
    "ccie-dp7081_cepr",
    "ciccone2011conflict",
    "miguel2004conflict",
    "miguel2011conflict"
  ]
}
```

## retro-abortion

我计划研究美国各州堕胎合法化及其后出生队列的暴露程度，对后续犯罪率的影响。研究利用部分州于1970年先行合法化、其余州于1973年全国性裁决后合法化的时点差异，并考虑各州堕胎实施率的差异。拟构建州—年份面板及可获得的出生队列犯罪指标，观察合法化后出生队列进入青少年和成年早期时，各州谋杀率、暴力犯罪率及财产犯罪率的变化。计划采用差分中的差分比较，结合合法化状态、时点和处理强度界定暴露，并纳入原文提出的刑事司法与经济环境变量。队列规模和构成变化是拟考察的机制，尚不预设政策效应或研究结论。

- as_of_year：2000
- gold_critique_card_id：`C:foote2008crime`
- gold_motifs：ANY-DATA-ERROR, DID-PT-TREND, DID-INFERENCE, DID-MEASUREMENT
- exclude_paper_ids：ccie-11987_nber, ccie-25863_nber, ccie-w11987, donohue2001crime, donohue2008crime, foote2008crime
- 原文物理页：[3, 4]
- 输入分段说明：Initial selector stopped early at a numbered premise or footnote; physical_pages and opening_sha256 accurately describe the model input. Selector v2 is fixed. This plan was post-edited and still requires human source review; no claim of regeneration from the full introduction.
- CCIE 别名候选明细（本地）：`.\cache\eval_aliases\retro-abortion.json`

```json
{
  "x_concept": "各州堕胎合法化时点及合法化后堕胎实施率（出生队列暴露程度）",
  "y_concept": "州级犯罪率（谋杀率、暴力犯罪率、财产犯罪率）及出生队列犯罪参与",
  "x_jel_guess": [
    "J13",
    "K14",
    "I18"
  ],
  "y_jel_guess": [
    "K42",
    "J13"
  ],
  "design": "DID",
  "design_subtype": "州级堕胎合法化时点差异的阶梯式DID（出生队列暴露）",
  "variation_source": "各州堕胎合法化时间差异（1970年部分州率先合法化，1973年全国性裁决推及其余州）及受影响出生队列随时间逐步进入高犯罪年龄区间所形成的渐进暴露",
  "unit": "州-年（及出生队列）",
  "sample": "美国各州，时间跨度覆盖1970年代堕胎合法化前后至1990年代末，涵盖合法化前后出生的多个队列",
  "suspected_motifs": [
    "DID-TWFE-STAGGERED",
    "DID-CONCURRENT",
    "DID-SELECTION-TIMING",
    "ANY-SPILLOVER",
    "DID-CONTROL-CHOICE",
    "DID-CONTINUOUS",
    "DID-PT-TREND"
  ],
  "expansion_terms": [
    "堕胎合法化",
    "Roe v. Wade",
    "出生队列犯罪",
    "州级犯罪率面板",
    "堕胎实施率",
    "犯罪率下降解释",
    "队列暴露效应",
    "阶梯式合法化",
    "跨州流动获取堕胎"
  ],
  "as_of_year": 2000,
  "exclude_paper_ids": [
    "ccie-11987_nber",
    "ccie-25863_nber",
    "ccie-w11987",
    "donohue2001crime",
    "donohue2008crime",
    "foote2008crime"
  ]
}
```

## 需重点核对

rainfall 的 gold_motifs 仅有 IV-INSTRUMENT-SPEC，这是现有 CritiqueCard 的实际标签；ANY-DYNAMICS 虽在 Comment ThreatCard 中出现，但没有擅自补进 gold。
机构与堕胎案例 cutoff=2000，来自已核验的工作论文版本；是否希望改用正式发表年属于评测口径决定。
模糊别名会保守包含同一作者、相近标题的其他版本，也可能误匹配；不要仅凭自动分数确认。

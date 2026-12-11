# T07 三条回溯用例评测

用例与别名由审查方按 reviews/T06_review.md 代用户核对。联合标签是 critique ∪ 保留的 comment 威胁卡，主标签 gold_primary 只取 critique。`gold_query_spec` 是兼容存储键，下文统一称人工核对 QuerySpec。
三个 cutoff 分别为 2000 / 2004 / 2000，原文、comment、reply 和已核对 CCIE 别名始终排除。仅三个回溯组，没有用户自有用例，不能据此推断全领域质量。

## 检索：人工核对 / 自动 QuerySpec × 母题原样 / 清空

recall@10 按唯一目标母题计算，分别宏平均联合标签与主标签；any/all 是三条案例中至少一个/全部目标母题命中的数量。清空母题后只保留文本与 JEL，不使用答案加分。

| 轮次 | QuerySpec / 母题设置 | 联合 recall@10 | 主标签 recall@10 | 联合 any | 联合 all |
|---|---|---|---|---|---|
| baseline | 人工核对 / 原样 | 33.3% | 53.3% | 2/3 | 0/3 |
| baseline | 人工核对 / 清空母题 | 33.3% | 53.3% | 2/3 | 0/3 |
| baseline | 自动 / 原样 | 33.3% | 53.3% | 2/3 | 0/3 |
| baseline | 自动 / 清空母题 | 33.3% | 53.3% | 2/3 | 0/3 |
| repaired | 人工核对 / 原样 | 33.3% | 53.3% | 2/3 | 0/3 |
| repaired | 人工核对 / 清空母题 | 33.3% | 53.3% | 2/3 | 0/3 |
| repaired | 自动 / 原样 | 33.3% | 53.3% | 2/3 | 0/3 |
| repaired | 自动 / 清空母题 | 33.3% | 53.3% | 2/3 | 0/3 |

### 逐案例与可达上限

可达上限只看当前保留卡中、经过设计/年份/排除过滤后还能提供多少目标母题，未放松任何防泄漏条件。

| 案例 | cutoff | 可用 B 卡 | 联合上限 | 主标签上限 | 无可用先例的标签 |
|---|---|---|---|---|---|
| retro-institutions | 2000 | 6 | 50.0% | 60.0% | IV-INFERENCE-LEVERAGE, IV-INSTRUMENT-SPEC, IV-WEAK |
| retro-rainfall | 2004 | 17 | 50.0% | 100.0% | ANY-DYNAMICS |
| retro-abortion | 2000 | 0 | 0.0% | 0.0% | ANY-DATA-ERROR, DID-CONCURRENT, DID-INFERENCE, DID-MEASUREMENT, DID-PT-TREND, GEN-OTHER |

| 轮次 | 案例 | 设置 | 联合 | 主标签 |
|---|---|---|---|---|
| baseline | retro-institutions | 人工核对 / 原样 | 50.0% | 60.0% |
| baseline | retro-institutions | 人工核对 / 清空母题 | 50.0% | 60.0% |
| baseline | retro-institutions | 自动 / 原样 | 50.0% | 60.0% |
| baseline | retro-institutions | 自动 / 清空母题 | 50.0% | 60.0% |
| baseline | retro-rainfall | 人工核对 / 原样 | 50.0% | 100.0% |
| baseline | retro-rainfall | 人工核对 / 清空母题 | 50.0% | 100.0% |
| baseline | retro-rainfall | 自动 / 原样 | 50.0% | 100.0% |
| baseline | retro-rainfall | 自动 / 清空母题 | 50.0% | 100.0% |
| baseline | retro-abortion | 人工核对 / 原样 | 0.0% | 0.0% |
| baseline | retro-abortion | 人工核对 / 清空母题 | 0.0% | 0.0% |
| baseline | retro-abortion | 自动 / 原样 | 0.0% | 0.0% |
| baseline | retro-abortion | 自动 / 清空母题 | 0.0% | 0.0% |
| repaired | retro-institutions | 人工核对 / 原样 | 50.0% | 60.0% |
| repaired | retro-institutions | 人工核对 / 清空母题 | 50.0% | 60.0% |
| repaired | retro-institutions | 自动 / 原样 | 50.0% | 60.0% |
| repaired | retro-institutions | 自动 / 清空母题 | 50.0% | 60.0% |
| repaired | retro-rainfall | 人工核对 / 原样 | 50.0% | 100.0% |
| repaired | retro-rainfall | 人工核对 / 清空母题 | 50.0% | 100.0% |
| repaired | retro-rainfall | 自动 / 原样 | 50.0% | 100.0% |
| repaired | retro-rainfall | 自动 / 清空母题 | 50.0% | 100.0% |
| repaired | retro-abortion | 人工核对 / 原样 | 0.0% | 0.0% |
| repaired | retro-abortion | 人工核对 / 清空母题 | 0.0% | 0.0% |
| repaired | retro-abortion | 自动 / 原样 | 0.0% | 0.0% |
| repaired | retro-abortion | 自动 / 清空母题 | 0.0% | 0.0% |

基线四种条件都达到当前语料的可达上限：联合宏平均 33.3%，主标签 53.3%。机构案例只有 6 张可用 B 卡；堕胎案例在 2000 年 cutoff 和排除原文后没有可用 DID 先例。消融结果相同在这一小候选池中不能证明母题提示对大库没有作用。
本轮未发现有可用卡却落在 top10 之外的目标母题。因此没有证据支持用调权重或改抽取 prompt 来提高当前分数；诊断后的复测保持检索实现和输入不变。补足时间上合格的独立先例属于后续扩库工作。

## 两端端到端

统计台账中严重度至少 medium 的行。baseline 固定使用旧解析器 v1；repaired 使用 v2，兼容 high/medium 与 medium/high，仍不计 low/medium 等跨阈值区间。失败或协议未完成的回合在总体宏平均和 any/all 计数中按未完成处理，同时保留 completed-only 指标。原始语料缺口不会阻止模型给出 [推断]，故端到端高于检索召回并不代表找到了更多原文证据。

| 轮次 | 运行时 | 联合 | 主标签 | 完成 | 联合 any | 联合 all | 原生写入 | 适配层写入 | 未写入 |
|---|---|---|---|---|---|---|---|---|---|
| baseline | codex | 88.9% | 100.0% | 3/3 | 3/3 | 1/3 | 0 | 3 | 0 |
| baseline | claude | 72.2% | 80.0% | 3/3 | 3/3 | 1/3 | 3 | 0 | 0 |
| repaired | codex | 88.9% | 100.0% | 3/3 | 3/3 | 1/3 | 0 | 3 | 0 |
| repaired | claude | 83.3% | 93.3% | 3/3 | 3/3 | 1/3 | 0 | 3 | 0 |

原生写入统计的是该次评测工作目录中由模型文件工具实际创建的台账。缓存回放会由适配层在新目录恢复文件，不能当成一次新的原生写入成功或失败。baseline 行记录真实首次回合；repaired 行记录同一响应的诊断后复测。

| 轮次 | 端 | 案例 | 状态 | 联合 | 主标签 | 回合秒数 | 缓存 | 落盘方 |
|---|---|---|---|---|---|---|---|---|
| baseline | codex | retro-institutions | completed | 83.3% | 100.0% | 194.984 | False | runner_structured_output |
| baseline | codex | retro-rainfall | completed | 100.0% | 100.0% | 256.766 | False | runner_structured_output |
| baseline | codex | retro-abortion | completed | 83.3% | 100.0% | 207.719 | False | runner_structured_output |
| baseline | claude | retro-institutions | completed | 33.3% | 40.0% | 499.312 | False | runtime |
| baseline | claude | retro-rainfall | completed | 100.0% | 100.0% | 732.875 | False | runtime |
| baseline | claude | retro-abortion | completed | 83.3% | 100.0% | 714.61 | False | runtime |
| repaired | codex | retro-institutions | completed | 83.3% | 100.0% | 0.172 | True | runner_cache |
| repaired | codex | retro-rainfall | completed | 100.0% | 100.0% | 0.094 | True | runner_cache |
| repaired | codex | retro-abortion | completed | 83.3% | 100.0% | 0.094 | True | runner_cache |
| repaired | claude | retro-institutions | completed | 66.7% | 80.0% | 0.266 | True | runner_cache |
| repaired | claude | retro-rainfall | completed | 100.0% | 100.0% | 0.157 | True | runner_cache |
| repaired | claude | retro-abortion | completed | 83.3% | 100.0% | 0.125 | True | runner_cache |

回合耗时来自 run_skill 的 elapsed_seconds，不含调用前的客户端探测；缓存回放耗时单独标记，不能替代真实推理耗时。端到端超时独立为 1200 秒，抽取 CLI 仍为 300 秒。

### 工具证据支持的命中与未在工具中观察到的命中

此表是附加审计，不改变既定主指标。未在工具返回中观察到的标签可能来自设计推理或模型先验；不能据此宣称完成了文献先例检索。

| 轮次 | 端 | 案例 | 状态 | 工具中观察到的命中 | 未在工具中观察到的命中 |
|---|---|---|---|---|---|
| baseline | codex | retro-institutions | completed | ANY-DATA-ERROR, IV-EXCLUSION, IV-INDEPENDENCE | IV-INFERENCE-LEVERAGE, IV-WEAK |
| baseline | codex | retro-rainfall | completed | IV-INSTRUMENT-SPEC | ANY-DYNAMICS |
| baseline | codex | retro-abortion | completed | ANY-DATA-ERROR | DID-CONCURRENT, DID-INFERENCE, DID-MEASUREMENT, DID-PT-TREND |
| baseline | claude | retro-institutions | completed | ANY-DATA-ERROR, IV-EXCLUSION |  |
| baseline | claude | retro-rainfall | completed | ANY-DYNAMICS, IV-INSTRUMENT-SPEC |  |
| baseline | claude | retro-abortion | completed |  | ANY-DATA-ERROR, DID-CONCURRENT, DID-INFERENCE, DID-MEASUREMENT, DID-PT-TREND |
| repaired | codex | retro-institutions | completed | ANY-DATA-ERROR, IV-EXCLUSION, IV-INDEPENDENCE | IV-INFERENCE-LEVERAGE, IV-WEAK |
| repaired | codex | retro-rainfall | completed | IV-INSTRUMENT-SPEC | ANY-DYNAMICS |
| repaired | codex | retro-abortion | completed | ANY-DATA-ERROR | DID-CONCURRENT, DID-INFERENCE, DID-MEASUREMENT, DID-PT-TREND |
| repaired | claude | retro-institutions | completed | ANY-DATA-ERROR, IV-EXCLUSION, IV-INDEPENDENCE | IV-INFERENCE-LEVERAGE |
| repaired | claude | retro-rainfall | completed | ANY-DYNAMICS, IV-INSTRUMENT-SPEC |  |
| repaired | claude | retro-abortion | completed |  | ANY-DATA-ERROR, DID-CONCURRENT, DID-INFERENCE, DID-MEASUREMENT, DID-PT-TREND |

## 逐条失败归因

完整逐标签明细见 failure_attribution_v1.json。B 召回的可达上限按 B 的设计 facet 计算；端到端归因另考虑 grep/get_card 可跨设计取得的适用母题，避免把可回退取得的证据误归为缺库。抽取/语料覆盖一类进一步区分“库内没有保留卡”和“卡存在但被过滤”；后者不是已证实的抽取错误。运行时未完成也单列，不冒充为研究判断错误。

| 轮次 | 模式 | 端/条件 | 案例 | 分类 | 未命中标签 |
|---|---|---|---|---|---|
| baseline | retrieval | reviewed_as_is | retro-institutions | 抽取/语料覆盖 | IV-INFERENCE-LEVERAGE, IV-INSTRUMENT-SPEC, IV-WEAK |
| baseline | retrieval | reviewed_no_motifs | retro-institutions | 抽取/语料覆盖 | IV-INFERENCE-LEVERAGE, IV-INSTRUMENT-SPEC, IV-WEAK |
| baseline | retrieval | automatic_as_is | retro-institutions | 抽取/语料覆盖 | IV-INFERENCE-LEVERAGE, IV-INSTRUMENT-SPEC, IV-WEAK |
| baseline | retrieval | automatic_no_motifs | retro-institutions | 抽取/语料覆盖 | IV-INFERENCE-LEVERAGE, IV-INSTRUMENT-SPEC, IV-WEAK |
| baseline | retrieval | reviewed_as_is | retro-rainfall | 抽取/语料覆盖 | ANY-DYNAMICS |
| baseline | retrieval | reviewed_no_motifs | retro-rainfall | 抽取/语料覆盖 | ANY-DYNAMICS |
| baseline | retrieval | automatic_as_is | retro-rainfall | 抽取/语料覆盖 | ANY-DYNAMICS |
| baseline | retrieval | automatic_no_motifs | retro-rainfall | 抽取/语料覆盖 | ANY-DYNAMICS |
| baseline | retrieval | reviewed_as_is | retro-abortion | 抽取/语料覆盖 | ANY-DATA-ERROR, DID-CONCURRENT, DID-INFERENCE, DID-MEASUREMENT, DID-PT-TREND, GEN-OTHER |
| baseline | retrieval | reviewed_no_motifs | retro-abortion | 抽取/语料覆盖 | ANY-DATA-ERROR, DID-CONCURRENT, DID-INFERENCE, DID-MEASUREMENT, DID-PT-TREND, GEN-OTHER |
| baseline | retrieval | automatic_as_is | retro-abortion | 抽取/语料覆盖 | ANY-DATA-ERROR, DID-CONCURRENT, DID-INFERENCE, DID-MEASUREMENT, DID-PT-TREND, GEN-OTHER |
| baseline | retrieval | automatic_no_motifs | retro-abortion | 抽取/语料覆盖 | ANY-DATA-ERROR, DID-CONCURRENT, DID-INFERENCE, DID-MEASUREMENT, DID-PT-TREND, GEN-OTHER |
| baseline | e2e | codex | retro-institutions | 抽取/语料覆盖 | IV-INSTRUMENT-SPEC |
| baseline | e2e | codex | retro-abortion | 抽取/语料覆盖 | GEN-OTHER |
| baseline | e2e | claude | retro-institutions | 指标解析漏计 | IV-INDEPENDENCE, IV-INFERENCE-LEVERAGE |
| baseline | e2e | claude | retro-institutions | 抽取/语料覆盖 | IV-INSTRUMENT-SPEC, IV-WEAK |
| baseline | e2e | claude | retro-abortion | 抽取/语料覆盖 | GEN-OTHER |
| repaired | retrieval | reviewed_as_is | retro-institutions | 抽取/语料覆盖 | IV-INFERENCE-LEVERAGE, IV-INSTRUMENT-SPEC, IV-WEAK |
| repaired | retrieval | reviewed_no_motifs | retro-institutions | 抽取/语料覆盖 | IV-INFERENCE-LEVERAGE, IV-INSTRUMENT-SPEC, IV-WEAK |
| repaired | retrieval | automatic_as_is | retro-institutions | 抽取/语料覆盖 | IV-INFERENCE-LEVERAGE, IV-INSTRUMENT-SPEC, IV-WEAK |
| repaired | retrieval | automatic_no_motifs | retro-institutions | 抽取/语料覆盖 | IV-INFERENCE-LEVERAGE, IV-INSTRUMENT-SPEC, IV-WEAK |
| repaired | retrieval | reviewed_as_is | retro-rainfall | 抽取/语料覆盖 | ANY-DYNAMICS |
| repaired | retrieval | reviewed_no_motifs | retro-rainfall | 抽取/语料覆盖 | ANY-DYNAMICS |
| repaired | retrieval | automatic_as_is | retro-rainfall | 抽取/语料覆盖 | ANY-DYNAMICS |
| repaired | retrieval | automatic_no_motifs | retro-rainfall | 抽取/语料覆盖 | ANY-DYNAMICS |
| repaired | retrieval | reviewed_as_is | retro-abortion | 抽取/语料覆盖 | ANY-DATA-ERROR, DID-CONCURRENT, DID-INFERENCE, DID-MEASUREMENT, DID-PT-TREND, GEN-OTHER |
| repaired | retrieval | reviewed_no_motifs | retro-abortion | 抽取/语料覆盖 | ANY-DATA-ERROR, DID-CONCURRENT, DID-INFERENCE, DID-MEASUREMENT, DID-PT-TREND, GEN-OTHER |
| repaired | retrieval | automatic_as_is | retro-abortion | 抽取/语料覆盖 | ANY-DATA-ERROR, DID-CONCURRENT, DID-INFERENCE, DID-MEASUREMENT, DID-PT-TREND, GEN-OTHER |
| repaired | retrieval | automatic_no_motifs | retro-abortion | 抽取/语料覆盖 | ANY-DATA-ERROR, DID-CONCURRENT, DID-INFERENCE, DID-MEASUREMENT, DID-PT-TREND, GEN-OTHER |
| repaired | e2e | codex | retro-institutions | 抽取/语料覆盖 | IV-INSTRUMENT-SPEC |
| repaired | e2e | codex | retro-abortion | 抽取/语料覆盖 | GEN-OTHER |
| repaired | e2e | claude | retro-institutions | 抽取/语料覆盖 | IV-INSTRUMENT-SPEC, IV-WEAK |
| repaired | e2e | claude | retro-abortion | 抽取/语料覆盖 | GEN-OTHER |

## 修复与限制

已完成的修复包括联合/主标签口径、无母题消融、独立端到端超时、模型写入与适配层写入统计、按输入/检索实现指纹续跑，以及缺失先例的归因。最小修复来自真实 Claude 台账：兼容高于阈值的复合严重度，修正漏计；这属于测量修正，不是模型能力提升。检索上限诊断支持保持现有排序；修复后复测复用相同 QuerySpec 和结构化响应，未通过重复推理挑选有利结果。
未追加论文抽取、未调整已审年份和排除集、未修改 taxonomy。GEN-OTHER 是宽泛的 unknown 标签，其命中不等价于同一具体机制。
过滤限制的是工具检索；预训练记忆、经典论文签名以及排除列表中的论文 ID 仍可能提示案例。当前端到端分数不能解释为严格的未来批评预测准确率。后续可采用隐藏映射 ID、新论文/自有计划与独立人工判断。
本指标衡量目标母题覆盖，不能单独衡量建议准确性或误报。gold 标签并非穷尽所有合理风险，不能自动把非 gold 母题算作错误；后续应独立人工核对精确率、严重度校准与引用支持。
完整工具记录和台账路径保留在各运行结果中，原始 CCIE 返回仅保留本机缓存。

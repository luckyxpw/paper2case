# T07 评测、归因与使用文档

## Done

已处理 reviews/T06_review.md，审查文件先单独提交为 6a333bc。已按授权修订三条计划、合并保留 Comment 标签、保留 gold_primary，并清除用例/别名待审标记。

- 3 案例 × 2 QuerySpec 来源 × 2 母题设置，报告联合/主标签的检索指标。
- Codex 与 Claude 各运行三个真实端到端回合，逐项记录运行状态、耗时、来源与落盘方。
- 完成失败归因与可达上限核查，诊断后复测与基线分文件保存。
- README 已分使用者与扩库者两部分，说明安装、自己的研究目录、写入模式、缓存/限流及扩库命令。

详细评测全文见 [eval/results_v1.md](../eval/results_v1.md)。T07 完成后停下，按审查意见暂不打 v1.0 tag，T09 未执行。

## Stats

379 passed (final full suite)。
知识库仍为 155 张保留威胁卡、3 张批评卡；未增加抽取调用。
usage.jsonl：149 → 158，新增 9 条事件（成功 9 / 失败 0）。
已报告 token 计数合计：`{"input_tokens": 684857, "output_tokens": 170888, "cache_read_input_tokens": 1443347, "cache_creation_input_tokens": 286384}`；不同 CLI 的 input/cache 口径不同，未知值不视为零，不换算订阅美元费用。
诊断后两端回放均命中网关缓存=True；复测未重复计费的证据见 T07_replay_proof.json。

## Samples

固定样例集为审查通过的 institutions / rainfall / abortion 三组，不另从结果中挑样本。逐案例分数、实际回合耗时、写入方和工具证据支持情况都列在 eval/results_v1.md。
rainfall 联合标签包含 ANY-DYNAMICS；primary 仅 IV-INSTRUMENT-SPEC。abortion 的计划已去掉“原文提出的”并使用“刑事司法与经济环境控制变量”。

## Failures

Claude 真实台账使用 high/medium、medium/high，旧指标解析器漏计；已修复为两端都达到 medium 才计入，low/medium 仍不计。基线 v1 与复测 v2 使用同一原始响应，因此分数变化属于测量修正。
检索未命中的目标母题均没有经过过滤后仍可用的保留卡，当前检索已达到该语料上限。这里不能靠排序修复制造不存在的独立历史先例。
端到端的运行失败、未召回与判断遗漏逐条见 eval/failure_attribution_v1.json；成功命中但没有工具证据支持的标签另列，避免把推断当成检索成果。
Codex 原生写入受策略限制时采用已获接受的适配层落盘；是否完成实际写入由 artifact_writer 与 ledger_created_by_runtime 分开记录。

## Deviations

审查意见优先于 CODEX_PROMPTS：不打 v1.0 tag。语料维持 19 篇，未替用户添加自有研究计划。
本轮最小修复集中在评测与运行时。基线已经召回全部可用目标母题，缺少合理的抽取/排序改动；诊断后复测明确保留同一检索实现，不能解读为通过调参提升了召回。

## Open questions

v2 建议：补充 2000 年前、且不属于被评组的 DID/IV 威胁先例；扩大独立 Comment 组与用户自有案例；将 GEN-OTHER 细分为可比机制；评测隐藏论文身份映射，并增加精确率、严重度校准、引用准确性/判断合理性的独立人工评分。
是否扩大语料、补充方法母题或进入 T09，留给人类/审查方决定。本轮到此停下。

## How to verify

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe eval/run_eval.py --mode retrieval --phase baseline --dry-run
.\.venv\Scripts\python.exe eval/run_eval.py --mode retrieval --phase repaired
.\.venv\Scripts\python.exe eval/run_eval.py --mode e2e --runtime codex --phase repaired
.\.venv\Scripts\python.exe eval/run_eval.py --mode e2e --runtime claude --phase repaired
.\.venv\Scripts\python.exe -m p2c doctor
```

已完成的同指纹结果会跳过；改变输入、实现或配置会改变断点指纹，可能产生新调用。README 中 Codex 工作区写入与 Skill 位置依据官方文档，并沿用本机已核验参数，不更换账号模型。

只读规格 SHA-256：
```json
{
  "docs/PLAN_v1.md": "e9f5001b843df72a3899be37ad99d43079b060ccab439ea65fae2c1524bd1ded",
  "specs/threat_taxonomy_v1.yaml": "57a7a240a5832dcd0e553f398b913d03d99795492f55e9cdde39ed624c7b9ac8",
  "specs/diagnostics_v1.yaml": "0c1d26285367defe694ccab1336c71a238484b0b8c17c8063e018124df4713fb"
}
```

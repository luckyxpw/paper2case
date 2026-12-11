# T03 implementation

## Done
实现按 design/role 约束的响应 schema、适用 taxonomy 完整名称和机制注入、三次独立 run_id 抽取、逐次检查点和证据审计、按 motif 的 distinct-run agreement 聚合、不同 threat_statement 的完整链接聚类、正文选择证据通过数最多的单次抽取、独立低置信度 parquet。comment 的 paper_id 为原文，原始来源、来源年份和所选 run 保存在 kb/cards_threat_provenance.json，原文与 comment 不会覆盖彼此。

## Stats
pytest 313 passed。dry-run 精确列出 16 篇、48 次请求；reply 和 police 不在范围内。实际模型运行报告另见后续 T03_pilot.md。

## Samples
单测验证部分失败后只补缺失 run、完成后重跑零 provider 调用、空结果仍有明确 Arrow 类型、comment 目标归属与原文不同来源的卡片 ID。

## Failures
目前未发现实现测试失败。

## Deviations
最终 agreement 按同母题内同语句簇的跨轮支持数计算，原母题整体频率另行保留供审查。初稿口径的修订理由与可回退对照见 T03_pilot.md 及 T03_agreement_policy_comparison.json。页码重定位政策见 T03_page_relocation.md。

## Open questions
CLI 不提供精确 temperature/max_tokens 控制，沿用已接受的后端限制，完整记录实际 provider 和参数忽略信息。后续时间过滤应使用 comment 卡的来源年份，而不是只以被批评原文的年份过滤；来源信息已保留在 sidecar，过滤逻辑留待 T04/T05。

## How to verify
运行 .venv/Scripts/python.exe -m pytest -q；.venv/Scripts/python.exe -m p2c threats --dry-run --limit 16。运行 pilot 用同一命令去掉 --dry-run，完成后必须停在 GATE。

## Pilot 后口径修订

最终聚合采用同母题内同一语句簇的跨轮支持数，原母题频率保留在 sidecar；避免稳定母题下不同威胁互投。该解释性偏离及保守性理由见 T03_pilot.md 的 Deviations。最终测试以 T03_verification.json 为准。

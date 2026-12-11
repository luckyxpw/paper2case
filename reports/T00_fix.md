# T00-fix 按阶段采样与 CCIE 证据

## Done

- 阅读审查方更新的 PLAN §4、§5.2；仅实现用户指定的本次修正，CLI provider 留待独立 T01b。
- 新增 `llm.stages.design/threats/critique`，默认分别为 0/8192、0.7/16000、0/8192；threats 的 token 上限配置至少 16000。temperature 支持 null，并在两个 provider 请求中省略该字段。
- `LLMClient.complete(stage=...)` 根据阶段取采样参数；默认 design。阶段进入 effective_system、缓存和用量元数据，三个阶段不互相复用缓存。顶层采样字段为旧接口保留；complete 始终采用 stages 配置。
- Evidence 增加 origin，paper_text 必须有正页码；ccie_snippet 必须 page=null、verified=false。ccie_light 的 DesignCard 可为空证据或仅有 CCIE 片段；self/论文抽取/威胁/批评要求论文文本证据。
- 重新导出 10 份 JSON Schema，新增采样参数与来源约束测试。

## Stats

- 真实 LLM 调用和费用：0；测试使用 mock。
- pytest：90 passed in 7.31s。

## Samples

```yaml
stages:
  design: {temperature: 0.0, max_tokens: 8192}
  threats: {temperature: 0.7, max_tokens: 16000}
  critique: {temperature: 0.0, max_tokens: 8192}
```

CCIE 证据样式：`{"quote":"上游 claim_snippets 原文", "page":null, "verified":false, "origin":"ccie_snippet"}`。不参与未来论文证据通过率计算。

## Failures

无真实 API 测试；本任务不需要密钥。首轮有 1 项旧测试仍假设 page 为非空整数；已改为检查 nullable Schema 中整数分支的约束保留情况。

## Deviations

无；按 PLAN 同时拒绝 CCIE 片段带非空页码，防止被误当作论文原文。

## Open questions

无。本次读入的审查方修改（AGENTS.md、docs/PLAN_v1.md、docs/CODEX_PROMPTS.md）保持原样、未纳入本次代码提交。

## How to verify

```powershell
Set-Location -LiteralPath '.'
& '.\.venv\Scripts\python.exe' -m p2c schemas export
& '.\.venv\Scripts\python.exe' -m pytest -q
```

本次开始记录的 SHA-256：

```text
docs/PLAN_v1.md e2d23c941db97d53110769b27de545267f8ae80077ab959add724a480f409240
docs/CODEX_PROMPTS.md 5d1e19733a02e5f823336652cf59472f198ed0acfaf2eb711fbf2ec133efe8d8
AGENTS.md 8e1c241dd4d9a4d309cb9e358a7bfd3859c43e45998825c5d884b18f1926e507
specs/threat_taxonomy_v1.yaml 3db04ae990cfddaa90ebd9eef115bc0164a2333670db190430f0727555123f8a
```

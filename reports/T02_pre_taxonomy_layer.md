# T02-pre taxonomy layer

## Done

- [x] 审查方更新单独提交为 `b14d176`：`docs: taxonomy v2 layer field`。
- [x] taxonomy 的 layer 为必填枚举 estimation / inference / identification / unknown；GEN-OTHER 必须为 unknown，其余母题禁止 unknown。
- [x] 提供 Taxonomy.layer_of(motif_id) 和模块级 layer_of(motif_id)；未知 ID 报 KeyError，不猜测分类。
- [x] ThreatCard.layer 为必填字段，并按已校验 taxonomy 检查一致性；ExtractedThreat 与 ThreatExtraction 不要求或接受 layer，后续持久化代码应按母题填入。
- [x] 重新导出 JSON Schema，只有 ThreatCard.json 内容变化。

## Stats

taxonomy v2 共 37 个母题。pytest：187 passed in 25.19s；逐一验证所有母题的 layer 查找及卡片校验，覆盖缺字段、非法枚举、GEN-OTHER 例外、层级不一致与 LLM 响应拒绝 layer。

## Samples

`DID-TWFE-STAGGERED → estimation`；`IV-WEAK → inference`；`SSIV-SHARES → identification`；`GEN-OTHER → unknown`。

## Failures

无。旧测试中 taxonomy.version=1 的断言已按人类更新调整为 2。

## Deviations

无；未改写人类提供的 PLAN 或 taxonomy 内容。

## Open questions

无。本提交只覆盖前置 layer 变更，T02 PDF 文本和六篇设计卡 pilot 随后执行。

## How to verify

```powershell
Set-Location -LiteralPath '.'
& '.\.venv\Scripts\python.exe' -m p2c schemas export
& '.\.venv\Scripts\python.exe' -m pytest -q
```

开始执行时记录的 SHA-256（文件工作区字节）：

```text
docs/PLAN_v1.md ace45630a3434d4a103b0ec016c35b81f1edea341607df2c26a35f0971d81cc1
specs/threat_taxonomy_v1.yaml 59da51275873fa253a6e055803ccfc3192ebe14b0fd333d7e7fd8e834e407c61
```

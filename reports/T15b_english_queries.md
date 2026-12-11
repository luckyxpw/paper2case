# T15b 英文检索字段与CJK警告

已完成T15b：Skill保留中文研究描述，增加英文检索短语x_query_en/y_query_en；A/B服务端对CJK输入、返回BM25全零给出警告。查询分数、排序和配额不变；没有调用模型。全部 572 项测试通过。

## Done

- 已处理 `reviews/T15b_pre_review.md`，已读取 `reviews/T16_pre_review_addendum.md`。两份追加文件及审查方PLAN/STATUS先独立提交 `4b648d6`（`docs: T15b and T16 addendum`），未改正文。
- Skill第0.5步第1/4条及第2步要求A路x/y/expansion_terms、B路threat_text、grep_kb.pattern一律用英文关键词短语；中文研究想法由助手翻译并加必要同义词。确认①同时展示中文概念与英文查询短语。
- QuerySpec在唯一源schemas.py新增两个可选NonEmpty字段，旧用例可不提供；同步导出QuerySpec.json。没有手改taxonomy或其他规格，其他导出Schema未变。README/USAGE同步说明中文描述与英文检索的分工。
- A/B在结果选择完成后附加warnings，不改变计算和排序。CJK检查覆盖常用汉字、日文假名、韩文；非空返回的BM25分量全部为0时再加一条警告。英文非零查询不增加警告；纯英文但全零时仍提醒非关键词排序信号。
- 追加测试验证CJK/英文/扩展词、全零与非零，以及旧QuerySpec兼容；用真实知识库保存改动前后A/B返回，除warnings外字典逐项完全一致。Skill quick_validate通过。未改评分器，因此“说”的否定词备注留待后续。

## Stats

全套pytest：**572 passed**，JUnit 205.39秒；定向测试74 passed；新增模型调用0、用量日志SHA-256不变。知识库、卡片内容、taxonomy和评分器哈希不变。

新Skill源码SHA-256：`aff3b9122f393ec07390a1dbba74c1555c79927e486d2c1a999a70ed864c0fb7`。`x_query_en/y_query_en`字段可选只用于读取旧格式，新增研究按Skill填写英文字段。服务端不会自动翻译查询。

## Samples

固定design=DID、x_jel=[Q58,Q52]、y_jel=[L60,O14,D24]、k=10：

- 中文x：中国2015年新环保法实施带来的监管变化、高污染行业更严格执法；y：制造业上市公司营业收入、就业和投资。
- 英文x：China 2015 new Environmental Protection Law regulation stricter enforcement high-pollution industries；y：manufacturing listed firms revenue employment investment。
- 以下每组的“修改前→后”均指相同查询在服务端加警告前后的比较；中英文查询之间的不同来自查询词，未调排序。

| 排名 | 中文card_id | 中文BM25（前→后） | 英文card_id | 英文BM25（前→后） |
|---:|---|---|---|---|
| 1 | D:ccie-dp12504 | 0.000000 → 0.000000 | D:ccie-w26540 | 0.840932 → 0.840932 |
| 2 | D:ccie-w26540 | 0.000000 → 0.000000 | D:ccie-dp16987 | 1.000000 → 1.000000 |
| 3 | D:ccie-w28962 | 0.000000 → 0.000000 | D:ccie-w22636 | 0.667306 → 0.667306 |
| 4 | D:ccie-dp12069 | 0.000000 → 0.000000 | D:ccie-w18337 | 0.654360 → 0.654360 |
| 5 | D:ccie-dp12568 | 0.000000 → 0.000000 | D:ccie-w30494 | 0.553536 → 0.553536 |
| 6 | D:ccie-dp13877 | 0.000000 → 0.000000 | D:ccie-dp12069 | 0.536200 → 0.536200 |
| 7 | D:ccie-dp14026 | 0.000000 → 0.000000 | D:ccie-w27790 | 0.682079 → 0.682079 |
| 8 | D:ccie-dp14155 | 0.000000 → 0.000000 | D:ccie-w17210 | 0.498002 → 0.498002 |
| 9 | D:ccie-dp14893 | 0.000000 → 0.000000 | D:ccie-dp15622 | 0.634512 → 0.634512 |
| 10 | D:ccie-dp15517 | 0.000000 → 0.000000 | D:ccie-dp16780 | 0.572924 → 0.572924 |

中文查询收到CJK与BM25全零两条warning，英文查询无warning。B路另用中文“环保法监管与处理前趋势”及英文“environmental regulation pre-treatment trends”核对，相同查询修改前后的所有返回分数、顺序、过滤器、配额均不变。完整前10与警告见 [T15b_verification.json](T15b_verification.json)。

## Failures

最终测试无失败。中文BM25全零是本次提示要暴露的问题，服务端保留返回以兼容现有调用，由助手按Skill重新用英文查询；不将JEL/design加分误作关键词命中。

## Deviations

只新增返回诊断与可选查询字段，没有翻译模型、切词器或排序改动。生成的QuerySpec.json按AGENTS允许的Schema导出例外更新；其他specs文件未改。没有e2e，没有重抽或重建库。

## Open questions

无本轮阻塞。中文论文参与检索的字段与中文去重/引文处理留给T16补充报告及之后3–5篇中文试点，不在本任务实现。

## How to verify

```powershell
.venv/Scripts/python.exe -X utf8 -m pytest -q
.venv/Scripts/python.exe -X utf8 -m p2c schemas export --dry-run
git rev-parse 'v1.2.1^{}'
```

本轮提交 `T15b: English retrieval queries, CJK warning`，本地v1.2.1从T15提交 `77d4838bad06e95f2815bd59a89e7b6f447e4214` 移到包含本报告的T15b提交，沿用原标签说明。没有push。按追加预审，提交后继续T16，候选清单完成后停在GATE。

请运行 `uv run python -m p2c install --target codex` 更新Skill复制件，重开Codex及MCP会话，再通过doctor核对内容匹配；本轮没有自动覆盖已安装Skill。

# T01 CCIE 导入与 S3 候选

## Done

- 下载固定上游版本的 4 个 Parquet，仅读取数据，不执行上游脚本；已存在文件跳过。
- 先生成完整数据字典，再按实际列名、EO≥4 和方法筛选构建并校验轻量设计卡。
- 生成方法使用基率、领域分层候选、空 papers 清单与 8 组待人工核对的 S2 种子。
- 长任务按产物续跑，支持 --limit / --dry-run；有限运行产物使用 _limitN 后缀。规则版本改变时备份并重建派生卡片/基率；草稿和 PDF 状态改变时重新合并清单、过滤候选，不重复下载原始数据。

## Stats

上游提交：`b61a86736ccf6ec58428404f44ac32882808523a`。真实 LLM 调用、token 和费用均为 0。

图谱行数：1223610；论文数：46014；EO≥4 的目标方法边：22999。

卡片数量：`{"DID": 6765, "IV": 2906, "SSIV": 46}`；候选数量：`{"IV": 80, "DID": 120, "SSIV": 46}`。

metadata 对应情况：`{"id_and_title_year": 9551, "unique_title_year": 15, "unmatched_metadata": 151}`。

方法基率行数：465；基率使用所有 EO 的方法分类，EO≥4 仅用于轻量卡。

验证记录：`{"pytest": "132 passed in 7.96s", "validated_cards": 9717, "validated_rates": 465, "validated_candidates": 246, "excluded_s3_matches": 16, "missing_pdfs": 61, "protected_documents_and_drafts_unchanged": true, "resume_preserves_all_output_mtimes": true}`。

### 年份分布

| Design | 年份 | 卡片数 |
|---|---:|---:|
| DID | 1974 | 2 |
| DID | 1975 | 2 |
| DID | 1976 | 2 |
| DID | 1977 | 4 |
| DID | 1978 | 10 |
| DID | 1979 | 10 |
| DID | 1980 | 16 |
| DID | 1981 | 19 |
| DID | 1982 | 19 |
| DID | 1983 | 14 |
| DID | 1984 | 24 |
| DID | 1985 | 29 |
| DID | 1986 | 25 |
| DID | 1987 | 34 |
| DID | 1988 | 26 |
| DID | 1989 | 18 |
| DID | 1990 | 23 |
| DID | 1991 | 8 |
| DID | 1992 | 9 |
| DID | 1993 | 19 |
| DID | 1994 | 29 |
| DID | 1995 | 12 |
| DID | 1996 | 40 |
| DID | 1997 | 10 |
| DID | 1998 | 24 |
| DID | 1999 | 49 |
| DID | 2000 | 58 |
| DID | 2001 | 68 |
| DID | 2002 | 112 |
| DID | 2003 | 127 |
| DID | 2004 | 188 |
| DID | 2005 | 201 |
| DID | 2006 | 222 |
| DID | 2007 | 201 |
| DID | 2008 | 202 |
| DID | 2009 | 191 |
| DID | 2010 | 214 |
| DID | 2011 | 267 |
| DID | 2012 | 217 |
| DID | 2013 | 237 |
| DID | 2014 | 265 |
| DID | 2015 | 258 |
| DID | 2016 | 242 |
| DID | 2017 | 250 |
| DID | 2018 | 401 |
| DID | 2019 | 441 |
| DID | 2020 | 605 |
| DID | 2021 | 447 |
| DID | 2022 | 447 |
| DID | 2023 | 427 |
| IV | 1976 | 2 |
| IV | 1977 | 1 |
| IV | 1978 | 1 |
| IV | 1979 | 4 |
| IV | 1980 | 5 |
| IV | 1981 | 4 |
| IV | 1982 | 3 |
| IV | 1983 | 1 |
| IV | 1984 | 6 |
| IV | 1985 | 8 |
| IV | 1986 | 13 |
| IV | 1987 | 15 |
| IV | 1988 | 6 |
| IV | 1989 | 6 |
| IV | 1990 | 5 |
| IV | 1991 | 4 |
| IV | 1992 | 2 |
| IV | 1993 | 1 |
| IV | 1994 | 12 |
| IV | 1995 | 4 |
| IV | 1996 | 8 |
| IV | 1997 | 5 |
| IV | 1998 | 8 |
| IV | 1999 | 18 |
| IV | 2000 | 24 |
| IV | 2001 | 28 |
| IV | 2002 | 53 |
| IV | 2003 | 55 |
| IV | 2004 | 89 |
| IV | 2005 | 102 |
| IV | 2006 | 120 |
| IV | 2007 | 110 |
| IV | 2008 | 100 |
| IV | 2009 | 119 |
| IV | 2010 | 120 |
| IV | 2011 | 133 |
| IV | 2012 | 105 |
| IV | 2013 | 132 |
| IV | 2014 | 118 |
| IV | 2015 | 147 |
| IV | 2016 | 91 |
| IV | 2017 | 125 |
| IV | 2018 | 170 |
| IV | 2019 | 119 |
| IV | 2020 | 224 |
| IV | 2021 | 153 |
| IV | 2022 | 183 |
| IV | 2023 | 144 |
| SSIV | 2004 | 1 |
| SSIV | 2009 | 2 |
| SSIV | 2010 | 1 |
| SSIV | 2013 | 3 |
| SSIV | 2014 | 3 |
| SSIV | 2015 | 2 |
| SSIV | 2016 | 3 |
| SSIV | 2018 | 7 |
| SSIV | 2019 | 7 |
| SSIV | 2020 | 5 |
| SSIV | 2021 | 3 |
| SSIV | 2022 | 4 |
| SSIV | 2023 | 5 |

### 领域分布（原始 is_* 标志，可多标签）

| Design | 领域 | 卡片数 |
|---|---|---:|
| DID | behavioral_economics | 256 |
| DID | development | 998 |
| DID | econometric_theory | 669 |
| DID | economic_history | 547 |
| DID | environmental_economics | 253 |
| DID | finance | 1931 |
| DID | health_economics | 917 |
| DID | industrial_organization | 423 |
| DID | labour | 1706 |
| DID | macroeconomics | 1188 |
| DID | political_economy | 336 |
| DID | public_economics | 2197 |
| DID | unclassified | 522 |
| DID | urban_economics | 371 |
| IV | behavioral_economics | 57 |
| IV | development | 539 |
| IV | econometric_theory | 425 |
| IV | economic_history | 294 |
| IV | environmental_economics | 121 |
| IV | finance | 565 |
| IV | health_economics | 395 |
| IV | industrial_organization | 191 |
| IV | labour | 820 |
| IV | macroeconomics | 521 |
| IV | political_economy | 167 |
| IV | public_economics | 882 |
| IV | unclassified | 249 |
| IV | urban_economics | 255 |
| SSIV | development | 4 |
| SSIV | econometric_theory | 2 |
| SSIV | economic_history | 4 |
| SSIV | environmental_economics | 1 |
| SSIV | finance | 3 |
| SSIV | health_economics | 2 |
| SSIV | industrial_organization | 1 |
| SSIV | labour | 31 |
| SSIV | macroeconomics | 8 |
| SSIV | political_economy | 4 |
| SSIV | public_economics | 15 |
| SSIV | unclassified | 2 |
| SSIV | urban_economics | 11 |

## Samples

完整本地报告：`reports/T01_ccie_local.md`（含所有列的数据字典、seed=42 的 10 张完整卡、20 条 SSIV 命中）。
原始下载、该本地报告与候选 CSV 保留在 .gitignore；完整 CCIE 轻量设计卡和方法使用基率按 PLAN §1.5(d) 随仓库发布，有限运行产物仍保留本地。

### 草稿合并与 PDF 可用性

草稿共 69 行；PDF 存在的条目 69 篇；papers_v1.csv 当前 81 行。
原有人工行和非空字段保留。只有 pdf_path 指向实际文件的草稿行才合并；priority/motifs/subtype/batch/revisited_by/where_to_find 以 draft_metadata JSON 写入 notes，revisited_by 另保留独立列。
--limit 运行仅生成有限 CCIE 产物，不把部分草稿写入正式 papers_v1.csv；完整运行每次重新检查 PDF。

草稿来源指纹：`{"s1_method_papers_draft.csv": {"exists": true, "rows": 33, "sha256": "e7f10e3ecac607d56c1a2137fd1d85aaafa6cf3544577664655d3b39a60b646a"}, "s1b_classic_methods_draft.csv": {"exists": true, "rows": 8, "sha256": "c2c4898c11be9ae6908c316eb86c58d6aabcc089e3774042fa70bb37f33734aa"}, "s3_applied_seed_draft.csv": {"exists": true, "rows": 28, "sha256": "47643b1c2f77fd03afee0e70b956ddf58aa408ec701f34e411a99fca089febbb"}}`。

#### 缺失 PDF

| 草稿 | paper_id | 标题 | pdf_path |
|---|---|---|---|
| — | — | 无缺失 PDF | — |

### S3 标题排除

在分层抽样前，对全部 S3 草稿做标题模糊匹配，共排除 16 条 CCIE 卡片。与 PDF 是否存在无关。
标题统一 Unicode/大小写/标点，使用 token_set_ratio ≥ 92，且较短/较长规范化标题长度比至少 0.75，避免短通用标题的子集误匹配；不按年份截断，兼容工作论文与发表版本年份不同。
排除后再填充 DID/IV/SSIV 的领域配额；完整逐条命中与分数见本地完整报告。

## Failures

无效年份行：0；目标方法但缺标题行：0；重复合格边：66。
下载器对网络异常最多重试两次；损坏/非 Parquet 响应报错并清理临时文件。未执行任何外部脚本。

## Deviations

### 实际字段映射（不推断缺失内容）

| PLAN 含义 | 实际字段及处理 |
|---|---|
| 方法 | graph.causal_inference_method，实际为小写 did / iv / event study；最后一种并入 DID |
| 置信度 | graph.edge_overlap；保留 ≥4 的边，不使用 is_method_causal_inference 代替 EO |
| x/y 与 JEL | cause/effect、jel_cause/jel_effect；按 EO 降序、cause/effect 字典序取前三条唯一边 |
| 年份 | graph.year；metadata.year_of_release 用于 ID 对应校验；必须为正整数年份 |
| paper_id | graph 的 wNNNN / DPNNNN 与 metadata 的 NNNN_nber / DPNNNN_cepr 不同；转换后还要求标题和年份一致，失败才尝试唯一标题+年份对应；歧义不填作者 |
| 领域 | graph 中 boolean 型 is_*，保留多标签；无标签为 unclassified；field=null 为全领域汇总 |
| SSIV | 只在 sources_of_exogenous_variation 与存在时的 causal_identification 执行下述改进规则，不对标题补猜 |
| 缺失字段 | 当前三个图谱分片均无 causal_identification / claim_snippets；证据为空，未构造引文和页码 |
| provenance | extraction_meta.model=external:ccie、run_id=ccie_eo4、created_at=导入 UTC 时间 |
| 未提供的设计内容 | venue、具体变量、样本、main_spec、key_result 留空；RQ 是前三条 cause→effect 的明确拼接，不声称来自全文 |

同篇论文多种目标方法时，单卡按 SSIV > IV > DID 选择；字段来源保留在本地审计。

### SSIV 关键词与规则改动

规则版本：`gp-arxiv2405.20604v2-context-v2`。参考 [Goldsmith-Pinkham, Tracking the Credibility Revolution across Fields, arXiv v2, §2.2/§2.3 与 Table 3](https://arxiv.org/html/2405.20604v2)。
该文把 Bartik/shift-share 提及与一般 IV 提及分开统计；Table 3 展示关键词的大小写、词形和通配处理，并没有给出可直接移植的完整 SSIV 正则。
本文工程扩展：Bartik、shift-share/shift share/shiftshare 和 SSIV 作为明确方法词；统一 Unicode 连字符、软连字符和空白，增加单词边界。
原来宽泛的 industry mix/composition/shares、share-weighted、immigration/enclave 线索只在上游 IV 分类中使用；exposure design 还必须出现 share 与 shock/growth 组成线索。裸露的 enclave/exposure design 不再把 DID 自动改为 SSIV。
一般 IV/2SLS/排他性词不会单独触发 SSIV。上下文条件、缩写和 Unicode 处理是本项目补充，不是声称作者原样使用了这些规则。关键词命中仍只是待核对分类。

原规则卡片分布：`{"DID": 6764, "IV": 2904, "SSIV": 49}`；新分布：`{"DID": 6765, "IV": 2906, "SSIV": 46}`；改变设计标签 3 篇。
命中依据分布：`{"explicit_method": 42, "iv_share_structure": 4}`；逐条标签变化见本地完整报告。

候选按设计分别最多 120/80/60。以首个 x-JEL 首字母为领域层，缺失时用首个 y-JEL，再用领域标志；名额足够时每个领域至少一篇，其余用比例最大余数法分配。层内优先 EO、再按 n_edges 和 ID 排序，最终 CSV 仍按 EO 降序。

### 基率分母限制

源文件没有独立的实证论文标志。这里的 share_of_empirical_papers 仅针对显式归类到以下实证方法的图谱论文，denominator_definition=explicit_empirical_methods_only：
bayesian methods, did, event study, fixed effects models, iv, machine learning methods, matching methods, rct, rdd, structural estimation, synthetic controls, var。
排除 theoretical/non-empirical、simulation、do not know 和 other；不把这些含糊类别猜作实证论文。分子、分母均按论文去重，且不受 EO 筛选影响；无法覆盖无图谱边的论文。n 是该 design 的论文数，n<10 标记 small_sample。

可识别实证方法的全领域论文数：26744；其余图谱论文数：19270。

## Open questions

1. 已决：审查方与用户认可上述保守基率分母口径。该值仍不能扩展解释为所有实证论文的无偏基率。
2. 已决：S2 第 7 组 design=IV，notes=类 shift-share；verified_by_user 不因本次设计标签决定而自动改为 true。
3. SSIV 只是改进关键词规则的候选分类；本地报告的 20 条命中供人工检查，不能据此确认识别有效。
4. 缺失 PDF 的草稿暂不加入正式抽取清单，放入对应文件后重跑 ccie 即可合并；不自动下载论文。

## How to verify

```powershell
# 在此项目根目录执行
& '.\.venv\Scripts\python.exe' -m p2c ccie --dry-run
& '.\.venv\Scripts\python.exe' -m p2c ccie
& '.\.venv\Scripts\python.exe' -m pytest -q
```

导入记录：`data/raw/ccie/import_audit.json`；原始下载清单：`data/raw/ccie/sources.json`。
PLAN SHA-256：`e2d23c941db97d53110769b27de545267f8ae80077ab959add724a480f409240`；未修改 PLAN、taxonomy 或审查方文档。
数据源：[CCIE 固定版本](https://github.com/prashgarg/CausalClaimsInEconomics/tree/b61a86736ccf6ec58428404f44ac32882808523a)。

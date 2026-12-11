# T03 前置：S2 接入与 design 硬门槛报告

**状态：STOP，尚未启动 T03 pilot。** Acemoglu 原文的 design 证据通过率为 7/9（77.78%），低于审查指定的逐篇 90% 门槛。依据 [T02-fix 审查](../reviews/T02_fix_review.md)“硬性数值门槛不达标仍然必须停下”，本轮到此停止，没有启动任何 threats 调用。

## Done

- 已处理 reviews/T02_fix_review.md：接受 Gentzkow 包含前三个指定标签且主次顺序正确的结果，未改卡、未重跑六篇、未改写提交历史；遵守新的停止条件口径。
- 已处理 reviews/T08_review.md：渲染前检查 params_required，缺参明确报错。提交 d53e131（T08-fix: params_required），详见 [T08 报告](T08_fix_params_required.md)。
- 已执行 reviews/T03_pre_review.md 第 3 步的 S2 接入与 design 抽取；该步骤的硬门槛未通过，第 4–5 步待续。
- 新增 ingest-pairs 命令，支持 --limit、--dry-run。仅导入 verified_by_user=true 且 PDF 存在的 original/comment/reply，角色与 design 从 pair 取得，保留已有非空人工字段并报告冲突，重复执行不重复追加。
- 3 组 9 个 PDF 已加入 papers_v1.csv，清单共 19 行。元数据保存在 data/manifest/s2_pdf_metadata.json，逐个绑定 PDF SHA-256、来源页、版本说明。标题和年份均已从实际 PDF 首页核对，未从文件名年份推断。
- 对无法正常提取文字的两张封面，渲染后人工式目视核对标题和日期，仅用于元数据。未进行 OCR，未重建正文，也未把这些封面送入 LLM 或证据校验。两篇实际均为 2000 年 NBER WP，不能把文件名中的 2001 当作所用版本年份。
- pdf2text 新增保守的乱码识别：至少 120 个非空白字符，可读英文长词字符覆盖率 <10%、拉丁字母占比 <20%、符号占比 >35% 同时成立才排除。用 NFKC 处理连字；普通数字表格、短标题和正常英文不因此排除。原始文字保留，页号保持物理 PDF 页号。
- 无任何可用文字的整份 PDF 明确报错，v1 不执行 OCR。合成整份图片 PDF 与空白 PDF 的负例测试通过。
- 修复参考文献后 TABLE I、TABLE II 等罗马数字表号不能终止参考文献段的问题，保留后续表格及表注。Donohue 的物理第 51–60 页因此恢复进入可用正文；没有改变原始 PDF。
- 3 篇 original 使用与已通过 T02-fix 相同的 design system prompt，provider=auto。可信封面元数据作为单独元数据提示传入；comment pair 的 expected_motifs 和审查 notes 不传给模型。
- design CLI 现在显式报告 quality_failed；逐篇证据不足 90% 时退出码为 1。Pydantic 的 JEL 合法性校验与原有证据匹配阈值、±1 页规则均保持。
- 下一阶段的未执行代码草稿保留在 cache/T03_preparation/，没有作为已完成 T03 实现提交。

## Stats

pytest：**298 passed**，包含本机 Stata 集成验证。S2 合并缺失 PDF 0、标题/年份不确定项 0、覆盖人工元数据冲突 0。

19 PDFs / 720 physical pages converted; failed=0. Excluded garbled pages=4. Current self design cards=9 (six previously approved plus these three).

| paper_id | PDF version year | Version | Metadata pages |
|---|---:|---|---|
| acemoglu2001institutions | 2000 | June 2000 working paper; cover text encoding damaged; metadata visually checked | 1 |
| albouy2012institutions | 2006 | Revised May 2006; eScholarship cover publication date 2006-05-01 | 1, 2 |
| acemoglu2012institutions | 2012 | AER 102(6):3077-3110, October 2012 | 1 |
| miguel2004conflict | 2004 | JPE 112(4), 2004 | 1 |
| ciccone2011conflict | 2011 | AEJ Applied 3(4):215-227, October 2011 | 1 |
| miguel2011conflict | 2011 | AEJ Applied 3(4):228-232, October 2011 | 1 |
| donohue2001crime | 2000 | November 2000 working paper; cover text encoding damaged; metadata visually checked | 1 |
| foote2008crime | 2008 | This version: January 31, 2008; revised WP 05-15 | 1 |
| donohue2008crime | 2006 | January 2006 working paper | 1 |


### 原文 design 验收

| paper_id | x_jel | y_jel | jel_source | PDF / manifest year | Evidence | Seconds |
|---|---|---|---|---|---|---:|
| acemoglu2001institutions | P14, O43, H11 | O40, O11, N10 | inferred | 2000 / 2000 | 7/9 (77.78%) | 54.482 |
| miguel2004conflict | O47, O55 | D74, O55 | inferred | 2004 / 2004 | 8/8 (100.00%) | 59.936 |
| donohue2001crime | J13, I18, K36 | K42, K14 | inferred | 2000 / 2000 | 8/8 (100.00%) | 106.899 |


三篇 JEL 均非空且是合法 AEA 代码。证据合计 23/25（92%），但门槛按每篇计算，不能用合计通过率替代 Acemoglu 的 77.78%。

首次三篇重跑墙钟：161.879 秒，并发上限 2。实际后端 auto → claude_cli，实际模型 claude-sonnet-5。

CLI-reported token totals: input_tokens=7; cache_creation_input_tokens=124,243; cache_read_input_tokens=54,072; output_tokens=21,397. Counts include provider-reported cache traffic, not unique paper tokens or a monetary charge.

重复运行三篇：3 skipped、usage 事件数 26 → 26、parquet 修改时间未变，耗时 0.504 秒。CLI 因 quality_failed 包含 acemoglu2001institutions 正确退出 1，没有重复消耗额度。

### 排除与缺失页

- acemoglu2001institutions：物理第 1、2 页编码损坏，全部排除。
- donohue2001crime：物理第 1、2 页编码损坏，全部排除。
- donohue2001crime：第 50、64–66 页无可提取文字，其中第 64–66 页含图片；已报告，不做 OCR。
- 三篇原文中，Acemoglu design 在 300,000 字符上限截断：第 55 页仅部分输入，第 56–69 页未输入；另两篇未因字符上限截断。此前报告称三篇均未截断不准确，已按原始审计更正。
- police 仍为 verified_by_user=false，未加入清单。执行期间用户替换了 levitt1997police.pdf；当前文件为 46 页且有文字层，因此不把它继续声称为“22 页纯图片负例”。详见 [当前 PDF 状态](T03_police_pdf_status.json)。不会据文件替换自行放行未核对的 pair。

## Samples

三篇卡全文及所有引文：[T03_s2_design_cards.json](T03_s2_design_cards.json)。

完整验收、原始引用页码、局部匹配分数、仅供诊断的全局匹配结果：[T03_s2_design_acceptance.json](T03_s2_design_acceptance.json)。

S2 的 9 篇均有可核对元数据，无随机抽样遗漏。

## Failures

两条失败引文来自 acemoglu2001institutions：

| Model page | Best page inside allowed window | Window score | Actual physical page (diagnostic only) | Global score |
|---:|---:|---:|---:|---:|
| 13 | 12 | 50.256 | 15 | 100.0 |
| 14 | 14 | 50.307 | 16 | 100.0 |

> The ﬁrst column is for the whole sample, and column 2 is for our base sample, limited to the 64 countries that were ex-colonies and for which we have settler mortality, institutions and GDP data.

> We use a variety of variables to capture institutional diﬀerences. Our main variable, reported in the second row,  is an index of protection against expropriation.

两条引文规范化后均可在对应真实页完整匹配（100 分），问题是物理页码错了两页。全局搜索仅用于解释失败，没有写回模型页码，没有把 verified 改为 true，也没有放宽到 ±2 页或修改通过标准。

Acemoglu 卡及其原始模型缓存、证据失败记录均已保留，供下一轮审查。当前不可把该篇计为 design 验收通过。

## Deviations

- 本轮未执行 16 篇 T03 pilot，也未生成威胁卡、agreement 分布或 comment motif 对照。原因是新增审查明确要求在硬性数值门槛失败时停止。
- S2 的 manifest year 使用实际提供 PDF 的版本年：Acemoglu 2000、Albouy 2006、Donohue 原文 2000、Donohue reply 2006。完整版本说明和 SHA-256 已记录；原有 paper_id 保持不变，确保 comment 的目标关系稳定。
- Donohue reply 未见明确发布机构，venue 留空；未从后来正式发表版本猜填。未明确印出的 DOI 同样留空。

## Open questions

建议审查方决定下一步：加强物理页码提示后只重跑失败篇，或允许在原引用页校验失败时，对“在完整已发送文本中仅一个页面达到规范化精确匹配”的引文做可审计的页码重定位。后一方案可保留模型原页码及修正依据，且无需再次调用 LLM。当前没有实施该修正，也不以全局诊断结果放行硬门槛。

## How to verify

在工作区根目录运行：

~~~powershell
& '.\.venv\Scripts\python.exe' -m pytest -q
& '.\.venv\Scripts\python.exe' -m p2c ingest-pairs --dry-run
& '.\.venv\Scripts\python.exe' -m p2c ingest-pairs
& '.\.venv\Scripts\python.exe' -m p2c text --dry-run
& '.\.venv\Scripts\python.exe' -m p2c extract --paper-id acemoglu2001institutions --paper-id miguel2004conflict --paper-id donohue2001crime
~~~

最后一条使用已有 checkpoint，应不新增 usage 事件，仍报告 Acemoglu 证据未达标并退出 1。S2 导入审计见 T03_s2_ingest_audit.json；文本审计见 T02_text_audit.json。实际正文位于本地 data/text/，不进 Git。

Protected source SHA-256 (unchanged):

~~~text
docs/PLAN_v1.md 7f4d74789b7fdf030761ae31016fc6ebae626e2f40b4bbbb38d867e4b7fb8e55
specs/threat_taxonomy_v1.yaml 59da51275873fa253a6e055803ccfc3192ebe14b0fd333d7e7fd8e834e407c61
specs/diagnostics_v1.yaml 0c1d26285367defe694ccab1336c71a238484b0b8c17c8063e018124df4713fb
~~~


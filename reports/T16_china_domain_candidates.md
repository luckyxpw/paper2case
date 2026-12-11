# T16 中国环境/产业与农业/农村经济候选清单（GATE）

已生成 **150条候选元数据**：env_industry与agri_rural各50条英文、25条中文。设计不明仍标unknown；候选不是已入库论文，也不是已经通过识别审查的先例。本轮没有调用模型、抽取、改主清单或重建知识库。全部 **586项测试通过**。下一步停在用户与审查方选文的GATE。

清单：[s4_china_domain_candidates_draft.csv](../data/manifest/s4_china_domain_candidates_draft.csv)。CSV为UTF-8，包含原15列及新增language、title_en、pdf_note共18列；candidate_id用于下一步PDF文件名。metadata-only结果的来源、方法和年份仍须在PDF核验时复核。

## Done

- 已处理 `reviews/T16_pre_review.md`、`reviews/T16_pre_review_addendum.md`。原预审随 `f2a221f` 提交，追加文件随 `4b648d6` 提交；审查方随后明确中文每领域约20篇可一次下载，另提交其PLAN/STATUS更新为 `1f2e434`。执行方未改审查文件、PLAN或STATUS内容。
- 本地CCIE筛选结合标题/RQ/样本中的中国线索，以及标题/X/Y的领域主题词；美国样本的China shock等按原因剔除。工作论文查已发表版本时采用标题相似度≥90及作者词交集核对，保留所有匹配CCIE id。
- 元数据来自匿名OpenAlex、Crossref及期刊官网公开目录/摘要。期刊覆盖列在下表；不登录或抓取知网、万方，不请求候选PDF或HTML全文。oa_url只来自OpenAlex返回的开放位置，未访问这些候选全文链接，且不保留其指向知网/万方的OA链接。
- DOI统一形式后去重，标题模糊匹配还检查可用作者信息；与papers_v1主清单核对。本轮有元数据跨版本合并，原始响应与筛选中间记录留cache；公开审计仅保留书目信息与notes中的原因。
- 设计只用标题/摘要的明确DID、IV、SSIV用语，或现有CCIE的未核验设计标签；未明确或DID/IV并存不确定主设计时标unknown。明确RCT/RDD及更正、撤稿、纯统计重构等不作为本轮实证候选。没有依据的期刊、作者、年份或DOI不补写。
- 新脚本支持--limit（限制新增HTTP请求，有限运行只缓存不发布正式草稿）、--dry-run（离线且不写文件）与缓存续跑。已有草稿时默认跳过，保护人工选文和source=user补充。离线样例测试不访问网络。

## Stats

元数据抓取于2026-11-22至23，期刊检索出版窗口固定为2005-01-01至2026-11-22。CCIE筛选也统一采用2005年起的窗口，因此早期工作论文可能未进入本轮；这不是穷尽性目录。

| 阶段 | 记录数/说明 |
|---|---|
| 来源a：扫描CCIE轻量卡 | 9,717 |
| 标题/RQ/样本有中国线索 | 289 |
| 同时命中标题/X/Y领域主题 | 75 |
| 本地筛选后进入版本查找 | 71 |
| 单篇标题+作者查询找到正式版元数据 | 36条卡片；合并记录后可能额外匹配 |
| 来源b：英文期刊API返回 | 1084条记录 |
| 来源c：中文期刊API返回 | 800条记录 |
| 来源c：官网公开摘要返回 | 54条记录 |
| 合并前通过主题/样本筛选 | 609 |
| 与主清单重复而移除 | 0 |
| 跨来源/多次查询重复合并 | 34条记录 |
| 合并后可供排序 | 575 |
| 达到各组上限后本轮输出 | 150；其余425条合格记录只留缓存 |

上表API返回与排除数按记录计，同篇论文被多种查询取回时会重复计数；不能将这些数当成独立论文数。公开剔除审计见 [T16_excluded_metadata.csv](T16_excluded_metadata.csv)，逐条原因写在notes；排名上限之外的合格记录不等同于不相关论文。

| 语言/领域 | 总数 | DID | IV | SSIV | unknown |
|---|---:|---:|---:|---:|---:|
| en_env_industry | 50 | 33 | 17 | 0 | 0 |
| en_agri_rural | 50 | 15 | 4 | 0 | 31 |
| zh_env_industry | 25 | 13 | 4 | 1 | 7 |
| zh_agri_rural | 25 | 7 | 3 | 0 | 15 |

剔除原因（记录数）：

| notes原因 | 条数 |
|---|---:|
| outside_domain | 567 |
| before_2005 | 2 |
| non_china_china_shock | 2 |
| no_china_sample_evidence | 819 |
| measurement_or_simulation_title | 4 |
| explicit_design_outside_v1 | 6 |
| china_shock_sample_unclear | 2 |
| editorial_or_correction | 2 |

最终CSV的source分布：`{"openalex": 42, "both": 33, "ccie": 30, "crossref": 23, "journal": 22}`。both表示多个已合并来源，notes的metadata_sources列出具体来源；官网摘要用source=journal，人工追加用source=user。

### 期刊范围与缺失情况

主动请求18本最低英文期刊（含AEJ四卷），并扩展Food Policy、Land Use Policy、Agricultural Economics、Environmental and Resource Economics、Economic Development and Cultural Change。中文检查原要求三刊及六本补充刊，并扩展《财经研究》。来源a的正式版匹配可能出现其他期刊，均保留API返回的刊名，未按印象补写。

表中记录数包含同刊多查询重复；缺摘要数按相同记录口径。2026-11-22匿名API曾限流，2026-11-23以单线程、1.2秒间隔补查了23本英文刊；表中0不能解释为该刊没有相关研究。《经济研究》《管理世界》《中国农村经济》的ISSN查询未返回来源，按精确刊名找到了无ISSN的OpenAlex来源记录。

| 请求期刊 | 语言 | API记录 | 其中缺摘要 | 官网摘要补集 |
|---|---|---:|---:|---:|
| Journal of Development Economics | en | 299 | 232 | 0 |
| Journal of Environmental Economics and Management | en | 260 | 179 | 0 |
| Journal of Public Economics | en | 158 | 129 | 0 |
| American Journal of Agricultural Economics | en | 25 | 1 | 0 |
| Journal of Human Resources | en | 14 | 14 | 0 |
| Review of Economics and Statistics | en | 25 | 6 | 0 |
| American Economic Journal: Applied Economics | en | 10 | 0 | 0 |
| American Economic Journal: Economic Policy | en | 8 | 0 | 0 |
| American Economic Journal: Macroeconomics | en | 9 | 0 | 0 |
| American Economic Journal: Microeconomics | en | 0 | 0 | 0 |
| Quarterly Journal of Economics | en | 9 | 4 | 0 |
| American Economic Review | en | 25 | 4 | 0 |
| Journal of Political Economy | en | 9 | 9 | 0 |
| Review of Economic Studies | en | 8 | 3 | 0 |
| Economic Journal | en | 25 | 7 | 0 |
| World Development | en | 25 | 25 | 0 |
| China Economic Review | en | 25 | 25 | 0 |
| Journal of Comparative Economics | en | 25 | 25 | 0 |
| Food Policy | en | 25 | 25 | 0 |
| Land Use Policy | en | 25 | 25 | 0 |
| Agricultural Economics | en | 25 | 3 | 0 |
| Environmental and Resource Economics | en | 25 | 23 | 0 |
| Economic Development and Cultural Change | en | 25 | 25 | 0 |
| 经济研究 | zh | 100 | 11 | 0 |
| 管理世界 | zh | 100 | 24 | 0 |
| 中国农村经济 | zh | 100 | 12 | 0 |
| 中国工业经济 | zh | 100 | 5 | 0 |
| 经济学（季刊） | zh | 100 | 32 | 0 |
| 世界经济 | zh | 100 | 25 | 0 |
| 中国人口·资源与环境 | zh | 100 | 78 | 0 |
| 农业经济问题 | zh | 100 | 12 | 0 |
| 中国农村观察 | zh | 0 | 0 | 0 |
| 财经研究 | zh | 0 | 0 | 54 |

缺失字段按实际留空；中文API记录有时只给英文题名，已在notes标记原中文题名待核实。title_en只取官网明确给出的英文题名，没有自行翻译。API工作论文DOI与期刊位置混合时不认定已核正式版，notes说明版本冲突；published_version_found=no表示本轮没有匹配到，不能据此断言从未发表。年份优先用可得Crossref印刷日期，否则用API出版字段，可能是在线先行年。

来源接口说明：[OpenAlex文档索引](https://help.openalex.org/)、[Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/)。来源a沿用仓库提供的 [CCIE固定版本](https://github.com/prashgarg/CausalClaimsInEconomics/tree/b61a86736ccf6ec58428404f44ac32882808523a) 派生卡；官网摘要来自 [上海财经大学期刊社](https://qks.sufe.edu.cn/)，仅解析题名、作者、出版信息和摘要声明区。

### 主题词与排序

以下正则包含英文及中文同义词，完整实现见 [china_candidates.py](../src/p2c/ingest/china_candidates.py)。中国样本另检查China/Chinese/中国/我国及A股、地级市、新环保法、新农合、新农保等明确制度/单位线索；并剔除美国通勤区等非中国样本。中文含义不清的制度或样本仍需人工核对。

- env_industry / 环境规制与污染：`environment|pollut|emission|clean air|air quality|water quality|环保|环境规制|排污|污染|环境保护|生态`。
- env_industry / 能源与碳政策：`carbon|energy|coal|electricity|renewable|climate|碳|能源|煤炭|电力|节能`。
- env_industry / 产业政策与开发区：`industrial polic|industrial zone|development zone|special economic zone|industrial park|产业政策|产业园|开发区|经济特区`。
- env_industry / 企业投资、创新和生产率：`(?:productivity|manufactur|firm|investment|innovation|industrial).{0,70}(?:regulat|polic|subsid|reform|tax|tariff)|(?:regulat|polic|subsid|reform|tax|tariff).{0,70}(?:productivity|manufactur|firm|investment|innovation|industrial)|生产率|企业投资|制造业|绿色创新|企业创新`。
- agri_rural / 土地制度与确权：`land tenure|land titl|land reform|farmland|land rental|land right|land expropriat|collective land|土地|确权|宅基地|农地|耕地`。
- agri_rural / 农业、粮食与技术：`agricultur|farmer|irrigat|fertiliz|grain|crop|food secur|农业|农户|粮食|化肥|灌溉|农技`。
- agri_rural / 农村公共品与社会保障：`rural|village|农村|乡村|村庄|农民|三农`。
- agri_rural / 劳动力迁移与户籍：`hukou|household registration|rural.urban|migrant worker|rural migra|户籍|户口|农民工|农村劳动力`。

先排明确在DID/IV/SSIV范围内的元数据标签，再结合主题覆盖、可得引用数、正式版和摘要中的稳健性/安慰剂/识别用语排序，避免单一子题占满。引用数保留提供方，跨数据库口径不同；它和摘要用语只是选文代理，不能替代全文识别审查。unknown仍保留在候选中，但不因高引用数挤掉已知设计。

## Samples：推荐优先入库名单

以下英文每域18条、中文每域8条，均从本轮150条中挑选且方法标签在v1范围。CCIE标签未逐篇核验；“摘要提及稳健性”等只表示元数据确有该用语，不承诺全文讨论齐全。下载后仍需核对真实主设计、版本与文字层。

### 英文：环境与产业

| candidate_id | 题名 | 年份 / 刊物 | 设计猜测 | 优先理由 |
|---|---|---|---|---|
| s4_env_2019_4aad84e59 | [Does subway expansion improve air quality?](https://doi.org/10.1016/j.jeem.2019.05.005) | 2019 / Journal of Environmental Economics and Management | DID | 覆盖环境规制与污染；标题/摘要有方法标记；OpenAlex引用数254；摘要提及稳健性、识别或内生性 |
| s4_env_2016_ce6aed7f7 | [Economic reforms and industrial policy in a panel of Chinese cities](https://doi.org/10.1007/s10887-016-9131-x) | 2016 / Journal of Economic Growth | DID | 覆盖产业政策与开发区、企业投资、创新和生产率；CCIE方法标签待全文核对；OpenAlex引用数541；摘要缺失，下载前核对 |
| s4_env_2022_492f3df14 | [The effect of air pollution on migration: Evidence from China](https://doi.org/10.1016/j.jdeveco.2022.102833) | 2022 / Journal of Development Economics | IV | 覆盖环境规制与污染；CCIE方法标签待全文核对；OpenAlex引用数498；摘要缺失，下载前核对 |
| s4_env_2014_cf15c9b95 | [Effects of Deregulation and Vertical Unbundling on the Performance of C hina's Electricity Generation Sector](https://doi.org/10.1111/joie.12034) | 2014 / The Journal of Industrial Economics | DID | 覆盖能源与碳政策、企业投资、创新和生产率；CCIE方法标签待全文核对；OpenAlex引用数66；摘要提及稳健性 |
| s4_env_2017_9511655ab | [Trade policy uncertainty and exports: Evidence from China's WTO accession](https://doi.org/10.1016/j.jinteco.2016.12.009) | 2017 / Journal of International Economics | DID | 覆盖企业投资、创新和生产率；CCIE方法标签待全文核对；OpenAlex引用数394；摘要缺失，下载前核对 |
| s4_env_2010_11e3fdc08 | [Towards a system of open cities in China: Home prices, FDI flows and air quality in 35 major cities](https://doi.org/10.1016/j.regsciurbeco.2009.10.003) | 2010 / Regional Science and Urban Economics | IV | 覆盖环境规制与污染；CCIE方法标签待全文核对；OpenAlex引用数226；摘要缺失，下载前核对 |
| s4_env_2022_e31b8509a | [Anxiety or pain? The impact of tariffs and uncertainty on Chinese firms in the trade war](https://doi.org/10.1016/j.jinteco.2022.103608) | 2022 / Journal of International Economics | DID | 覆盖企业投资、创新和生产率；CCIE方法标签待全文核对；OpenAlex引用数354 |
| s4_env_2020_2adf2df9c | [Trade, pollution and mortality in China](https://doi.org/10.1016/j.jinteco.2020.103321) | 2020 / Journal of International Economics | IV | 覆盖环境规制与污染；CCIE方法标签待全文核对；OpenAlex引用数217；摘要缺失，下载前核对 |
| s4_env_2019_304743517 | [Willingness to pay for clean air in China](https://doi.org/10.1016/j.jeem.2019.01.005) | 2019 / Journal of Environmental Economics and Management | IV | 覆盖环境规制与污染；CCIE方法标签待全文核对；OpenAlex引用数207；摘要缺失，下载前核对 |
| s4_env_2023_f51e80576 | [Anticorruption, Government Subsidies, and Innovation: Evidence from China](https://doi.org/10.1287/mnsc.2022.4611) | 2023 / Management Science | DID | 覆盖企业投资、创新和生产率；CCIE方法标签待全文核对；OpenAlex引用数143 |
| s4_env_2020_f51a9c1db | [The cost of weak institutions for innovation in China](https://doi.org/10.1016/j.techfore.2020.119937) | 2020 / Technological Forecasting and Social Change | IV | 覆盖企业投资、创新和生产率；CCIE方法标签待全文核对；OpenAlex引用数143；摘要缺失，下载前核对 |
| s4_env_2024_1dc7ac757 | [Informed Enforcement: Lessons from Pollution Monitoring in China](https://doi.org/10.1257/app.20210386) | 2024 / American Economic Journal: Applied Economics | DID | 覆盖环境规制与污染；CCIE方法标签待全文核对；OpenAlex引用数94 |
| s4_env_2024_c57d426fe | [Does “Made in China 2025” work for China? Evidence from Chinese listed firms](https://doi.org/10.1016/j.respol.2024.105009) | 2024 / Research Policy | DID | 覆盖企业投资、创新和生产率；CCIE方法标签待全文核对；OpenAlex引用数121；摘要缺失，下载前核对 |
| s4_env_2024_448a460b9 | [Air Pollution and Mental Health: Evidence from China](https://doi.org/10.1257/pandp.20241062) | 2024 / AEA Papers and Proceedings | IV | 覆盖环境规制与污染；CCIE方法标签待全文核对；OpenAlex引用数75 |
| s4_env_2019_1d082d752 | spatial misallocation: evaluating place-based policies using a natural experiment in china | 2019 / 工作论文；正式版待核 | DID | 覆盖产业政策与开发区；CCIE方法标签待全文核对；摘要缺失，下载前核对 |
| s4_env_2025_f8a636d50 | [Can Aid Buy Foreign Public Support? Evidence from Chinese Development Finance](https://doi.org/10.1086/729539) | 2025 / Economic Development and Cultural Change | DID | 覆盖环境规制与污染；CCIE方法标签待全文核对；OpenAlex引用数69；摘要缺失，下载前核对 |
| s4_env_2015_4cd7d4869 | the birth of edge cities in china: measuring the spillover effects of industrial parks | 2015 / 工作论文；正式版待核 | IV | 覆盖产业政策与开发区；CCIE方法标签待全文核对；摘要缺失，下载前核对 |
| s4_env_2023_00a85d916 | [Escaping import competition in China](https://doi.org/10.1016/j.jinteco.2023.103835) | 2023 / Journal of International Economics | IV | 覆盖企业投资、创新和生产率；CCIE方法标签待全文核对；OpenAlex引用数26；摘要缺失，下载前核对 |

### 英文：农业与农村经济

| candidate_id | 题名 | 年份 / 刊物 | 设计猜测 | 优先理由 |
|---|---|---|---|---|
| s4_agri_2020_e63c4d27b | [Property Rights, Land Misallocation, and Agricultural Efficiency in China](https://doi.org/10.1093/restud/rdaa072) | 2020 / The Review of Economic Studies | DID | 覆盖土地制度与确权、农业、粮食与技术、农村公共品与社会保障；CCIE方法标签待全文核对；OpenAlex引用数340 |
| s4_agri_2019_95a95e00d | [China's “Great Migration”: The impact of the reduction in trade policy uncertainty](https://doi.org/10.1016/j.jinteco.2019.04.002) | 2019 / Journal of International Economics | DID | 覆盖劳动力迁移与户籍；CCIE方法标签待全文核对；OpenAlex引用数160；摘要缺失，下载前核对 |
| s4_agri_2012_1dd49edc8 | [Does health insurance coverage lead to better health and educational outcomes? Evidence from rural China](https://doi.org/10.1016/j.jhealeco.2011.11.001) | 2012 / Journal of Health Economics | DID | 覆盖农村公共品与社会保障；CCIE方法标签待全文核对；OpenAlex引用数266；摘要缺失，下载前核对 |
| s4_agri_2010_151e99f98 | [Community-based development and poverty alleviation: An evaluation of China's poor village investment program](https://doi.org/10.1016/j.jpubeco.2010.06.005) | 2010 / Journal of Public Economics | DID | 覆盖农村公共品与社会保障；CCIE方法标签待全文核对；OpenAlex引用数214；摘要缺失，下载前核对 |
| s4_agri_2020_418849644 | [Clustering, growth and inequality in China](https://doi.org/10.1093/jeg/lbz038) | 2020 / Journal of Economic Geography | IV | 覆盖农村公共品与社会保障；CCIE方法标签待全文核对；OpenAlex引用数41；摘要提及识别或内生性 |
| s4_agri_2026_e8bb9e466 | [From certification to agglomeration: Evidence from geographical indications of agricultural products in China](https://doi.org/10.1002/ajae.70074) | 2026 / American Journal of Agricultural Economics | DID | 覆盖农业、粮食与技术；标题/摘要有方法标记；Crossref引用数3 |
| s4_agri_2025_cbbeee2ad | [Growing apart: Declining within- and across-locality insurance in rural China](https://doi.org/10.1016/j.jdeveco.2024.103366) | 2025 / Journal of Development Economics | DID | 覆盖农村公共品与社会保障；CCIE方法标签待全文核对；OpenAlex引用数7；摘要缺失，下载前核对 |
| s4_agri_2026_49a7de50e | [Long‐Distance Electricity Transmission and Agricultural Productivity Growth: Evidence From China](https://doi.org/10.1111/agec.70131) | 2026 / Agricultural Economics | DID | 覆盖农业、粮食与技术；标题/摘要有方法标记；Crossref引用数0 |
| s4_agri_2013_30d8cb5ba | how does china's new labor contract law affect floating workers? | 2013 / 工作论文；正式版待核 | DID | 覆盖劳动力迁移与户籍；CCIE方法标签待全文核对；摘要缺失，下载前核对 |
| s4_agri_2023_41d271fb7 | who fed china? | 2023 / 工作论文；正式版待核 | DID | 覆盖农业、粮食与技术；CCIE方法标签待全文核对；摘要缺失，下载前核对 |
| s4_agri_2023_38db95b5d | entrepreneurship in china's structural transitions: network expansion and overhang | 2023 / 工作论文；正式版待核 | DID | 覆盖农业、粮食与技术；CCIE方法标签待全文核对；摘要缺失，下载前核对 |
| s4_agri_2019_f704ed01d | the effects of schooling on costless health maintenance: overweight adolescents and children in rural china | 2019 / 工作论文；正式版待核 | DID | 覆盖农村公共品与社会保障；CCIE方法标签待全文核对；摘要缺失，下载前核对 |
| s4_agri_2011_a11518d78 | chemical fertilizer and migration in china | 2011 / 工作论文；正式版待核 | DID | 覆盖农业、粮食与技术；CCIE方法标签待全文核对；摘要缺失，下载前核对 |
| s4_agri_2015_327d28560 | making democracy work: culture, social capital, and elections in china | 2015 / 工作论文；正式版待核 | DID | 覆盖农村公共品与社会保障；CCIE方法标签待全文核对；摘要缺失，下载前核对 |
| s4_agri_2013_902568a6c | social fragmentation, public goods and elections: evidence from china | 2013 / 工作论文；正式版待核 | DID | 覆盖农村公共品与社会保障；CCIE方法标签待全文核对；摘要缺失，下载前核对 |
| s4_agri_2012_905f3bc12 | peer effects, risk pooling and status seeking: what explains gift spending escalation in rural china? | 2012 / 工作论文；正式版待核 | IV | 覆盖农村公共品与社会保障；CCIE方法标签待全文核对；摘要缺失，下载前核对 |
| s4_agri_2011_936b19dbf | do local elections in nondemocracies increase accountability? evidence from rural china | 2011 / 工作论文；正式版待核 | DID | 覆盖农村公共品与社会保障；CCIE方法标签待全文核对；摘要缺失，下载前核对 |
| s4_agri_2006_ec9a19271 | health shocks, village elections, and long-term income: evidence from rural china | 2006 / 工作论文；正式版待核 | IV | 覆盖农村公共品与社会保障；CCIE方法标签待全文核对；摘要缺失，下载前核对 |

### 中文：环境与产业

| candidate_id | 题名 | 年份 / 刊物 | 设计猜测 | 优先理由 |
|---|---|---|---|---|
| s4_env_2023_ace7fee70 | [金融科技“赋能”与企业绿色创新——基于信贷配置与监督的视角](https://doi.org/10.16538/j.cnki.jfe.20220519.101) | 2023 / 财经研究 | IV | 覆盖环境规制与污染、能源与碳政策、企业投资、创新和生产率；标题/摘要有方法标记；摘要提及稳健性、识别或内生性 |
| s4_env_2015_390f8be36 | [Western Development:Growth Drive or Policy Trap——An Analysis Based on PSM-DID Method](http://www.cqvip.com/QK/93800A/201506/665115340.html) | 2015 / China Industrial Economy | DID | 覆盖能源与碳政策；标题/摘要有方法标记；OpenAlex引用数51 |
| s4_env_2014_faf863ee0 | [Effects of Environmental Regulation on Chinese Enterprises Size Distribution](https://oversea.cnki.net/kcms/detail/detail.aspx?dbcode=CJFD&filename=GGYY201412005) | 2014 / China Industrial Economy | IV | 覆盖环境规制与污染、企业投资、创新和生产率；标题/摘要有方法标记；OpenAlex引用数12；摘要提及稳健性 |
| s4_env_2016_77e69fd9e | [劳动保护、劳动密集度与企业创新——来自2008年《劳动合同法》实施的证据](http://www.cqvip.com/QK/95499X/201607/669426044.html) | 2016 / 管理世界 | DID | 覆盖企业投资、创新和生产率；标题/摘要有方法标记；OpenAlex引用数12 |
| s4_env_2022_c31fd3bc8 | [公众环境诉求对企业污染排放的影响——来自百度环境搜索的微观证据](https://doi.org/10.16538/j.cnki.jfe.20211016.302) | 2022 / 财经研究 | IV | 覆盖环境规制与污染；标题/摘要有方法标记；摘要提及稳健性 |
| s4_env_2023_faec7fcad | [国内外工业机器人应用对制造业就业的影响分析](https://doi.org/10.16538/j.cnki.jfe.20230316.203) | 2023 / 财经研究 | SSIV | 覆盖企业投资、创新和生产率；标题/摘要有方法标记；摘要提及稳健性 |
| s4_env_2015_0035a8b0d | [经济功能区的“生产率效应”研究](http://www.cqvip.com/QK/92713X/201505/664672845.html) | 2015 / 世界经济 | DID | 覆盖企业投资、创新和生产率；标题/摘要有方法标记；OpenAlex引用数2 |
| s4_env_2022_8352aa0a6 | [绿色财政政策的碳减排效应——来自“节能减排财政政策综合示范城市”的证据](https://doi.org/10.16538/j.cnki.jfe.20211114.204) | 2022 / 财经研究 | DID | 覆盖环境规制与污染、能源与碳政策；标题/摘要有方法标记；摘要提及识别或内生性 |

### 中文：农业与农村经济

| candidate_id | 题名 | 年份 / 刊物 | 设计猜测 | 优先理由 |
|---|---|---|---|---|
| s4_agri_2024_81b0cf466 | [强化农地产权有助于提升农业劳动生产率吗？——基于异质农户能力的理论建模与实证检验](https://doi.org/10.16538/j.cnki.jfe.20231017.401) | 2024 / 财经研究 | IV | 覆盖土地制度与确权、农业、粮食与技术、农村公共品与社会保障；标题/摘要有方法标记；摘要提及稳健性、识别或内生性 |
| s4_agri_2009_ef291126d | [谁进入了高收入行业？——关系、户籍与生产率的作用](http://www.cqvip.com/QK/95645X/200910/31938288.html) | 2009 / 经济研究 | IV | 覆盖劳动力迁移与户籍；标题/摘要有方法标记；OpenAlex引用数6；摘要提及识别或内生性 |
| s4_agri_2015_47f33057f | [新型农村社会养老保险政策效果评估——收入、贫困、消费、主观福利和劳动供给](http://or.nsfc.gov.cn/handle/00001903-5/118883) | 2015 / China Economic Quarterly | DID | 覆盖农村公共品与社会保障；标题/摘要有方法标记；OpenAlex引用数13 |
| s4_agri_2026_5516518ba | [数字经济新业态与农业转移人口市民化意愿——基于外卖平台进驻的准自然实验](https://doi.org/10.16538/j.cnki.jfe.20260223.402) | 2026 / 财经研究 | DID | 覆盖农业、粮食与技术、农村公共品与社会保障、劳动力迁移与户籍；标题/摘要有方法标记；摘要提及稳健性 |
| s4_agri_2025_6c6dab339 | [省际结对帮扶与乡村振兴](https://doi.org/10.16538/j.cnki.jfe.20240819.401) | 2025 / 财经研究 | DID | 覆盖农业、粮食与技术、农村公共品与社会保障；标题/摘要有方法标记；摘要提及识别或内生性 |
| s4_agri_2022_726068701 | [公共卫生与长期人力资本——基于中国农村“改水改厕”事件的研究](https://doi.org/10.16538/j.cnki.jfe.20220316.402) | 2022 / 财经研究 | DID | 覆盖农村公共品与社会保障；标题/摘要有方法标记 |
| s4_agri_2026_441a8b2d5 | [数字信息技术、劳动者议价能力与农民工工作条件](https://doi.org/10.16538/j.cnki.jfe.20251217.302) | 2026 / 财经研究 | DID | 覆盖农村公共品与社会保障、劳动力迁移与户籍；标题/摘要有方法标记 |
| s4_agri_2025_6c587dee8 | [数字金融与新型农业经营主体培育——基于“千村调查”数据的实证分析](https://doi.org/10.16538/j.cnki.jfe.20241227.101) | 2025 / 财经研究 | IV | 覆盖农业、粮食与技术、农村公共品与社会保障；标题/摘要有方法标记；摘要提及识别或内生性 |

## 中文论文技术核对（只读，不实施改动）

| 核对点 | 当前实现及本轮证据 | 下一任务建议 |
|---|---|---|
| 检索切词/Schema | A路BM25输入title、research_question、x/y_concept、x/y_variable、variation_source、design_subtype及可选keywords/metadata_jel_codes；B路为threat_statement、mechanism、response_detail。DesignCard没有language/title_en专用字段，普通文本字段不限制语言。T15b只规范查询用英文，并不会翻译新卡。 | 抽取时把参与检索的结构化字段写英文，保留原中文题名与中文原文引文；英文检索译题应标翻译来源，与官方title_en区分。新增字段及索引调整另开任务。 |
| 引文核验 | partial_ratio按字符；enough_text要求可见页长≥引文长度×0.9，并非英文词数。NFKC归一化处理多种全角/标点，但不做繁简转换，换行空白仍可能降低匹配分数。 | 以PDF原字符连续引用，核对物理页与阅读顺序；先加中文正反例，保留90门槛。不要自动把原文引文翻成英文或改成另一字形。 |
| 错页重定位 | verify_with_relocation要求≥40字符且≥6个空白分词；无空格的中文长句可能只有1词。 | 独立设计中文字符长度/唯一匹配规则；不能用未通过的重定位补造页码。 |
| PDF文字层/参考文献 | 两份公开中文PDF可提取文字；英文质量规则会把部分清晰中文+公式页标为garbled。参考文献标题正则只含英文，两样本“参考文献”均未被标记。 | 分语言检查质量，新增中文参考文献及附录边界测试；先人工核对误标页再试点，避免丢正文或把文献表当证据。 |
| 去重与聚合 | aggregate.py用default_process、token_set_ratio及complete-link阈值70；design.py也用token集合相似度做元数据匹配。中文无空格时整句近似单个词元，本轮同主题换序短句示例得分50。 | 在中文试点比较字符n-gram/序列相似度与误合并反例，保留原文引文；本轮不改聚合。 |
| 抽取提示词 | 系统提示词用英文编写，要求连续逐字引文与物理页，未明令只读英文，但也未明确中文论文应输出哪些英文字段。 | 要求英文检索字段、原文语言证据；不把模型译题冒充官方英题。 |
| JEL | x_jel/y_jel需各1–3个三位JEL；design提示已允许按处理/结果内容推断，非原文印刷代码则jel_source=inferred。中图分类号不能直接当JEL。 | 中文无JEL时按内容推断并标为推断，继续经过代码表校验。 |

代码依据：[BM25字段](../src/p2c/kb/build.py)、[Schema](../src/p2c/schemas.py)、[引文核验](../src/p2c/extract/evidence.py)、[PDF转换](../src/p2c/ingest/pdf2text.py)、[聚合](../src/p2c/extract/aggregate.py)、[设计匹配](../src/p2c/extract/design.py)、[design提示词](../prompts/design_system.md)、[threats提示词](../prompts/threats_system.md)。

### 两份公开PDF的离线样本

追加预审允许的技术样本各15页，均只存cache/T16/chinese_samples，没有放入候选PDF收件目录。未用其正文决定候选设计标签。已实际查看两份正文及被质量函数标记的第5物理页渲染，中文/公式可读；这仅说明被抽查页存在误标，不代表所有标记页都已验收。

| 技术样本 | 汉字数 | 正确页引文匹配分数 | 被质量函数标记页 | 中文参考标题页 / 实际参考页检测数 | 错页重定位 |
|---|---:|---:|---|---|---|
| [farmland_2022](https://qks.sufe.edu.cn/J/PDFFullDown/0c1326eb-9148-4de4-a74d-e4ce97fa0616?lang=cn) | 15047 | 93.0 | 5,7,11,12 | 13 / 0 | False |
| [land_2024](https://qks.sufe.edu.cn/J/PDFFull/A890fd482-0bb0-4598-be5e-320e8beeb901.pdf) | 15060 | 100.0 | 5,6,14 | 14 / 0 | False |

上述每份只选一处原页引文做技术核验，均达到90；不能把它当成整篇抽取证据通过率。两个PDF SHA-256、页数及只读检查摘要见T16_verification.json；原PDF、引用文本与PNG只留本地缓存。本轮不实现上述中文处理改动，下一任务先做3–5篇试点，不能直接全量抽取。

## Failures / 限制

- 首次API批次遇到分块响应IncompleteRead，成功响应已缓存；客户端增加一次有界重试和原子缓存。随后两匿名API出现429，按host暂停请求。2026-11-23只在Crossref单次探测恢复200后补查，单线程23次请求完成英文刊物补集；OpenAlex仍限流后没有继续尝试。
- API可能缺摘要、DOI、原中文题名或混合工作论文/期刊元数据。缺项保留空白，版本未确定不冒充正式版；oa_url只是API标注，不是本轮验证过的可下载承诺。
- 引用数与明确方法标签是元数据代理；标题/摘要看不出的设计仍为unknown。候选并非已核验的DID/IV实证全集，尚需用户与审查方逐篇选择。

## Deviations

按中文补充预审扩展language/title_en/pdf_note。原source枚举未含官网类型，本轮明确使用journal；both在notes列明组成，人工补题用user。日期统一到2005年起，可能漏较早工作论文的后续发表；元数据限流与未取回记录均未硬凑。本轮只为技术核对下载两份公开中文PDF，候选PDF下载数为0；其例外依据是T16补充预审，主清单、原82份PDF和知识库保持不变。

## Open questions（用户决定）

1. **中文试点3–5篇人选。** 建议从中文优先表选摘要/官方英题/DOI齐全的DID与IV，两个领域均覆盖；可考虑农地产权/耕地保护与环境规制/企业创新等不同题材。技术样本不自动入库。是否采用仍由用户和审查方决定。
2. **只能下载部分时的优先级。** 先下载上面英文两域各15–20条中方法与样本最明确、制度事实可核实者，再按子题补齐；中文目标每域约20篇可一次备齐，但抽取先选3–5篇并过GATE后再抽余量。缺摘要、方法unknown、版本冲突的候选后置，先补公开摘要或人工核对。
3. 用户有知网访问权限，可把希望加入的中文题目追加到草稿CSV，source=user；同时保留语言、题名、来源及“PDF不要CAJ”说明。元数据缺项和跨语种题名仍需人工补核。本任务不登录其账户。

## How to verify

```powershell
.venv/Scripts/python.exe -X utf8 scripts/china_domain_candidates.py --dry-run
.venv/Scripts/python.exe -X utf8 scripts/china_domain_candidates.py --limit 5
.venv/Scripts/python.exe -X utf8 -m pytest -q
```

已有草稿时脚本默认跳过以保留人工修改；原始响应缓存不进git。逐刊覆盖、分布、推荐ID与保护哈希核验摘要在 [T16_verification.json](T16_verification.json)。除网络中断首批没有完整请求计数外，完成批次的请求/缓存命中已分别记录，最后整理只读缓存，不能将其0次请求当作整个检索过程0次网络。

本轮没有模型调用，用量日志哈希与原始408行一致；没有改papers_v1、Skill、检索、taxonomy、执行工具或知识库。T15/T15b已分别提交77d4838/ef472ac，v1.2.1指向ef472ac。本轮提交 `T16: China env/industry and agri/rural candidate list`，不打标签、不push。

**GATE：用户与审查方挑选 → 用户自行下载PDF到data/raw/pdfs/，文件名为candidate_id.pdf（中文下载PDF，不要CAJ） → 审查方核验文件名、文字层、首页题名和作者 → 新任务按预审先做英文10篇、中文另选3–5篇试点，各自过门禁后再做余量。当前停在选文，不启动抽取。**

使用T15/T15b新Skill前，请运行 `uv run python -m p2c install --target codex` 更新复制件，再重开Codex/MCP并用doctor核对内容匹配。

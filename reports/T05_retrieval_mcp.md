# T05：A/B/D 检索、MCP 与安装

**T05 完成并停下待审。未执行 T06，也未重跑抽取或全量扩库。**

## Done

已处理 reviews/T04_review.md。taxonomy 的工具度量效度边界按审查决定留待 v2，本轮未修改 taxonomy、PLAN 或审查文件。
实现纯 Python 的 A 同题先例、B 同构威胁、D 基率、grep、list_taxonomy、get_card；FastMCP 只封装这 6 个只读工具。启动时数据库缺失或库版本过旧自动离线 build；无 CCIE 时使用自建卡。
critique 的 max_chars 在配置、示例配置和默认设置均提高为 500000。没有调用 critique 重抽，现存 T04 的 AJR reply 尾页限制仍是那次抽取的事实；新上限在后续抽取时生效。
安装命令用本机原生 CLI 注册 stdio；已对 Codex 和 Claude 的用户级配置完成安装，并在改写前备份。Skill 是否存在已检查，当前未安装，创建与分发仍属于 T06。

## Stats

| 项目 | 结果 |
|---|---|
| pytest | 355 passed |
| 设计卡 / 威胁卡 / 批评卡 | 9721 / 155 / 3 |
| 本地清单论文 | 19 |
| D 路可按论文排除的 CCIE 图谱论文 | 46014 |
| A 中加入非空 keywords 的文档 | 8668 |
| A 中加入 metadata JEL 的文档 | 9126 |
| 与 T01 总体方法基率逐项一致的设计×期间行 | 33 |
| LLM usage 条数 | 141 → 141 |
| 本轮新推理调用 | 0 |

### 统一防泄漏

卡片统一按 available_year 截断，不按标题中的发表年、ID 中的年份或抽取时间过滤。self 设计卡取设计卡与清单中较早年份；评论威胁卡取所用评论版本年；综合批评卡取所有输入版本的最晚年。related_ids 同时覆盖 paper_id、source_paper_id、target_paper_id、critique_paper_id、reply_paper_id，并通过已有 ccie_paper_id 关联排除别名。排除原文会一并排除指向它的评论威胁卡和批评卡。
A、B、grep、get_card 都先过滤可见卡。linked_critique_ids 和 get_card 附带批评卡也在相同条件下重新过滤，不会借链接带入晚于截止年的评论。list_taxonomy 是固定的分类定义，不是论文卡；其静态性质在返回值中明示。
D 在查询时从可见 self instance 数据按唯一论文重算；因此排除论文不仅影响检索结果，也影响分母、分子和批评计数。CCIE 方法基率使用新增的本地 method_papers 表，按论文准确扣除已知排除 ID；不直接返回未扣除的聚合表。没有论文级 CCIE 数据且请求排除时，省略无法精确排除的方法聚合并说明原因。
method_usage 只返回 period_end 不晚于 cutoff 的完整 5 年箱，其 available_year=period_end；威胁快照 available_year=as_of_year。全部数据是描述性频率，small_sample 行带中文 warning，顶层 warnings 也保留原文。

### A 路

BM25 文本包括 title、research_question、x_concept、y_concept、x_variable、y_variable、variation_source、design_subtype；CCIE 卡另按已核对的 ID/标题/年份匹配 stage1 metadata，加入 keywords 和 jel_codes。没有猜测无法匹配的元数据。
得分=可见候选中的归一化 BM25 + 0.3·x-JEL + 0.3·y-JEL + 0.1·design_match。JEL 前三位相同记 1、前两位相同记 0.5。design 是加分项；A 保留其他设计的同题先例。
### B 路

DID→DID，IV→IV，SSIV→SSIV+IV。BM25 使用 threat_statement、mechanism、response_detail，命中 motif 加 1；同分时优先母题命中，再以 card_id 稳定排序。generic 无领域；instance 的 fields 仅来自对应 DesignCard.x_jel 的首字母。
有对应母题 generic 时优先保留最多 2 张，余位用于 instance；instance 不足时可补其他卡。跨领域配额分母只计算最终 instance 槽位：ceil(instance_count×quota)，generic 不计分母也不计跨领域数。未知领域不冒充跨领域，候选不足时按实际可用数量满足，并返回完整 quota 计数。
每条 compact 结果含 card_kind、raised_by、字段和可见 linked_critique_ids；comment 另标 is_comment=true 与“评论者提出的威胁”。每次返回上限 k=100；全文及引文通过 get_card 获取。
### get_card：PDF 来源与模型记录

威胁引文按 source_paper_id 找 PDF；综合批评卡按 evidence_sources 与 evidence 的一一对应关系找 comment/reply。返回的是物理页码与已核验的引用；CCIE snippet 仍标为未核验、没有物理页。server instructions 要求只引用 verified paper_text，不能把 CCIE 片段当作已核验引文。
读取现存 gateway/checkpoint，补全可分发的 self provenance 及威胁/批评 sidecar，未进行任何推理调用。provider、model_selector（原始显式选择器，可为 null）、default_model_selector、actual_model、run_id 分开返回。不把 CLI 的默认选择器假装成已回传的实际模型名。ThreatCard 的 selected_run、statement_support_runs、motif_support_runs 原样保留；两个 support 字段是从 0 开始的 run 序号列表，长度即支持轮数。

| 卡 | provider | 显式 selector | 默认 selector | actual_model | run | statement runs | motif runs |
|---|---|---|---|---|---|---|---|
| D:miguel2004conflict | claude_cli | None | None | claude-sonnet-5 | T02_design_v2 | None | None |
| T:miguel2004conflict:IV-INSTRUMENT-SPEC:1 | codex_cli | None | gpt-6.1-sol | None | T03_threats_v1:0 | [0, 1] | [0, 1, 2] |
| C:ciccone2011conflict | codex_cli | None | gpt-6.1-sol | None | T04_critique_v1:rainfall | None | None |

完整 get_card 原始响应与 PDF 映射见 [T05_get_card.json](T05_get_card.json)。

### 安装与自检

本机先运行 --help / --version，再实现 add/remove/get/list。[T05_cli_help.json](T05_cli_help.json) 保存参数原文、版本与实际二进制路径。
| runtime | 版本 | scope | 安装结果 | 备份 |
|---|---|---|---|---|
| claude | 2.1.209 (Claude Code) | user | installed | ${HOME}\.claude.json.p2c-backup-1794710002598434600 |
| codex | codex-cli 0.167.0-alpha.4.1 | user | installed | ${HOME}\.codex\config.toml.p2c-backup-1794710003520602300 |

注册启动命令为绝对路径 uv run --project <repo> python -m p2c serve。支持 user/project 与 dry-run；project 下 Claude 使用原生 --scope project，Codex 通过限定子进程 CODEX_HOME 调用原生命令写入 .codex/config.toml。Codex 项目配置的加载仍服从运行时的项目信任规则。重复安装为 unchanged；原生注册失败会恢复已有备份。
原生 CLI 有少量自身格式迁移：Codex 省略了另一服务器的空 args=[]（与默认等价），Claude 更新了 migrationVersion；两份安装前原文件均已备份，没有改动其他服务器的实际启动参数。
doctor 检查版本、用户级及项目级 MCP 条目、当前 repo 的 launcher、数据库与索引、Skill 文件路径和 Stata；只要至少一个可用 CLI 的 MCP 注册正确且库就绪即可通过，Skill 尚未安装作为 T06 状态报告，不冒充已安装。
当前 doctor.ok=True；Codex 使用桌面二进制 0.167.0-alpha.4.1，PATH 0.142.4 的既有升级提示仍保留，未盲目更换二进制或模型。

### 仓库外空目录的真实运行时验证

| 检查 | 结果 | 是否推理 |
|---|---|---|
| 标准 MCP SDK stdio | 列出 6 工具且 B 调用成功 | 0 |
| Codex app-server mcpServerStatus/list | 6 | 0 |
| Claude Code SDK 控制协议 mcp_status | 6 | 0 |

Claude 的原生 mcp get 先验证用户级注册可连接；随后流式控制通道使用同一注册项的隔离副本读取真实目录，没有发送 user 消息。Codex 直接查询已注册 paper2case 的目录，未创建推理 turn。证据：[Codex](T05_codex_catalog.json)、[Claude 目录](T05_claude_tools.json)、[Claude 注册健康](T05_claude_catalog.json)、[stdio 调用](T05_mcp_stdio.json)。

## Samples

每个示例均实际运行 A/B/D。CCIE 行级返回仅保存在本地、不随仓库分发；包含三组 A/B/D 完整原始 JSON 的 [本地报告](T05_examples_local.md) 与 [本地 JSON](T05_examples_local.json) 已加入 .gitignore。下方贴出自建 B/D 返回，CCIE 方法频率与 grep 行级结果仅留本地；A 返回数量及 self 命中数仅作摘要。

### ① 交错 DID：省份政策与就业

A 摘要：{"returned": 5, "self_results": 0}

~~~json
{
  "name": "staggered_did",
  "label": "Staggered provincial policy and employment",
  "requests": {
    "name": "staggered_did",
    "label": "Staggered provincial policy and employment",
    "A": {
      "x": "staggered provincial policy adoption",
      "y": "employment wages labor supply",
      "x_jel": [
        "J18"
      ],
      "y_jel": [
        "J21",
        "J31"
      ],
      "design": "DID",
      "expansion_terms": [
        "difference in differences",
        "event study",
        "staggered treatment"
      ],
      "k": 5
    },
    "B": {
      "design": "DID",
      "motif_ids": [
        "DID-TWFE-STAGGERED",
        "DID-PT-TREND",
        "DID-ANTICIPATION"
      ],
      "threat_text": "heterogeneous treatment effects already treated controls differential pretrends",
      "query_fields": [
        "J"
      ],
      "k": 8
    },
    "D": {
      "design": "DID",
      "motif_ids": [
        "DID-TWFE-STAGGERED",
        "DID-PT-TREND"
      ],
      "field": "J"
    }
  },
  "B": {
    "results": [
      {
        "card_id": "T:roth2023trending:DID-TWFE-STAGGERED",
        "paper_id": "roth2023trending",
        "source_paper_id": "roth2023trending",
        "design": "DID",
        "available_year": 2023,
        "card_kind": "generic",
        "raised_by": "method_paper",
        "motif_id": "DID-TWFE-STAGGERED",
        "motif_other_label": null,
        "layer": "estimation",
        "agreement": 1.0,
        "response_type": "alternative_estimator",
        "response_outcome": "na",
        "severity": "medium",
        "fields": [],
        "threat_statement": "With staggered adoption and heterogeneous treatment effects, static TWFE uses already-treated units as controls. Negative weights can reverse the sign of the estimate, and even positive weights can target an economically unhelpful average.",
        "mechanism": "Comparisons between already-treated cohorts mix changes in treatment effects with counterfactual outcome changes. Residualizing treatment against unit and time effects can assign negative weights to effects, particularly for early adopters late in the sample.",
        "response_detail": "Recommend heterogeneity-robust estimators using clean untreated comparisons and explicit target weights: Callaway–Sant’Anna group-time ATTs, Borusyak–Jaravel–Spiess imputation, Sun–Abraham, and related approaches. Select the estimator according to its comparison group and parallel-trends assumptions. Diagnostics include negative-weight shares, heterogeneity needed for sign reversal, Goodman–Bacon ",
        "linked_critique_ids": [],
        "score": 2.0,
        "motif_match": true,
        "is_cross_field": false,
        "score_components": {
          "bm25": 1.0,
          "motif": 1
        }
      },
      {
        "card_id": "T:goodmanbacon2021timing:DID-TWFE-STAGGERED:4",
        "paper_id": "goodmanbacon2021timing",
        "source_paper_id": "goodmanbacon2021timing",
        "design": "DID",
        "available_year": 2021,
        "card_kind": "generic",
        "raised_by": "method_paper",
        "motif_id": "DID-TWFE-STAGGERED",
        "motif_other_label": null,
        "layer": "estimation",
        "agreement": 1.0,
        "response_type": "alternative_estimator",
        "response_outcome": "passed",
        "severity": "medium",
        "fields": [],
        "threat_statement": "With staggered treatment, already-treated groups serve as controls for later-treated groups. Changes in those controls' treatment effects contaminate the single-coefficient TWFE estimate, potentially reversing its sign even under common counterfactual trends.",
        "mechanism": "Later-versus-earlier comparisons subtract changes in the earlier group's treatment effects. The resulting bias depends on timing and comparison weights; it can push estimates away from the sign of the true effect and is smaller when a large untreated group supplies comparisons.",
        "response_detail": "Recommend stacked comparisons that avoid already-treated controls, reweighting estimators, or suitable event-study specifications, with the paper qualifying that flexible event studies may also face problems. Plot and decompose the constituent comparisons. In the illustration, later-versus-earlier comparisons average 3.51 despite negative effects in other comparisons; removing these components cha",
        "linked_critique_ids": [],
        "score": 1.903094,
        "motif_match": true,
        "is_cross_field": false,
        "score_components": {
          "bm25": 0.9030935100324717,
          "motif": 1
        }
      },
      {
        "card_id": "T:gentzkow2011newspapers:DID-PT-TREND:1",
        "paper_id": "gentzkow2011newspapers",
        "source_paper_id": "gentzkow2011newspapers",
        "design": "DID",
        "available_year": 2011,
        "card_kind": "instance",
        "raised_by": "authors",
        "motif_id": "DID-PT-TREND",
        "motif_other_label": null,
        "layer": "identification",
        "agreement": 1.0,
        "response_type": "diagnostic_test",
        "response_outcome": "passed",
        "severity": "low",
        "fields": [
          "L",
          "N"
        ],
        "threat_statement": "Partisan newspapers may enter markets already moving toward their preferred party, producing a spurious persuasive effect.",
        "mechanism": "Newspapers choose affiliations in response to consumer ideology. Republican entry or Democratic exit can consequently coincide with Republican vote-share growth that would have occurred without the newspaper event.",
        "response_detail": "The authors inspect vote-share changes before and after partisan events, with and without state-year effects. A broad positive trend around Republican net entry essentially disappears after state-year controls, and no distinguishable on-impact effect remains. The controlled presidential vote-share coefficient is 0.0002 with standard error 0.0010; demographic controls and alternative trend specific",
        "linked_critique_ids": [],
        "score": 1.404336,
        "motif_match": true,
        "is_cross_field": true,
        "score_components": {
          "bm25": 0.40433588697425427,
          "motif": 1
        }
      },
      {
        "card_id": "T:donohue2001crime:DID-PT-TREND:3",
        "paper_id": "donohue2001crime",
        "source_paper_id": "foote2008crime",
        "design": "DID",
        "available_year": 2008,
        "card_kind": "instance",
        "raised_by": "comment",
        "motif_id": "DID-PT-TREND",
        "motif_other_label": null,
        "layer": "identification",
        "agreement": 1.0,
        "response_type": "robustness_check",
        "response_outcome": "failed",
        "severity": "high",
        "fields": [
          "I",
          "J",
          "K"
        ],
        "threat_statement": "Cross-state abortion-crime estimates may attribute differential crime declines to abortion when persistent state characteristics jointly determined early abortion and crime levels and their influence on crime subsequently changed. Division-year controls do not remove confounding operating within divisions.",
        "mechanism": "If common determinants of high abortion and high initial crime lose influence over time, high-abortion states experience larger crime declines without a causal abortion effect. State fixed effects cannot absorb changing effects of these characteristics, and geographic controls can concentrate identification on more strongly confounded within-division variation.",
        "response_detail": "Pre-1985 average abortion and crime rates are strongly positively correlated; population-weighted R-squared values are .37 for property crime and .62 for violent crime, rising to .60 and .72 within divisions. Adding pre-1985 mean log crime interacted with a linear trend reduces abortion coefficients by 77%, 52%, and 42% for property crime, violent crime, and murder; none remains significant. Resul",
        "linked_critique_ids": [
          "C:foote2008crime"
        ],
        "is_comment": true,
        "raised_by_label": "评论者提出的威胁",
        "score": 1.363022,
        "motif_match": true,
        "is_cross_field": false,
        "score_components": {
          "bm25": 0.36302201368472875,
          "motif": 1
        }
      },
      {
        "card_id": "T:stevenson2006divorce:DID-PT-TREND:2",
        "paper_id": "stevenson2006divorce",
        "source_paper_id": "stevenson2006divorce",
        "design": "DID",
        "available_year": 2003,
        "card_kind": "instance",
        "raised_by": "authors",
        "motif_id": "DID-PT-TREND",
        "motif_other_label": null,
        "layer": "identification",
        "agreement": 1.0,
        "response_type": "diagnostic_test",
        "response_outcome": "mixed",
        "severity": "medium",
        "fields": [
          "J",
          "K"
        ],
        "threat_statement": "The suicide decline could reflect pre-existing state trends rather than unilateral divorce reform.",
        "mechanism": "Differential trends in suicide could be attributed to reform; adding state-specific trends also makes the estimated female suicide response substantially less precise.",
        "response_detail": "The authors add reform leads and find them individually and jointly insignificant. State-specific trends reduce the estimated average female suicide effect from -8.3% to -5.4% and make it statistically insignificant; the trend specification cannot reject either the baseline response or no effect.",
        "linked_critique_ids": [],
        "score": 1.260683,
        "motif_match": true,
        "is_cross_field": false,
        "score_components": {
          "bm25": 0.2606831277140793,
          "motif": 1
        }
      },
      {
        "card_id": "T:gentzkow2011newspapers:DID-PT-TREND:2",
        "paper_id": "gentzkow2011newspapers",
        "source_paper_id": "gentzkow2011newspapers",
        "design": "DID",
        "available_year": 2011,
        "card_kind": "instance",
        "raised_by": "authors",
        "motif_id": "DID-PT-TREND",
        "motif_other_label": null,
        "layer": "identification",
        "agreement": 1.0,
        "response_type": "robustness_check",
        "response_outcome": "passed",
        "severity": "low",
        "fields": [
          "L",
          "N"
        ],
        "threat_statement": "Population and income growth affect newspaper profitability and may independently affect turnout, creating different underlying turnout trends around newspaper entries and exits.",
        "mechanism": "Newspapers enter growing markets, while population growth is associated with declining turnout. Unmeasured demographic and income trends therefore tend to understate the positive turnout effect, although the income relationship is less certain.",
        "response_detail": "The authors control for demographic changes and state-year effects, inspect leads and lags, compare political with nonpolitical newspapers, and allow smooth or population-pattern-restricted trends. Demographic controls raise the presidential turnout estimate from 0.26 to 0.34 percentage points and remove significant trends immediately around events, although an unexplained trend remains 28 years b",
        "linked_critique_ids": [],
        "score": 1.165754,
        "motif_match": true,
        "is_cross_field": true,
        "score_components": {
          "bm25": 0.16575375792006553,
          "motif": 1
        }
      },
      {
        "card_id": "T:donohue2001crime:DID-PT-TREND:1",
        "paper_id": "donohue2001crime",
        "source_paper_id": "donohue2001crime",
        "design": "DID",
        "available_year": 2000,
        "card_kind": "instance",
        "raised_by": "authors",
        "motif_id": "DID-PT-TREND",
        "motif_other_label": null,
        "layer": "identification",
        "agreement": 1.0,
        "response_type": "robustness_check",
        "response_outcome": "mixed",
        "severity": "high",
        "fields": [
          "I",
          "J",
          "K"
        ],
        "threat_statement": "Early-legalizing and high-abortion states might have had different underlying crime trends, making subsequent relative declines spurious.",
        "mechanism": "Pre-existing differences in crime trajectories could be attributed to abortion exposure rather than to other persistent state characteristics.",
        "response_detail": "The authors compare early legalizers' 1976–1982 trends and high- versus low-abortion states' 1973–1985 changes, finding no systematic pre-exposure differences. Adding state-specific trends produces mixed results: the violent-crime coefficient becomes insignificant at -.078 (.080), property crime reverses sign to .143 (.033), and murder becomes more negative at -.379 (.105).",
        "linked_critique_ids": [
          "C:foote2008crime"
        ],
        "score": 1.0,
        "motif_match": true,
        "is_cross_field": false,
        "score_components": {
          "bm25": 0.0,
          "motif": 1
        }
      },
      {
        "card_id": "T:stevenson2006divorce:DID-PT-TREND:1",
        "paper_id": "stevenson2006divorce",
        "source_paper_id": "stevenson2006divorce",
        "design": "DID",
        "available_year": 2003,
        "card_kind": "instance",
        "raised_by": "authors",
        "motif_id": "DID-PT-TREND",
        "motif_other_label": null,
        "layer": "identification",
        "agreement": 1.0,
        "response_type": "alternative_design",
        "response_outcome": "mixed",
        "severity": "high",
        "fields": [
          "J",
          "K"
        ],
        "threat_statement": "The decline in female intimate homicide may have begun before divorce reform and may reflect an alternative phenomenon.",
        "mechanism": "A pre-existing decline associated with reform timing would be attributed to unilateral divorce by the baseline panel estimates. A similar decline in non-intimate homicide would also weaken the proposed counterfactual for intimate homicide.",
        "response_detail": "The authors estimate reform leads and lags, use non-intimate homicide as a placebo, and estimate triple differences comparing intimate with non-intimate homicide. They describe the pre-reform timing as worrying. Non-intimate homicide is negatively but insignificantly associated with reform; the prose reports that the triple-difference female declines are not statistically significant. Other crime ",
        "linked_critique_ids": [],
        "score": 1.0,
        "motif_match": true,
        "is_cross_field": false,
        "score_components": {
          "bm25": 0.0,
          "motif": 1
        }
      }
    ],
    "filters": {
      "as_of_year": null,
      "exclude_paper_ids": []
    },
    "quota": {
      "instance_results": 6,
      "generic_results": 2,
      "required_cross_field": 2,
      "available_cross_field": 9,
      "returned_cross_field": 2,
      "satisfied_to_available_capacity": true
    }
  },
  "D": {
    "threat_rates": [
      {
        "design": "DID",
        "motif_id": "DID-PT-TREND",
        "field": "J",
        "as_of_year": 2016,
        "n_papers_design": 2,
        "n_papers_with_motif": 2,
        "share": 1.0,
        "share_unaddressed": 0.0,
        "severity_dist": {
          "high": 2,
          "medium": 0,
          "low": 0
        },
        "n_critiques": 1,
        "source": "self_instance_cards",
        "n": 2,
        "small_sample": true,
        "available_year": 2016,
        "warning": "小样本警告：n=2 < 10，该基率仅描述当前样本，不宜作为稳定的总体风险概率。"
      },
      {
        "design": "DID",
        "motif_id": "DID-TWFE-STAGGERED",
        "field": "J",
        "as_of_year": 2016,
        "n_papers_design": 2,
        "n_papers_with_motif": 0,
        "share": 0.0,
        "share_unaddressed": 0.0,
        "severity_dist": {
          "high": 0,
          "medium": 0,
          "low": 0
        },
        "n_critiques": 0,
        "source": "self_instance_cards",
        "n": 2,
        "small_sample": true,
        "available_year": 2016,
        "warning": "小样本警告：n=2 < 10，该基率仅描述当前样本，不宜作为稳定的总体风险概率。"
      }
    ],
    "method_usage": [],
    "warnings": [
      "小样本警告：n=2 < 10，该基率仅描述当前样本，不宜作为稳定的总体风险概率。",
      "小样本警告：n=1 < 10，该基率仅描述当前样本，不宜作为稳定的总体风险概率。",
      "小样本警告：n=7 < 10，该基率仅描述当前样本，不宜作为稳定的总体风险概率。"
    ],
    "filters": {
      "as_of_year": null,
      "exclude_paper_ids": []
    },
    "snapshot_year": 2016,
    "field_namespace": "JEL_initial",
    "method_usage_note": "CCIE-derived method-frequency rows are available only in the local report."
  }
}
~~~

### ② 降雨 IV：农业收入与冲突

A 摘要：{"returned": 5, "self_results": 1}

~~~json
{
  "name": "rainfall_iv",
  "label": "Rainfall instrument for agricultural income and conflict",
  "requests": {
    "name": "rainfall_iv",
    "label": "Rainfall instrument for agricultural income and conflict",
    "A": {
      "x": "agricultural income economic growth",
      "y": "civil conflict",
      "x_jel": [
        "O13",
        "Q14"
      ],
      "y_jel": [
        "D74"
      ],
      "design": "IV",
      "expansion_terms": [
        "rainfall shocks",
        "weather instrument",
        "rainfall growth levels"
      ],
      "k": 5
    },
    "B": {
      "design": "IV",
      "motif_ids": [
        "IV-INSTRUMENT-SPEC",
        "IV-EXCLUSION",
        "ANY-DYNAMICS",
        "IV-WEAK"
      ],
      "threat_text": "rainfall growth mean reversion income conflict persistence instrument construction weak first stage",
      "query_fields": [
        "O"
      ],
      "k": 8
    },
    "D": {
      "design": "IV",
      "motif_ids": [
        "IV-INSTRUMENT-SPEC",
        "IV-EXCLUSION"
      ],
      "field": "O"
    }
  },
  "B": {
    "results": [
      {
        "card_id": "T:miguel2004conflict:IV-INSTRUMENT-SPEC:1",
        "paper_id": "miguel2004conflict",
        "source_paper_id": "ciccone2011conflict",
        "design": "IV",
        "available_year": 2011,
        "card_kind": "instance",
        "raised_by": "comment",
        "motif_id": "IV-INSTRUMENT-SPEC",
        "motif_other_label": null,
        "layer": "identification",
        "agreement": 1.0,
        "response_type": "alternative_estimator",
        "response_outcome": "failed",
        "severity": "high",
        "fields": [
          "O"
        ],
        "threat_statement": "MSS interpret negative coefficients on rainfall growth as evidence that low rainfall levels and adverse rainfall shocks increase conflict. Ciccone argues that mean reversion makes rainfall growth an unsuitable measure of transitory rainfall shocks and shows that MSS's negative relationship is driven by high rainfall two years earlier.",
        "mechanism": "Rainfall growth combines the current rainfall shock with mean reversion following the previous shock. Its coefficients therefore mix effects of rainfall at different lags and can be negative even when adverse rainfall shocks reduce conflict at every lag. The comment states that this problem also applies to MSS's instrumental variables results.",
        "response_detail": "Ciccone replaces rainfall growth with current and two lagged log rainfall levels, retaining country intercepts and country trends. In MSS's data, the positive second-lag rainfall coefficient is significant at 5 percent for conflict onset and 10 percent for incidence, indicating less conflict following adverse rainfall shocks rather than the claimed increase. Incidence results hold with least squar",
        "linked_critique_ids": [
          "C:ciccone2011conflict"
        ],
        "is_comment": true,
        "raised_by_label": "评论者提出的威胁",
        "score": 2.0,
        "motif_match": true,
        "is_cross_field": false,
        "score_components": {
          "bm25": 1.0,
          "motif": 1
        }
      },
      {
        "card_id": "T:miguel2004conflict:IV-INSTRUMENT-SPEC:3",
        "paper_id": "miguel2004conflict",
        "source_paper_id": "miguel2004conflict",
        "design": "IV",
        "available_year": 2004,
        "card_kind": "instance",
        "raised_by": "authors",
        "motif_id": "IV-INSTRUMENT-SPEC",
        "motif_other_label": null,
        "layer": "identification",
        "agreement": 0.6666666666666666,
        "response_type": "robustness_check",
        "response_outcome": "mixed",
        "severity": "medium",
        "fields": [
          "O"
        ],
        "threat_statement": "The statistical strength of the growth-conflict result depends partly on whether rainfall growth or rainfall levels are used as instruments.",
        "mechanism": "Alternative rainfall transformations capture different identifying variation and yield different first-stage strength and second-stage precision.",
        "response_detail": "The authors estimate specifications using current and lagged rainfall levels or deviations from country-average rainfall. Results are broadly similar but weaker; with rainfall levels, growth coefficients remain negative but are not always statistically significant.",
        "linked_critique_ids": [
          "C:ciccone2011conflict"
        ],
        "score": 1.778035,
        "motif_match": true,
        "is_cross_field": false,
        "score_components": {
          "bm25": 0.7780345078975215,
          "motif": 1
        }
      },
      {
        "card_id": "T:miguel2004conflict:ANY-DYNAMICS:1",
        "paper_id": "miguel2004conflict",
        "source_paper_id": "ciccone2011conflict",
        "design": "IV",
        "available_year": 2011,
        "card_kind": "instance",
        "raised_by": "comment",
        "motif_id": "ANY-DYNAMICS",
        "motif_other_label": null,
        "layer": "estimation",
        "agreement": 1.0,
        "response_type": "alternative_estimator",
        "response_outcome": "mixed",
        "severity": "medium",
        "fields": [
          "O"
        ],
        "threat_statement": "Using conflict incidence combines conflict outbreak with continuation and implicitly assumes rainfall affects both in the same way. Ciccone also notes that conflict incidence is persistent, motivating an explicit lagged-incidence specification.",
        "mechanism": "An incidence regression cannot distinguish rainfall's effects on starting a conflict from its effects on continuing one. Adding lagged incidence captures persistence, but least squares with fixed effects and a fixed time dimension is inconsistent, motivating system-GMM.",
        "response_detail": "Ciccone estimates onset separately and adds lagged conflict incidence to incidence regressions, reporting both least squares and system-GMM. In MSS's sample, conflict is approximately 28 percentage points more likely following a year with conflict. Lagged rainfall growth remains significantly negative, but rainfall-level specifications indicate less conflict following adverse rainfall shocks; acco",
        "linked_critique_ids": [
          "C:ciccone2011conflict"
        ],
        "is_comment": true,
        "raised_by_label": "评论者提出的威胁",
        "score": 1.764483,
        "motif_match": true,
        "is_cross_field": false,
        "score_components": {
          "bm25": 0.7644831959335818,
          "motif": 1
        }
      },
      {
        "card_id": "T:miguel2004conflict:IV-EXCLUSION:3",
        "paper_id": "miguel2004conflict",
        "source_paper_id": "miguel2004conflict",
        "design": "IV",
        "available_year": 2004,
        "card_kind": "instance",
        "raised_by": "authors",
        "motif_id": "IV-EXCLUSION",
        "motif_other_label": null,
        "layer": "identification",
        "agreement": 1.0,
        "response_type": "diagnostic_test",
        "response_outcome": "mixed",
        "severity": "medium",
        "fields": [
          "O"
        ],
        "threat_statement": "Rainfall could affect conflict through income inequality, rural poverty, or government finances rather than through measured per capita growth alone.",
        "mechanism": "Rainfall-induced changes in economic conditions that are not captured by aggregate growth could independently influence conflict, preventing the IV coefficient from isolating the effect of per capita growth.",
        "response_detail": "Using World Bank central-government budget data covering approximately half the sample period, the authors find no significant association between rainfall growth and either total tax revenue or revenue relative to national income. Reliable cross-country data are unavailable for inequality and rural poverty, leaving those channels unresolved.",
        "linked_critique_ids": [
          "C:ciccone2011conflict"
        ],
        "score": 1.70336,
        "motif_match": true,
        "is_cross_field": false,
        "score_components": {
          "bm25": 0.7033595603660983,
          "motif": 1
        }
      },
      {
        "card_id": "T:dobbie2018bail:IV-WEAK:1",
        "paper_id": "dobbie2018bail",
        "source_paper_id": "dobbie2018bail",
        "design": "IV",
        "available_year": 2016,
        "card_kind": "instance",
        "raised_by": "authors",
        "motif_id": "IV-WEAK",
        "motif_other_label": null,
        "layer": "inference",
        "agreement": 1.0,
        "response_type": "diagnostic_test",
        "response_outcome": "passed",
        "severity": "low",
        "fields": [
          "K"
        ],
        "threat_statement": "Appeals of initial bail decisions and measurement error in annual judge leniency could weaken the relationship between initial judge assignment and actual release.",
        "mechanism": "Later decisions by other judges can dilute the initial assignment's effect, while within-year drift and case-specific judge tendencies attenuate the measured first stage. An insufficient first stage would undermine IV estimation and inference.",
        "response_detail": "The authors retain the first assigned judge to avoid potentially nonrandom subsequent assignments and assess first-stage strength. The reported instrument F-statistic is 569.1; a 10 percentage point increase in measured leniency predicts a 6.9 percentage point increase in three-day release with all controls. The instrument also predicts release within 14 days and ever before trial, supporting pers",
        "linked_critique_ids": [],
        "score": 1.48184,
        "motif_match": true,
        "is_cross_field": true,
        "score_components": {
          "bm25": 0.4818401281458583,
          "motif": 1
        }
      },
      {
        "card_id": "T:andrews2019weakiv:IV-WEAK:6",
        "paper_id": "andrews2019weakiv",
        "source_paper_id": "andrews2019weakiv",
        "design": "IV",
        "available_year": 2019,
        "card_kind": "generic",
        "raised_by": "method_paper",
        "motif_id": "IV-WEAK",
        "motif_other_label": null,
        "layer": "inference",
        "agreement": 1.0,
        "response_type": "diagnostic_test",
        "response_outcome": "na",
        "severity": "medium",
        "fields": [],
        "threat_statement": "Rejecting a zero first stage does not establish that instruments are sufficiently strong for conventional estimation or inference. A universal F-statistic cutoff also fails to distinguish bias criteria from inference criteria.",
        "mechanism": "Conventional inference can fail throughout a neighborhood of nonidentification, not just at a zero first stage. Relevant critical values depend on the chosen distortion criterion and instrument count.",
        "response_detail": "In homoskedastic models, test the null of weak instruments using Stock-Yogo critical values rather than merely testing a zero first stage. For a 10% relative-bias criterion with 3–30 instruments, 5% critical values range from 9 to 11.52; for a 15% maximal size criterion for nominal 5% t-tests, critical values rise from 8.96 with one instrument to 44.78 with 30. Use Cragg-Donald and the discussed S",
        "linked_critique_ids": [],
        "score": 1.404177,
        "motif_match": true,
        "is_cross_field": false,
        "score_components": {
          "bm25": 0.40417734389549903,
          "motif": 1
        }
      },
      {
        "card_id": "T:andrews2019weakiv:IV-WEAK:9",
        "paper_id": "andrews2019weakiv",
        "source_paper_id": "andrews2019weakiv",
        "design": "IV",
        "available_year": 2019,
        "card_kind": "generic",
        "raised_by": "method_paper",
        "motif_id": "IV-WEAK",
        "motif_other_label": null,
        "layer": "inference",
        "agreement": 1.0,
        "response_type": "alternative_estimator",
        "response_outcome": "passed",
        "severity": "medium",
        "fields": [],
        "threat_statement": "Weak first stages make conventional IV estimates and normal-based inference unreliable. With multiple endogenous regressors, the corresponding problem arises when the first-stage coefficient matrix is nearly rank deficient relative to sampling uncertainty.",
        "mechanism": "IV estimates depend nonlinearly on estimated first-stage coefficients near zero, so normal reduced-form and first-stage estimates need not yield approximately normal IV estimates. This can produce substantial bias, oversized t-tests, and confidence intervals with inadequate coverage.",
        "response_detail": "Use identification-robust inference by test inversion. Report Anderson-Rubin confidence sets regardless of first-stage strength in just-identified models; use CLR in homoskedastic overidentified models and a robust procedure efficient under strong identification in non-homoskedastic models. Calibrated simulations produce nominal 5% t-test rejection rates exceeding 30%. Among 34 just-identified emp",
        "linked_critique_ids": [],
        "score": 1.357591,
        "motif_match": true,
        "is_cross_field": false,
        "score_components": {
          "bm25": 0.35759142741073546,
          "motif": 1
        }
      },
      {
        "card_id": "T:angrist1991qob:IV-EXCLUSION:2",
        "paper_id": "angrist1991qob",
        "source_paper_id": "angrist1991qob",
        "design": "IV",
        "available_year": 1991,
        "card_kind": "instance",
        "raised_by": "authors",
        "motif_id": "IV-EXCLUSION",
        "motif_other_label": null,
        "layer": "identification",
        "agreement": 1.0,
        "response_type": "robustness_check",
        "response_outcome": "passed",
        "severity": "medium",
        "fields": [
          "I",
          "J"
        ],
        "threat_statement": "Quarter of birth also determines age, which can affect earnings independently of schooling. Simple Wald estimates for younger men therefore confound schooling returns with life-cycle earnings growth.",
        "mechanism": "First-quarter births are older but have less schooling. On an upward-sloping age-earnings profile, their age advantage offsets the earnings difference attributable to schooling, biasing the estimated return downward.",
        "response_detail": "The authors focus primarily on men aged 40–49, whose age-earnings profile is approximately flat, and estimate TSLS specifications with within-year quadratic age controls. For men aged 30–39, the simple Wald return is trivial and insignificant, whereas TSLS returns are positive and significant; adding age and age-squared raises the TSLS estimate further.",
        "linked_critique_ids": [],
        "score": 1.153749,
        "motif_match": true,
        "is_cross_field": true,
        "score_components": {
          "bm25": 0.15374894961976077,
          "motif": 1
        }
      }
    ],
    "filters": {
      "as_of_year": null,
      "exclude_paper_ids": []
    },
    "quota": {
      "instance_results": 6,
      "generic_results": 2,
      "required_cross_field": 2,
      "available_cross_field": 14,
      "returned_cross_field": 2,
      "satisfied_to_available_capacity": true
    }
  },
  "D": {
    "threat_rates": [
      {
        "design": "IV",
        "motif_id": "IV-EXCLUSION",
        "field": "O",
        "as_of_year": 2016,
        "n_papers_design": 2,
        "n_papers_with_motif": 2,
        "share": 1.0,
        "share_unaddressed": 0.0,
        "severity_dist": {
          "high": 1,
          "medium": 1,
          "low": 0
        },
        "n_critiques": 1,
        "source": "self_instance_cards",
        "n": 2,
        "small_sample": true,
        "available_year": 2016,
        "warning": "小样本警告：n=2 < 10，该基率仅描述当前样本，不宜作为稳定的总体风险概率。"
      },
      {
        "design": "IV",
        "motif_id": "IV-INSTRUMENT-SPEC",
        "field": "O",
        "as_of_year": 2016,
        "n_papers_design": 2,
        "n_papers_with_motif": 2,
        "share": 1.0,
        "share_unaddressed": 0.0,
        "severity_dist": {
          "high": 1,
          "medium": 1,
          "low": 0
        },
        "n_critiques": 1,
        "source": "self_instance_cards",
        "n": 2,
        "small_sample": true,
        "available_year": 2016,
        "warning": "小样本警告：n=2 < 10，该基率仅描述当前样本，不宜作为稳定的总体风险概率。"
      }
    ],
    "method_usage": [],
    "warnings": [
      "小样本警告：n=2 < 10，该基率仅描述当前样本，不宜作为稳定的总体风险概率。",
      "小样本警告：n=0 < 10，该基率仅描述当前样本，不宜作为稳定的总体风险概率。",
      "小样本警告：n=3 < 10，该基率仅描述当前样本，不宜作为稳定的总体风险概率。",
      "小样本警告：n=5 < 10，该基率仅描述当前样本，不宜作为稳定的总体风险概率。"
    ],
    "filters": {
      "as_of_year": null,
      "exclude_paper_ids": []
    },
    "snapshot_year": 2016,
    "field_namespace": "JEL_initial",
    "method_usage_note": "CCIE-derived method-frequency rows are available only in the local report."
  }
}
~~~

### ③ Bartik：进口冲击与地方劳动力市场

A 摘要：{"returned": 5, "self_results": 1}

~~~json
{
  "name": "bartik_ssiv",
  "label": "Import shocks and local labor markets",
  "requests": {
    "name": "bartik_ssiv",
    "label": "Import shocks and local labor markets",
    "A": {
      "x": "Chinese import competition trade exposure",
      "y": "local employment wages labor markets",
      "x_jel": [
        "F14",
        "F16"
      ],
      "y_jel": [
        "J21",
        "J31"
      ],
      "design": "SSIV",
      "expansion_terms": [
        "Bartik",
        "shift share",
        "industry shares",
        "China shock"
      ],
      "k": 5
    },
    "B": {
      "design": "SSIV",
      "motif_ids": [
        "SSIV-SHOCKS",
        "SSIV-SHARES",
        "SSIV-INFERENCE",
        "IV-WEAK"
      ],
      "threat_text": "correlated industry shocks endogenous exposure shares shock level inference weak instruments",
      "query_fields": [
        "F"
      ],
      "k": 8
    },
    "D": {
      "design": "SSIV",
      "motif_ids": [
        "SSIV-SHOCKS",
        "SSIV-SHARES"
      ],
      "field": "F"
    }
  },
  "B": {
    "results": [
      {
        "card_id": "T:borusyak2025ssguide:SSIV-INFERENCE",
        "paper_id": "borusyak2025ssguide",
        "source_paper_id": "borusyak2025ssguide",
        "design": "SSIV",
        "available_year": 2025,
        "card_kind": "generic",
        "raised_by": "method_paper",
        "motif_id": "SSIV-INFERENCE",
        "motif_other_label": null,
        "layer": "inference",
        "agreement": 1.0,
        "response_type": "alternative_estimator",
        "response_outcome": "na",
        "severity": "medium",
        "fields": [],
        "threat_statement": "Conventional inference can be invalid because units with similar exposure shares can have correlated instruments and correlated outcome errors.",
        "mechanism": "Shared exposure to unobserved industry shocks induces dependence across units that conventional unit-level standard errors may miss. Inference must reflect the assignment and dependence structure of the identifying shifts.",
        "response_detail": "Use the Adão–Kolesár–Morales exposure-robust variance estimator under mutually uncorrelated or known clustered shifts, or the equivalent shift-level IV regression. The latter preserves the SSIV coefficient and permits clustering, spatial dependence and serial correlation at the shift level; ssaggregate automates the required transformations.",
        "linked_critique_ids": [],
        "score": 2.0,
        "motif_match": true,
        "is_cross_field": false,
        "score_components": {
          "bm25": 1.0,
          "motif": 1
        }
      },
      {
        "card_id": "T:autor2013china:SSIV-SHARES:4",
        "paper_id": "autor2013china",
        "source_paper_id": "autor2013china",
        "design": "SSIV",
        "available_year": 2013,
        "card_kind": "instance",
        "raised_by": "authors",
        "motif_id": "SSIV-SHARES",
        "motif_other_label": null,
        "layer": "identification",
        "agreement": 1.0,
        "response_type": "alternative_design",
        "response_outcome": "na",
        "severity": "medium",
        "fields": [
          "F",
          "R"
        ],
        "threat_statement": "Local industry employment shares may already respond to anticipated China trade, making contemporaneous exposure weights endogenous.",
        "mechanism": "Apportioning imports using employment affected by anticipated competition creates simultaneity between local exposure and subsequent employment outcomes.",
        "response_detail": "The instrument uses industry and regional employment levels from the prior decade rather than start-of-period employment. The authors argue that this mitigates anticipation-related simultaneity; they do not establish that it eliminates it.",
        "linked_critique_ids": [],
        "score": 1.612764,
        "motif_match": true,
        "is_cross_field": false,
        "score_components": {
          "bm25": 0.6127641265874153,
          "motif": 1
        }
      },
      {
        "card_id": "T:borusyak2025ssguide:SSIV-SHOCKS:4",
        "paper_id": "borusyak2025ssguide",
        "source_paper_id": "borusyak2025ssguide",
        "design": "SSIV",
        "available_year": 2025,
        "card_kind": "generic",
        "raised_by": "method_paper",
        "motif_id": "SSIV-SHOCKS",
        "motif_other_label": null,
        "layer": "identification",
        "agreement": 1.0,
        "response_type": "diagnostic_test",
        "response_outcome": "mixed",
        "severity": "medium",
        "fields": [],
        "threat_statement": "Observed shifts may correlate with outcome confounders rather than approximate an exogenous shock experiment. Using proxies for ideal shifts creates the same problem if the proxy contains confounding variation.",
        "mechanism": "Identification fails when shifts systematically covary with exposure-weighted outcome unobservables. For example, subsidies concentrated in skill-intensive industries can correlate with immigration-driven labor supply changes in regions specializing in those industries; proxy shifts can likewise contain supply or demand variation unrelated to the intended experiment.",
        "response_detail": "Specify an ideal shift-level experiment; control for shift-share aggregates of shift-level confounders using the instrument's exposure shares, and for relevant unit-level confounders. Test balance both directly at the shift level and for the instrument at the unit level, including outcome pre-trends, and check sensitivity to controls. In the China-trade illustration, industry balance tests pass an",
        "linked_critique_ids": [],
        "score": 1.60119,
        "motif_match": true,
        "is_cross_field": false,
        "score_components": {
          "bm25": 0.6011900489122692,
          "motif": 1
        }
      },
      {
        "card_id": "T:miguel2004conflict:IV-WEAK:1",
        "paper_id": "miguel2004conflict",
        "source_paper_id": "miguel2004conflict",
        "design": "IV",
        "available_year": 2004,
        "card_kind": "instance",
        "raised_by": "authors",
        "motif_id": "IV-WEAK",
        "motif_other_label": null,
        "layer": "inference",
        "agreement": 1.0,
        "response_type": "robustness_check",
        "response_outcome": "mixed",
        "severity": "medium",
        "fields": [
          "O"
        ],
        "threat_statement": "The rainfall instruments are somewhat weak, potentially biasing 2SLS estimates toward OLS.",
        "mechanism": "Limited first-stage explanatory power can make the IV estimates inherit OLS bias; the authors report a first-stage F-statistic of 4.5 in the fixed-effects specification.",
        "response_detail": "The authors explored additional rainfall lags, interactions, levels, and interactions with agriculture and rural population shares. These produced weaker first-stage results, so they retained the parsimonious specification. No weak-instrument-robust inference is reported.",
        "linked_critique_ids": [
          "C:ciccone2011conflict"
        ],
        "score": 1.487221,
        "motif_match": true,
        "is_cross_field": true,
        "score_components": {
          "bm25": 0.48722083904020924,
          "motif": 1
        }
      },
      {
        "card_id": "T:card2001immigrant:SSIV-SHARES",
        "paper_id": "card2001immigrant",
        "source_paper_id": "card2001immigrant",
        "design": "SSIV",
        "available_year": 2001,
        "card_kind": "instance",
        "raised_by": "authors",
        "motif_id": "SSIV-SHARES",
        "motif_other_label": null,
        "layer": "identification",
        "agreement": 1.0,
        "response_type": "argument_only",
        "response_outcome": "na",
        "severity": "medium",
        "fields": [
          "F",
          "J"
        ],
        "threat_statement": "Historical immigrant settlement shares may remain correlated with current occupation-specific productivity shocks when productivity and source-country occupational specialization persist.",
        "mechanism": "Persistent demand conditions can influence where the earlier immigrant cohort settled and continue to affect current outcomes. The supply-push instrument then inherits this correlation through its historical settlement shares and is not strictly exogenous.",
        "response_detail": "The author proposes potentially addressing the problem by finding instruments for earlier immigrants' location choices and constructing supply-push indexes from predicted settlement patterns. No implementation or empirical result for this proposal is reported.",
        "linked_critique_ids": [],
        "score": 1.460691,
        "motif_match": true,
        "is_cross_field": false,
        "score_components": {
          "bm25": 0.46069081107605436,
          "motif": 1
        }
      },
      {
        "card_id": "T:autor2013china:SSIV-SHOCKS:4",
        "paper_id": "autor2013china",
        "source_paper_id": "autor2013china",
        "design": "SSIV",
        "available_year": 2013,
        "card_kind": "instance",
        "raised_by": "authors",
        "motif_id": "SSIV-SHOCKS",
        "motif_other_label": null,
        "layer": "identification",
        "agreement": 0.6666666666666666,
        "response_type": "argument_only",
        "response_outcome": "na",
        "severity": "medium",
        "fields": [
          "F",
          "R"
        ],
        "threat_statement": "Weak US industry productivity growth could drive Chinese import growth in both US and other high-income markets.",
        "mechanism": "A US productivity shock can reduce US sales and employment while inducing multiple destinations to replace US products with Chinese goods, confounding the instrument with US supply conditions.",
        "response_detail": "The authors explicitly cannot rule this out. They argue that Chinese productivity growth is an important driver, citing annual manufacturing TFP growth of 8.0 percent in China during 1998–2007 versus 3.9 percent in the United States.",
        "linked_critique_ids": [],
        "score": 1.438646,
        "motif_match": true,
        "is_cross_field": false,
        "score_components": {
          "bm25": 0.4386464820124235,
          "motif": 1
        }
      },
      {
        "card_id": "T:autor2013china:SSIV-SHOCKS:3",
        "paper_id": "autor2013china",
        "source_paper_id": "autor2013china",
        "design": "SSIV",
        "available_year": 2013,
        "card_kind": "instance",
        "raised_by": "authors",
        "motif_id": "SSIV-SHOCKS",
        "motif_other_label": null,
        "layer": "identification",
        "agreement": 0.6666666666666666,
        "response_type": "robustness_check",
        "response_outcome": "mixed",
        "severity": "medium",
        "fields": [
          "F",
          "R"
        ],
        "threat_statement": "Technology shocks common to high-income countries could displace labor-intensive production and induce Chinese imports, reversing the proposed causal ordering.",
        "mechanism": "Automation may jointly reduce manufacturing employment and increase Chinese import penetration across instrument countries, making import shocks correlated with an independent cause of employment losses.",
        "response_detail": "The authors acknowledge that they cannot categorically reject this explanation and offer evidence of China-specific reforms and productive-capacity growth. They also control for initial routine-task employment and occupational offshorability; the fully controlled import coefficient remains -0.596 and highly significant.",
        "linked_critique_ids": [],
        "score": 1.246097,
        "motif_match": true,
        "is_cross_field": false,
        "score_components": {
          "bm25": 0.24609734139403858,
          "motif": 1
        }
      },
      {
        "card_id": "T:acemoglu2001institutions:IV-WEAK:1",
        "paper_id": "acemoglu2001institutions",
        "source_paper_id": "acemoglu2001institutions",
        "design": "IV",
        "available_year": 2000,
        "card_kind": "instance",
        "raised_by": "authors",
        "motif_id": "IV-WEAK",
        "motif_other_label": null,
        "layer": "inference",
        "agreement": 1.0,
        "response_type": "robustness_check",
        "response_outcome": "mixed",
        "severity": "high",
        "fields": [
          "H",
          "O",
          "P"
        ],
        "threat_statement": "Within Africa, settler mortality has a substantially weaker first-stage relationship with the principal institutional measure, and the institutional effect becomes insignificant.",
        "mechanism": "Limited predictive variation in this subsample undermines precise identification; the result also depends on which institutional proxy is used.",
        "response_detail": "The authors estimate Africa-only regressions with alternative institutional measures. Effects remain significant for constraints on the executive and the Fraser Institute rule-of-law measure, but not for the other measures. They conclude that the mortality-institutions relationship is weaker within Africa; no weak-instrument-robust inference is reported.",
        "linked_critique_ids": [
          "C:albouy2012institutions"
        ],
        "score": 1.204859,
        "motif_match": true,
        "is_cross_field": true,
        "score_components": {
          "bm25": 0.20485919971358021,
          "motif": 1
        }
      }
    ],
    "filters": {
      "as_of_year": null,
      "exclude_paper_ids": []
    },
    "quota": {
      "instance_results": 6,
      "generic_results": 2,
      "required_cross_field": 2,
      "available_cross_field": 48,
      "returned_cross_field": 2,
      "satisfied_to_available_capacity": true
    }
  },
  "D": {
    "threat_rates": [
      {
        "design": "SSIV",
        "motif_id": "SSIV-SHARES",
        "field": "F",
        "as_of_year": 2016,
        "n_papers_design": 2,
        "n_papers_with_motif": 2,
        "share": 1.0,
        "share_unaddressed": 0.0,
        "severity_dist": {
          "high": 0,
          "medium": 2,
          "low": 0
        },
        "n_critiques": 0,
        "source": "self_instance_cards",
        "n": 2,
        "small_sample": true,
        "available_year": 2016,
        "warning": "小样本警告：n=2 < 10，该基率仅描述当前样本，不宜作为稳定的总体风险概率。"
      },
      {
        "design": "SSIV",
        "motif_id": "SSIV-SHOCKS",
        "field": "F",
        "as_of_year": 2016,
        "n_papers_design": 2,
        "n_papers_with_motif": 1,
        "share": 0.5,
        "share_unaddressed": 0.0,
        "severity_dist": {
          "high": 0,
          "medium": 1,
          "low": 0
        },
        "n_critiques": 0,
        "source": "self_instance_cards",
        "n": 2,
        "small_sample": true,
        "available_year": 2016,
        "warning": "小样本警告：n=2 < 10，该基率仅描述当前样本，不宜作为稳定的总体风险概率。"
      }
    ],
    "method_usage": [],
    "warnings": [
      "小样本警告：n=2 < 10，该基率仅描述当前样本，不宜作为稳定的总体风险概率。",
      "小样本警告：n=0 < 10，该基率仅描述当前样本，不宜作为稳定的总体风险概率。",
      "小样本警告：n=1 < 10，该基率仅描述当前样本，不宜作为稳定的总体风险概率。",
      "小样本警告：n=3 < 10，该基率仅描述当前样本，不宜作为稳定的总体风险概率。",
      "小样本警告：n=6 < 10，该基率仅描述当前样本，不宜作为稳定的总体风险概率。"
    ],
    "filters": {
      "as_of_year": null,
      "exclude_paper_ids": []
    },
    "snapshot_year": 2016,
    "field_namespace": "JEL_initial",
    "method_usage_note": "CCIE-derived method-frequency rows are available only in the local report."
  }
}
~~~

### 防泄漏演示：Miguel 原文，cutoff=2004，exclude 原文

以下是实际 B 返回，以及对 Ciccone 威胁卡和综合批评卡的 get_card 拒绝结果。还分别单独测试了时间过滤和排除过滤，避免两个条件互相掩盖失效。原文作者卡与 comment 卡通过目标 ID 一并排除，未来批评链接也不出现。

~~~json
{
  "request": {
    "design": "IV",
    "motif_ids": [
      "IV-INSTRUMENT-SPEC",
      "IV-EXCLUSION",
      "ANY-DYNAMICS"
    ],
    "threat_text": "rainfall growth mean reversion agricultural income conflict persistence",
    "query_fields": [
      "O"
    ],
    "as_of_year": 2004,
    "exclude_paper_ids": [
      "miguel2004conflict"
    ],
    "k": 10
  },
  "B": {
    "results": [
      {
        "card_id": "T:acemoglu2001institutions:IV-EXCLUSION:2",
        "paper_id": "acemoglu2001institutions",
        "source_paper_id": "acemoglu2001institutions",
        "design": "IV",
        "available_year": 2000,
        "card_kind": "instance",
        "raised_by": "authors",
        "motif_id": "IV-EXCLUSION",
        "motif_other_label": null,
        "layer": "identification",
        "agreement": 1.0,
        "response_type": "diagnostic_test",
        "response_outcome": "passed",
        "severity": "medium",
        "fields": [
          "H",
          "O",
          "P"
        ],
        "threat_statement": "Historical mortality may affect current income through settlement-related culture or population composition, rather than solely through institutions.",
        "mechanism": "If settlers brought productive cultural attributes or European ancestry independently affects income, mortality-induced settlement changes could influence performance outside the institutional channel.",
        "response_detail": "The authors use settlement in 1900 and early institutional measures as additional or alternative instruments. Overidentifying restrictions are never rejected; adding log mortality directly gives, for example, -0.06 (s.e. 0.07). They also control for current European descent and report that institutions remain significant. They qualify the overidentification results by the tests' power and explicit",
        "linked_critique_ids": [],
        "score": 2.0,
        "motif_match": true,
        "is_cross_field": false,
        "score_components": {
          "bm25": 1.0,
          "motif": 1
        }
      },
      {
        "card_id": "T:acemoglu2001institutions:IV-EXCLUSION:3",
        "paper_id": "acemoglu2001institutions",
        "source_paper_id": "acemoglu2001institutions",
        "design": "IV",
        "available_year": 2000,
        "card_kind": "instance",
        "raised_by": "authors",
        "motif_id": "IV-EXCLUSION",
        "motif_other_label": null,
        "layer": "identification",
        "agreement": 1.0,
        "response_type": "robustness_check",
        "response_outcome": "passed",
        "severity": "medium",
        "fields": [
          "H",
          "O",
          "P"
        ],
        "threat_statement": "Historical settler mortality may capture direct effects of climate and the current disease environment on income rather than only the effect of institutions.",
        "mechanism": "Persistent climate and malaria exposure could connect historical European mortality to present productivity and health through channels outside institutions.",
        "response_detail": "The authors control for temperature and humidity and for the population share exposed to endemic falciporum malaria in 1994. The prose reports an institutional coefficient of 0.76 (s.e. 0.27), compared with 0.95 at baseline, while malaria is insignificant. They also argue that local immunity and the endogeneity of malaria prevalence weaken the direct-disease interpretation.",
        "linked_critique_ids": [],
        "score": 1.766318,
        "motif_match": true,
        "is_cross_field": false,
        "score_components": {
          "bm25": 0.7663176554724321,
          "motif": 1
        }
      },
      {
        "card_id": "T:angrist1991qob:IV-EXCLUSION:2",
        "paper_id": "angrist1991qob",
        "source_paper_id": "angrist1991qob",
        "design": "IV",
        "available_year": 1991,
        "card_kind": "instance",
        "raised_by": "authors",
        "motif_id": "IV-EXCLUSION",
        "motif_other_label": null,
        "layer": "identification",
        "agreement": 1.0,
        "response_type": "robustness_check",
        "response_outcome": "passed",
        "severity": "medium",
        "fields": [
          "I",
          "J"
        ],
        "threat_statement": "Quarter of birth also determines age, which can affect earnings independently of schooling. Simple Wald estimates for younger men therefore confound schooling returns with life-cycle earnings growth.",
        "mechanism": "First-quarter births are older but have less schooling. On an upward-sloping age-earnings profile, their age advantage offsets the earnings difference attributable to schooling, biasing the estimated return downward.",
        "response_detail": "The authors focus primarily on men aged 40–49, whose age-earnings profile is approximately flat, and estimate TSLS specifications with within-year quadratic age controls. For men aged 30–39, the simple Wald return is trivial and insignificant, whereas TSLS returns are positive and significant; adding age and age-squared raises the TSLS estimate further.",
        "linked_critique_ids": [],
        "score": 1.607085,
        "motif_match": true,
        "is_cross_field": true,
        "score_components": {
          "bm25": 0.6070850888194271,
          "motif": 1
        }
      },
      {
        "card_id": "T:acemoglu2001institutions:IV-INSTRUMENT-SPEC:1",
        "paper_id": "acemoglu2001institutions",
        "source_paper_id": "acemoglu2001institutions",
        "design": "IV",
        "available_year": 2000,
        "card_kind": "instance",
        "raised_by": "authors",
        "motif_id": "IV-INSTRUMENT-SPEC",
        "motif_other_label": null,
        "layer": "identification",
        "agreement": 1.0,
        "response_type": "robustness_check",
        "response_outcome": "passed",
        "severity": "medium",
        "fields": [
          "H",
          "O",
          "P"
        ],
        "threat_statement": "Later nineteenth-century military mortality may understate the mortality civilian settlers would have faced because military medicine and campaign management improved.",
        "mechanism": "Mortality observed during short, managed campaigns captures medical and operational conditions as well as the settlement disease environment, making the timing of the instrument consequential.",
        "response_detail": "The authors use the earliest available mortality observation for each country and separately estimate the model using only the early Curtin data. That 17-country sample produces institutional coefficients of 1.0 and 1.1, both significant. They retain Ethiopia despite acknowledging that its successful campaign understates settler mortality.",
        "linked_critique_ids": [],
        "score": 1.0,
        "motif_match": true,
        "is_cross_field": false,
        "score_components": {
          "bm25": 0.0,
          "motif": 1
        }
      },
      {
        "card_id": "T:angrist1991qob:IV-EXCLUSION:1",
        "paper_id": "angrist1991qob",
        "source_paper_id": "angrist1991qob",
        "design": "IV",
        "available_year": 1991,
        "card_kind": "instance",
        "raised_by": "authors",
        "motif_id": "IV-EXCLUSION",
        "motif_other_label": null,
        "layer": "identification",
        "agreement": 1.0,
        "response_type": "diagnostic_test",
        "response_outcome": "mixed",
        "severity": "medium",
        "fields": [
          "I",
          "J"
        ],
        "threat_statement": "Age at school entry could affect academic performance and earnings independently of completed schooling. This would invalidate quarter of birth as an excluded instrument.",
        "mechanism": "If first-quarter births benefit from entering school older, they may have greater unobserved ability at a given schooling level despite completing less schooling. If employers reward that ability, season-of-birth IV estimates understate the schooling return; the authors treat this psychological mechanism as hypothetical.",
        "response_detail": "The authors examine postsecondary schooling and earnings among college graduates, whose schooling was not prolonged by compulsory attendance. Postsecondary patterns are weaker and different, although some differences remain statistically significant. Quarter-of-birth earnings effects among college graduates are insignificant: the 1970 joint test does not reject at the 25 percent level, with simila",
        "linked_critique_ids": [],
        "score": 1.0,
        "motif_match": true,
        "is_cross_field": true,
        "score_components": {
          "bm25": 0.0,
          "motif": 1
        }
      },
      {
        "card_id": "T:angrist1991qob:IV-EXCLUSION:3",
        "paper_id": "angrist1991qob",
        "source_paper_id": "angrist1991qob",
        "design": "IV",
        "available_year": 1991,
        "card_kind": "instance",
        "raised_by": "authors",
        "motif_id": "IV-EXCLUSION",
        "motif_other_label": null,
        "layer": "identification",
        "agreement": 1.0,
        "response_type": "argument_only",
        "response_outcome": "na",
        "severity": "low",
        "fields": [
          "I",
          "J"
        ],
        "threat_statement": "Quarter of birth is related to World War II veteran status for men born between 1925 and 1928, potentially introducing an earnings channel other than schooling.",
        "mechanism": "If birth timing affects military service and service affects earnings, the quarter-of-birth instrument captures a veteran earnings effect as well as the schooling effect.",
        "response_detail": "The authors state that men born after 1930 were not covered by the World War II draft and that the veteran earnings premium for men born in 1925–1928 is negative but very close to zero.",
        "linked_critique_ids": [],
        "score": 1.0,
        "motif_match": true,
        "is_cross_field": true,
        "score_components": {
          "bm25": 0.0,
          "motif": 1
        }
      },
      {
        "card_id": "T:acemoglu2001institutions:IV-INFERENCE-LEVERAGE:2",
        "paper_id": "acemoglu2001institutions",
        "source_paper_id": "acemoglu2001institutions",
        "design": "IV",
        "available_year": 2000,
        "card_kind": "instance",
        "raised_by": "authors",
        "motif_id": "IV-INFERENCE-LEVERAGE",
        "motif_other_label": null,
        "layer": "inference",
        "agreement": 1.0,
        "response_type": "robustness_check",
        "response_outcome": "passed",
        "severity": "medium",
        "fields": [
          "H",
          "O",
          "P"
        ],
        "threat_statement": "The estimated institutional effect could be driven by the Neo-Europes or African observations.",
        "mechanism": "Extreme regional observations may dominate the cross-country mortality-institutions-income relationship.",
        "response_detail": "Dropping the United States, Canada, Australia, and New Zealand gives coefficients of 1.29 (s.e. 0.37) without latitude and 1.20 (s.e. 0.35) with latitude. Dropping Africa gives 0.61 (s.e. 0.11) and 0.59 (s.e. 0.12). All remain significant.",
        "linked_critique_ids": [],
        "score": 0.875684,
        "motif_match": false,
        "is_cross_field": false,
        "score_components": {
          "bm25": 0.8756839115781234,
          "motif": 0
        }
      },
      {
        "card_id": "T:acemoglu2001institutions:IV-INDEPENDENCE:2",
        "paper_id": "acemoglu2001institutions",
        "source_paper_id": "acemoglu2001institutions",
        "design": "IV",
        "available_year": 2000,
        "card_kind": "instance",
        "raised_by": "authors",
        "motif_id": "IV-INDEPENDENCE",
        "motif_other_label": null,
        "layer": "identification",
        "agreement": 1.0,
        "response_type": "robustness_check",
        "response_outcome": "passed",
        "severity": "medium",
        "fields": [
          "H",
          "O",
          "P"
        ],
        "threat_statement": "Settler mortality may be correlated with other determinants of current income, so the instrument could attribute their effects to institutions.",
        "mechanism": "Geography, colonial origin, legal origin, religion, resources, soil quality, and ethnolinguistic fragmentation could confound the relationship between historical mortality and current economic performance.",
        "response_detail": "The authors add latitude, continent indicators, colonizer indicators, legal origin, religion, soil quality, natural resources, landlocked status, and ethnolinguistic fragmentation. They report little change overall; the fragmentation specification gives an institutions coefficient of 0.74 (s.e. 0.13), versus 0.95 at baseline.",
        "linked_critique_ids": [],
        "score": 0.770902,
        "motif_match": false,
        "is_cross_field": false,
        "score_components": {
          "bm25": 0.7709024178229935,
          "motif": 0
        }
      },
      {
        "card_id": "T:acemoglu2001institutions:ANY-BAD-CONTROLS",
        "paper_id": "acemoglu2001institutions",
        "source_paper_id": "acemoglu2001institutions",
        "design": "IV",
        "available_year": 2000,
        "card_kind": "instance",
        "raised_by": "authors",
        "motif_id": "ANY-BAD-CONTROLS",
        "motif_other_label": null,
        "layer": "estimation",
        "agreement": 1.0,
        "response_type": "argument_only",
        "response_outcome": "na",
        "severity": "medium",
        "fields": [
          "H",
          "O",
          "P"
        ],
        "threat_statement": "Current malaria prevalence and ethnolinguistic fragmentation are endogenous robustness controls that can bias the estimated institutional effect downward.",
        "mechanism": "Development and institutional quality affect disease eradication and fragmentation. Under the authors' stated sign and stability assumptions, conditioning on these jointly determined variables introduces downward bias.",
        "response_detail": "The authors provide a simultaneous-equations derivation in Appendix C and interpret the controlled estimates as understating institutional effects. The malaria-controlled estimate is 0.76 versus 0.95 at baseline; the fragmentation-controlled estimate is 0.74 (s.e. 0.13). No estimator resolving the controls' endogeneity is reported.",
        "linked_critique_ids": [],
        "score": 0.0,
        "motif_match": false,
        "is_cross_field": false,
        "score_components": {
          "bm25": 0.0,
          "motif": 0
        }
      },
      {
        "card_id": "T:acemoglu2001institutions:ANY-DATA-ERROR:2",
        "paper_id": "acemoglu2001institutions",
        "source_paper_id": "acemoglu2001institutions",
        "design": "IV",
        "available_year": 2000,
        "card_kind": "instance",
        "raised_by": "authors",
        "motif_id": "ANY-DATA-ERROR",
        "motif_other_label": null,
        "layer": "estimation",
        "agreement": 1.0,
        "response_type": "robustness_check",
        "response_outcome": "passed",
        "severity": "medium",
        "fields": [
          "H",
          "O",
          "P"
        ],
        "threat_statement": "Historical military mortality may mismeasure potential settler mortality, particularly for later, well-managed campaigns and estimates based on small samples.",
        "mechanism": "Military disease prevention and short deployments can understate civilian settlement risks, while epidemic episodes and small military samples can yield unusually high rates.",
        "response_detail": "The authors use the earliest available estimates, retain Ethiopia despite its acknowledged underestimate, and vary source quality and sample coverage. Restricting to 17 early-data countries gives 1.0 (s.e. 0.25) without latitude and 1.1 (s.e. 0.33) with latitude. A conservative African series based on longer observation periods also gives similar results.",
        "linked_critique_ids": [],
        "score": 0.0,
        "motif_match": false,
        "is_cross_field": false,
        "score_components": {
          "bm25": 0.0,
          "motif": 0
        }
      }
    ],
    "filters": {
      "as_of_year": 2004,
      "exclude_paper_ids": [
        "miguel2004conflict"
      ]
    },
    "quota": {
      "instance_results": 10,
      "generic_results": 0,
      "required_cross_field": 3,
      "available_cross_field": 6,
      "returned_cross_field": 3,
      "satisfied_to_available_capacity": true
    }
  },
  "get_card_rejections": {
    "T:miguel2004conflict:ANY-DYNAMICS:1": {
      "cutoff_only": {
        "card": null,
        "reason": "not_found_or_filtered"
      },
      "exclude_only": {
        "card": null,
        "reason": "not_found_or_filtered"
      }
    },
    "T:miguel2004conflict:IV-INSTRUMENT-SPEC:1": {
      "cutoff_only": {
        "card": null,
        "reason": "not_found_or_filtered"
      },
      "exclude_only": {
        "card": null,
        "reason": "not_found_or_filtered"
      }
    },
    "C:ciccone2011conflict": {
      "cutoff_only": {
        "card": null,
        "reason": "not_found_or_filtered"
      },
      "exclude_only": {
        "card": null,
        "reason": "not_found_or_filtered"
      }
    }
  },
  "grep": {
    "results": [],
    "filters": {
      "as_of_year": 2004,
      "exclude_paper_ids": [
        "miguel2004conflict"
      ]
    },
    "ccie_results_kept_local": 4
  },
  "checks": {
    "all_results_available_by_2004": true,
    "target_and_comment_excluded": true,
    "future_linked_critiques_absent": true,
    "cutoff_and_exclusion_independently_enforced": true
  }
}
~~~

## Failures

当前功能验证无失败。两种运行时均真实列出 6 个工具；没有把 Claude 健康检查单独当作目录成功，也没有用模型生成的工具清单代替实际目录。当前样本的基率仍为小样本；返回中已明确警告。
Skill 尚未制作与安装属于 T06，不是本轮声称已验证的功能。

## Deviations

为 D 的 exclude_paper_ids 增加本地 method_papers 表，保留原来的 6 张基础表；其 33 个总体设计×期间聚合与 T01 结果逐项一致。JEL 首字母筛选直接使用已匹配的 CCIE metadata.jel_codes，命名领域标志沿用原 is_* 口径，两者不靠人工猜映射混用。
A 的 CCIE 行级原始样例按 AGENTS 的本地使用规则存入忽略文件，仍完整供本机审查；这延续 T01 的许可处理方式，不分发行级 CCIE 数据。

## Open questions

无阻塞项。已知工具度量效度的 taxonomy 边界按 reviews/T04_review.md 留待 v2，未改分类以避免无关重抽。
另外发现抽取阶段 checkpoint 指纹目前包含全部 llm 阶段配置。后续扩库前可另行评估按阶段隔离指纹的迁移；gateway 仍按实际请求与 provider 校验缓存。本轮只检索和构库，没有触发这类重抽。

## How to verify

~~~powershell
& '.\.venv\Scripts\python.exe' -m pytest -q
& '.\.venv\Scripts\python.exe' -m p2c serve --dry-run
& '.\.venv\Scripts\python.exe' -m p2c kb build
& '.\.venv\Scripts\python.exe' -m p2c install --target both --scope user --dry-run
& '.\.venv\Scripts\python.exe' -m p2c doctor
~~~

构库复跑应 unchanged，安装复跑也应 unchanged；usage 维持 141。测试涵盖未来综合卡（comment 年早、reply 年晚）、原文/评论/批评联动排除、SSIV 继承、跨领域配额、母题加分、PDF 来源、provider/selector 区分、缺 CCIE 启动、原生注册备份/回滚。
CLI 和配置依据：[Codex MCP 官方文档](https://learn.chatgpt.com/docs/extend/mcp?surface=cli)、[Codex Skill 目录](https://learn.chatgpt.com/docs/build-skills)、[Claude 配置](https://code.claude.com/docs/en/settings)、[Claude Skill 目录](https://code.claude.com/docs/en/skills)。Claude 目录控制消息依据 [Anthropic SDK 源码](https://github.com/anthropics/claude-agent-sdk-python/blob/main/src/claude_agent_sdk/_internal/query.py)；Codex 方法与参数另由当前二进制生成 JSON Schema 核对。使用了 openai-docs 技能核对 Codex 文档。
受保护文件 SHA-256：

~~~json
{
  "docs/PLAN_v1.md": "e9f5001b843df72a3899be37ad99d43079b060ccab439ea65fae2c1524bd1ded",
  "specs/threat_taxonomy_v1.yaml": "57a7a240a5832dcd0e553f398b913d03d99795492f55e9cdde39ed624c7b9ac8",
  "specs/diagnostics_v1.yaml": "0c1d26285367defe694ccab1336c71a238484b0b8c17c8063e018124df4713fb"
}
~~~

已停在 T05 交接处，等待审查。

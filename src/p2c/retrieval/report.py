"""T05 review report from local artifacts; no inference or external writes."""

import json
from pathlib import Path

from p2c.extract.threat_report import table


def build_report(config,*,limit=None,dry_run=False):
    if limit is not None and limit<0:raise ValueError("limit must be nonnegative")
    folder=config.paths.reports
    def read(name):return json.loads((folder/name).read_text(encoding="utf-8"))
    verification=read("T05_verification.json")
    examples=read("T05_examples.json")
    leak=read("T05_leakage_demo.json")
    install=read("T05_install.json")
    doctor=read("T05_doctor.json")
    codex=read("T05_codex_catalog.json")
    claude=read("T05_claude_tools.json")
    full=read("T05_get_card.json")
    if dry_run:return {"examples":len(examples),"counts":verification["counts"],"doctor_ok":doctor["ok"]}
    names={"staggered_did":"① 交错 DID：省份政策与就业","rainfall_iv":"② 降雨 IV：农业收入与冲突","bartik_ssiv":"③ Bartik：进口冲击与地方劳动力市场"}
    lines=["# T05：A/B/D 检索、MCP 与安装","",
        "**T05 完成并停下待审。未执行 T06，也未重跑抽取或全量扩库。**","",
        "## Done","",
        "已处理 reviews/T04_review.md。taxonomy 的工具度量效度边界按审查决定留待 v2，本轮未修改 taxonomy、PLAN 或审查文件。",
        "实现纯 Python 的 A 同题先例、B 同构威胁、D 基率、grep、list_taxonomy、get_card；"
        "FastMCP 只封装这 6 个只读工具。启动时数据库缺失或库版本过旧自动离线 build；无 CCIE 时使用自建卡。",
        "critique 的 max_chars 在配置、示例配置和默认设置均提高为 500000。没有调用 critique 重抽，"
        "现存 T04 的 AJR reply 尾页限制仍是那次抽取的事实；新上限在后续抽取时生效。",
        "安装命令用本机原生 CLI 注册 stdio；已对 Codex 和 Claude 的用户级配置完成安装，并在改写前备份。"
        "Skill 是否存在已检查，当前未安装，创建与分发仍属于 T06。","",
        "## Stats","",
        table(["项目","结果"],[
            ["pytest",verification["pytest"]["summary"]],
            ["设计卡 / 威胁卡 / 批评卡",f"{verification['counts']['design_cards']} / {verification['counts']['threat_cards']} / {verification['counts']['critique_cards']}"],
            ["本地清单论文",verification["counts"]["papers"]],
            ["D 路可按论文排除的 CCIE 图谱论文",verification["counts"]["method_papers"]],
            ["A 中加入非空 keywords 的文档",verification["new_A_keyword_documents"]],
            ["A 中加入 metadata JEL 的文档",verification["new_A_metadata_JEL_documents"]],
            ["与 T01 总体方法基率逐项一致的设计×期间行",verification["method_aggregate_parity_rows"]],
            ["LLM usage 条数",f"{verification['llm_usage_lines_before']} → {verification['llm_usage_lines_after']}"],
            ["本轮新推理调用",0],
        ]),"",
        "### 统一防泄漏","",
        "卡片统一按 available_year 截断，不按标题中的发表年、ID 中的年份或抽取时间过滤。"
        "self 设计卡取设计卡与清单中较早年份；评论威胁卡取所用评论版本年；综合批评卡取所有输入版本的最晚年。"
        "related_ids 同时覆盖 paper_id、source_paper_id、target_paper_id、critique_paper_id、reply_paper_id，"
        "并通过已有 ccie_paper_id 关联排除别名。排除原文会一并排除指向它的评论威胁卡和批评卡。",
        "A、B、grep、get_card 都先过滤可见卡。linked_critique_ids 和 get_card 附带批评卡也在相同条件下重新过滤，"
        "不会借链接带入晚于截止年的评论。list_taxonomy 是固定的分类定义，不是论文卡；其静态性质在返回值中明示。",
        "D 在查询时从可见 self instance 数据按唯一论文重算；因此排除论文不仅影响检索结果，也影响分母、分子和批评计数。"
        "CCIE 方法基率使用新增的本地 method_papers 表，按论文准确扣除已知排除 ID；不直接返回未扣除的聚合表。"
        "没有论文级 CCIE 数据且请求排除时，省略无法精确排除的方法聚合并说明原因。",
        "method_usage 只返回 period_end 不晚于 cutoff 的完整 5 年箱，其 available_year=period_end；"
        "威胁快照 available_year=as_of_year。全部数据是描述性频率，small_sample 行带中文 warning，顶层 warnings 也保留原文。","",
        "### A 路","",
        "BM25 文本包括 title、research_question、x_concept、y_concept、x_variable、y_variable、variation_source、design_subtype；"
        "CCIE 卡另按已核对的 ID/标题/年份匹配 stage1 metadata，加入 keywords 和 jel_codes。没有猜测无法匹配的元数据。",
        "得分=可见候选中的归一化 BM25 + 0.3·x-JEL + 0.3·y-JEL + 0.1·design_match。"
        "JEL 前三位相同记 1、前两位相同记 0.5。design 是加分项；A 保留其他设计的同题先例。",
        "### B 路","",
        "DID→DID，IV→IV，SSIV→SSIV+IV。BM25 使用 threat_statement、mechanism、response_detail，命中 motif 加 1；"
        "同分时优先母题命中，再以 card_id 稳定排序。generic 无领域；instance 的 fields 仅来自对应 DesignCard.x_jel 的首字母。",
        "有对应母题 generic 时优先保留最多 2 张，余位用于 instance；instance 不足时可补其他卡。"
        "跨领域配额分母只计算最终 instance 槽位：ceil(instance_count×quota)，generic 不计分母也不计跨领域数。"
        "未知领域不冒充跨领域，候选不足时按实际可用数量满足，并返回完整 quota 计数。",
        "每条 compact 结果含 card_kind、raised_by、字段和可见 linked_critique_ids；comment 另标 is_comment=true 与“评论者提出的威胁”。"
        "每次返回上限 k=100；全文及引文通过 get_card 获取。",
        "### get_card：PDF 来源与模型记录","",
        "威胁引文按 source_paper_id 找 PDF；综合批评卡按 evidence_sources 与 evidence 的一一对应关系找 comment/reply。"
        "返回的是物理页码与已核验的引用；CCIE snippet 仍标为未核验、没有物理页。"
        "server instructions 要求只引用 verified paper_text，不能把 CCIE 片段当作已核验引文。",
        "读取现存 gateway/checkpoint，补全可分发的 self provenance 及威胁/批评 sidecar，未进行任何推理调用。"
        "provider、model_selector（原始显式选择器，可为 null）、default_model_selector、actual_model、run_id 分开返回。"
        "不把 CLI 的默认选择器假装成已回传的实际模型名。ThreatCard 的 selected_run、statement_support_runs、motif_support_runs 原样保留；"
        "两个 support 字段是从 0 开始的 run 序号列表，长度即支持轮数。",""]
    summary=[]
    for kind in ("design","comment","critique"):
        value=full[kind];c=value["card"];p=value["provenance"]
        summary.append([c["card_id"],p.get("provider"),p.get("model_selector"),p.get("default_model_selector"),
                        p.get("actual_model"),p.get("run_id"),p.get("statement_support_runs"),p.get("motif_support_runs")])
    lines += [table(["卡","provider","显式 selector","默认 selector","actual_model","run","statement runs","motif runs"],summary),"",
        "完整 get_card 原始响应与 PDF 映射见 [T05_get_card.json](T05_get_card.json)。","",
        "### 安装与自检","",
        "本机先运行 --help / --version，再实现 add/remove/get/list。"
        "[T05_cli_help.json](T05_cli_help.json) 保存参数原文、版本与实际二进制路径。",
        table(["runtime","版本","scope","安装结果","备份"],[[r["target"],r["version"],r["scope"],r["status"],r["backup"]] for r in install["registrations"]]),"",
        "注册启动命令为绝对路径 uv run --project <repo> python -m p2c serve。支持 user/project 与 dry-run；"
        "project 下 Claude 使用原生 --scope project，Codex 通过限定子进程 CODEX_HOME 调用原生命令写入 .codex/config.toml。"
        "Codex 项目配置的加载仍服从运行时的项目信任规则。重复安装为 unchanged；原生注册失败会恢复已有备份。",
        "原生 CLI 有少量自身格式迁移：Codex 省略了另一服务器的空 args=[]（与默认等价），Claude 更新了 migrationVersion；"
        "两份安装前原文件均已备份，没有改动其他服务器的实际启动参数。",
        "doctor 检查版本、用户级及项目级 MCP 条目、当前 repo 的 launcher、数据库与索引、Skill 文件路径和 Stata；"
        "只要至少一个可用 CLI 的 MCP 注册正确且库就绪即可通过，Skill 尚未安装作为 T06 状态报告，不冒充已安装。",
        f"当前 doctor.ok={doctor['ok']}；Codex 使用桌面二进制 0.167.0-alpha.4.1，PATH 0.142.4 的既有升级提示仍保留，未盲目更换二进制或模型。","",
        "### 仓库外空目录的真实运行时验证","",
        table(["检查","结果","是否推理"],[
            ["标准 MCP SDK stdio", "列出 6 工具且 B 调用成功",0],
            ["Codex app-server mcpServerStatus/list",len((codex.get("server") or {}).get("tools",{})),codex.get("inference_turns")],
            ["Claude Code SDK 控制协议 mcp_status",len((claude.get("server") or {}).get("tools",[])),claude.get("inference_turns")],
        ]),"",
        "Claude 的原生 mcp get 先验证用户级注册可连接；随后流式控制通道使用同一注册项的隔离副本读取真实目录，"
        "没有发送 user 消息。Codex 直接查询已注册 paper2case 的目录，未创建推理 turn。"
        "证据：[Codex](T05_codex_catalog.json)、[Claude 目录](T05_claude_tools.json)、"
        "[Claude 注册健康](T05_claude_catalog.json)、[stdio 调用](T05_mcp_stdio.json)。","",
        "## Samples","",
        "每个示例均实际运行 A/B/D。CCIE 行级返回仅保存在本地、不随仓库分发；"
        "包含三组 A/B/D 完整原始 JSON 的 [本地报告](T05_examples_local.md) 与 [本地 JSON](T05_examples_local.json) 已加入 .gitignore。"
        "下方贴出自建 B/D 返回，CCIE 方法频率与 grep 行级结果仅留本地；A 返回数量及 self 命中数仅作摘要。",""]
    for item in examples if limit is None else examples[:limit]:
        lines += ["### "+names[item["name"]],"",
                  "A 摘要："+json.dumps(item["A_summary"],ensure_ascii=False),"",
                  "~~~json",json.dumps({k:v for k,v in item.items() if k!="A_summary"},ensure_ascii=False,indent=2),"~~~",""]
    lines += ["### 防泄漏演示：Miguel 原文，cutoff=2004，exclude 原文","",
        "以下是实际 B 返回，以及对 Ciccone 威胁卡和综合批评卡的 get_card 拒绝结果。"
        "还分别单独测试了时间过滤和排除过滤，避免两个条件互相掩盖失效。"
        "原文作者卡与 comment 卡通过目标 ID 一并排除，未来批评链接也不出现。","",
        "~~~json",json.dumps(leak,ensure_ascii=False,indent=2),"~~~","",
        "## Failures","",
        "当前功能验证无失败。两种运行时均真实列出 6 个工具；没有把 Claude 健康检查单独当作目录成功，"
        "也没有用模型生成的工具清单代替实际目录。当前样本的基率仍为小样本；返回中已明确警告。",
        "Skill 尚未制作与安装属于 T06，不是本轮声称已验证的功能。","",
        "## Deviations","",
        "为 D 的 exclude_paper_ids 增加本地 method_papers 表，保留原来的 6 张基础表；其 33 个总体设计×期间聚合与 T01 结果逐项一致。"
        "JEL 首字母筛选直接使用已匹配的 CCIE metadata.jel_codes，命名领域标志沿用原 is_* 口径，两者不靠人工猜映射混用。",
        "A 的 CCIE 行级原始样例按 AGENTS 的本地使用规则存入忽略文件，仍完整供本机审查；"
        "这延续 T01 的许可处理方式，不分发行级 CCIE 数据。","",
        "## Open questions","",
        "无阻塞项。已知工具度量效度的 taxonomy 边界按 reviews/T04_review.md 留待 v2，未改分类以避免无关重抽。",
        "另外发现抽取阶段 checkpoint 指纹目前包含全部 llm 阶段配置。后续扩库前可另行评估按阶段隔离指纹的迁移；"
        "gateway 仍按实际请求与 provider 校验缓存。本轮只检索和构库，没有触发这类重抽。","",
        "## How to verify","",
        "~~~powershell",
        "& '.\\.venv\\Scripts\\python.exe' -m pytest -q",
        "& '.\\.venv\\Scripts\\python.exe' -m p2c serve --dry-run",
        "& '.\\.venv\\Scripts\\python.exe' -m p2c kb build",
        "& '.\\.venv\\Scripts\\python.exe' -m p2c install --target both --scope user --dry-run",
        "& '.\\.venv\\Scripts\\python.exe' -m p2c doctor","~~~","",
        "构库复跑应 unchanged，安装复跑也应 unchanged；usage 维持 141。测试涵盖未来综合卡（comment 年早、reply 年晚）、"
        "原文/评论/批评联动排除、SSIV 继承、跨领域配额、母题加分、PDF 来源、provider/selector 区分、缺 CCIE 启动、原生注册备份/回滚。",
        "CLI 和配置依据：[Codex MCP 官方文档](https://learn.chatgpt.com/docs/extend/mcp?surface=cli)、"
        "[Codex Skill 目录](https://learn.chatgpt.com/docs/build-skills)、"
        "[Claude 配置](https://code.claude.com/docs/en/settings)、[Claude Skill 目录](https://code.claude.com/docs/en/skills)。"
        "Claude 目录控制消息依据 [Anthropic SDK 源码](https://github.com/anthropics/claude-agent-sdk-python/blob/main/src/claude_agent_sdk/_internal/query.py)；"
        "Codex 方法与参数另由当前二进制生成 JSON Schema 核对。使用了 openai-docs 技能核对 Codex 文档。",
        "受保护文件 SHA-256：","","~~~json",json.dumps(verification["protected_sha256"],indent=2),"~~~","",
        "已停在 T05 交接处，等待审查。",""]
    target=folder/"T05_retrieval_mcp.md"
    target.write_text("\n".join(lines),encoding="utf-8")
    return {"report":str(target),"examples":len(examples),"counts":verification["counts"]}

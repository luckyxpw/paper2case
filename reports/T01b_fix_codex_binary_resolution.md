# T01b-fix Codex 二进制诊断与查找顺序修复

执行日期：2026-11-07。核对的项目根目录：`.`。

## Done

- [x] 对比 PATH 与桌面版实际原生二进制的路径、版本和本机帮助。
- [x] 在分别新建、初始为空的临时目录执行用户指定的最小命令，模型始终为 `gpt-6.1-sol`。
- [x] PATH 版失败、桌面版成功；按该证据修复查找顺序：`llm.codex_bin` → 桌面版自带二进制 → PATH。明确配置但不存在的路径报错，不静默回退。
- [x] `llm.codex_bin` 默认 null；相对路径按项目根目录解析。Windows 桌面版从 `%LOCALAPPDATA%\OpenAI\Codex\bin\codex.exe` 与 `bin\*\codex.exe` 中发现实际存在的二进制，按文件修改时间取最新；不硬编码用户名、运行时哈希或模型名。
- [x] 新增 `python -m p2c llm doctor`，仅探测本地版本并显示来源、选中路径和升级建议，支持 `--limit`、`--dry-run`。这是 LLM 二进制诊断；T05 的 MCP doctor 尚未实施。
- [x] 保留用户配置的模型选择，不再因模型目录未收录而自动替换模型；未配置模型时才读取账号目录默认项。本次没有尝试其他模型。
- [x] 保留原有完整隔离参数，用桌面版完成真实 DesignExtraction 冒烟；重复执行命中缓存，未新增 usage 事件。
- [x] pytest：**174 passed in 9.48s**。新增测试覆盖查找优先级、无效配置拒绝回退、桌面运行时发现、PATH 后备、旧版提示、配置路径解析、参数传递与保留模型选择。

## Stats

| 检查 | PATH/npm | 桌面版 |
|---|---|---|
| CLI 版本 | 0.142.4 | 0.167.0-alpha.3.2 |
| 最小命令退出码 | 1 | 0 |
| 最小命令 stdout | 空 | `OK` |
| 模型 | gpt-6.1-sol | gpt-6.1-sol |
| 诊断结果 | model_not_found | 成功 |

两次最小请求和完整冒烟均经 `src/p2c/llm.py` 进入、记录 usage；最小命令通过注入诊断 provider 保持原始 argv，响应 `OK` 仅包装为结构化字段供中央校验。原始 stdout/stderr 和 argv 另存于诊断报告，可能包含凭据的整行过滤后才写入。没有读取或记录认证文件内容。

| 完整 Codex 冒烟 | 结果 |
|---|---|
| 输入 | 同 T01b 的两页、788 词虚构 DID 文本 |
| DesignExtraction / 页码与证据原文 | Pydantic 校验通过；原文精确匹配和空白规范化匹配均通过 |
| 工具事件 | tools_used=false；仅 agent_message |
| 首次完整冒烟 | 成功，cache_hit=false |
| 缓存复测 | 成功，cache_hit=true；新增模型请求与 usage 事件均为 0 |
| input / output tokens | 12829 / 1072 |
| cache_read / cache_creation tokens | 0 / null（后者未报告） |
| 模型记录 | 请求选择器为 gpt-6.1-sol；JSONL 未返回实际模型名，actual_model 保持 null，不把选择器冒充服务端报告 |
| 缓存 hash | ae932eca9dbe9d123671df4d31a6af500dd5ee53fe4d962fccfdf335a0268208 |

最小命令的 stderr 仅报告总 token，无法可靠拆分 input/output，中央 usage 中对应字段保留 null；不估算订阅费用。Claude 沿用 T01b 已通过的结果，本次没有新增 Claude 请求。

## Samples

### 实际路径与最小对照

PATH 入口为 `${APPDATA}\npm\codex.CMD`；安全解析 npm wrapper 后实际执行：

```text
${APPDATA}\npm\node_modules\@openai\codex\node_modules\@openai\codex-win32-x64\vendor\x86_64-pc-windows-msvc\bin\codex.exe
```

桌面进程实际使用、并经 `--version` 确认的二进制：

```text
${LOCALAPPDATA}\OpenAI\Codex\bin\f71a721e0e6193a9\codex.exe
```

桌面程序所在 Appx 包为 `OpenAI.Codex_26.1103.4239.0_x64__2p2nqsd0c76g0`；运行时二进制从其本地缓存目录发现，不把 VS Code 扩展中的 Codex 当作桌面版。

分别以两个原生 exe 执行相同 argv，cwd 分别为新建空临时目录：

```text
<binary> exec --skip-git-repo-check -m gpt-6.1-sol "Reply with OK"
```

PATH 版最终错误（最小对照中未使用 --ignore-user-config 或 features 关闭项）：

```json
{"type":"invalid_request_error","message":"The 'gpt-6.1-sol' model is not supported when using Codex with a ChatGPT account.","code":"model_not_found"}
```

桌面版 stdout：

```text
OK
```

完整记录：[T01b_fix_codex_diagnostics.json](T01b_fix_codex_diagnostics.json)。旧版同时出现模型缓存结构缺字段、unknown model 等告警；新版最小命令虽有模型目录刷新超时告警，生成仍成功。

### 完整隔离参数与 doctor

完整冒烟仍使用 `exec --ignore-user-config --ignore-rules --strict-config --ephemeral --skip-git-repo-check --sandbox read-only --json --color never --output-last-message <answer.json> --output-schema <schema.json> --model gpt-6.1-sol -`。输入从 stdin 传入；cwd 为空目录，schema 与答案位于旁侧临时 IO 目录。配置覆盖仍为：

```text
approval_policy="never"
project_doc_max_bytes=0
web_search="disabled"
mcp_servers={}
skills.include_instructions=false
skills.bundled.enabled=false
developer_instructions=<本次抽取 system 的 TOML 字符串>
```

仍逐项 `--disable`：shell_tool、shell_snapshot、apps、plugins、hooks、multi_agent、browser_use、computer_use、image_generation、memories、skill_mcp_dependency_install。继承环境中的 OPENAI_API_KEY / ANTHROPIC_API_KEY 被移除；复用原有 CLI 登录。

doctor 选中桌面版并输出：

> PATH 上的 codex 过旧，建议 npm i -g @openai/codex@latest

未自动升级全局 npm 包。原始诊断见 [T01b_fix_codex_doctor.json](T01b_fix_codex_doctor.json)，新版完整帮助见 [T01b_fix_codex_help.md](T01b_fix_codex_help.md)。参数依据为实际 `--help`；[OpenAI 官方故障排查](https://learn.chatgpt.com/docs/reference/troubleshooting) 也提示桌面内置 CLI 与 PATH 上 CLI 的版本可能不同。

完整冒烟的原始 JSONL、校验后的对象、用量及首次成功状态见 [T01b_cli_smoke.json](T01b_cli_smoke.json)。本报告下方附同一份 Codex 原始输出和校验结果。旧 Codex 失败记录保留为 [T01b_fix_codex_previous_failures.json](T01b_fix_codex_previous_failures.json)，已标为历史。

## Failures

1. 旧版 CLI 返回 model_not_found；同模型、同最小命令在桌面新版成功，完整隔离参数也成功。本次证据将问题定位到所用二进制的版本/兼容性，撤回此前“需要更换账号或模型才能验证”的推断；未进一步断言旧版内部哪一处协议实现导致该错误。
2. 桌面版最小命令成功，所以不进入用户规定的“两者都失败”参数排除分支。完整冒烟保留 --ignore-user-config 和所有 feature 关闭项并成功，也没有为取得成功而削弱隔离。

## Deviations

- 没有新增依赖、安装另一个 CLI 或修改全局认证/模型配置。模型名只出现在诊断记录和本报告，生产代码无模型硬编码。
- 桌面版自动发现针对本机已核实的 Windows 安装布局；其他平台或布局可用 llm.codex_bin 显式指定，或回退 PATH。不声称已验证其他平台的桌面发现。
- T01b 中 CLI 不传 temperature、无法强制 stages.max_tokens 的限制继续适用，与本次二进制修复无关。

## Open questions

本次无待人类决定的问题。Codex 冒烟的“待验证”已解除；未进入 T02 或真实论文 pilot。

## How to verify

```powershell
Set-Location -LiteralPath '.'
$env:PYTHONIOENCODING='utf-8'
& '.\.venv\Scripts\python.exe' -m p2c llm doctor --dry-run
& '.\.venv\Scripts\python.exe' -m p2c llm smoke --provider codex_cli --limit 1 --dry-run
& '.\.venv\Scripts\python.exe' -m p2c llm smoke --provider codex_cli --limit 1
& '.\.venv\Scripts\python.exe' -m pytest -q
```

本机 llm.model 为空，CLI 用户配置仅 model 字段为 gpt-6.1-sol，因此以上冒烟保留该选择并命中已有缓存。在其他环境重现时，可在项目 llm.model 中明确填写获准的模型，或用 llm.codex_bin 指定二进制；不需要更改系统 PATH。

受保护文件未变，SHA-256：

```text
docs/PLAN_v1.md e2d23c941db97d53110769b27de545267f8ae80077ab959add724a480f409240
specs/threat_taxonomy_v1.yaml 3db04ae990cfddaa90ebd9eef115bc0164a2333670db190430f0727555123f8a
```

## Codex raw stdout

```jsonl
{"type":"thread.started","thread_id":"01a1b5fb-6221-7281-a2ad-989325260d6a"}
{"type":"turn.started"}
{"type":"item.completed","item":{"id":"item_0","type":"agent_message","text":"{\n  \"title\": \"A Fictional Payroll Credit and Employment in Imaginary Towns\",\n  \"authors\": [\"Ada Example\", \"Lin Sample\"],\n  \"year\": 2024,\n  \"venue\": \"Synthetic Methods Working Notes\",\n  \"doi\": null,\n  \"research_question\": \"Does the fictional payroll tax credit increase employment in small manufacturing establishments?\",\n  \"x_concept\": \"A reduction in employers' payroll tax costs\",\n  \"y_concept\": \"Employment\",\n  \"x_variable\": \"Interaction between a treated town indicator and an indicator for years from 2018 onward\",\n  \"y_variable\": \"Number of full-time-equivalent employees at each establishment\",\n  \"x_jel\": [\"H20\"],\n  \"y_jel\": [\"J21\"],\n  \"unit_of_analysis\": \"Establishment\",\n  \"sample_scope\": \"Fictional balanced panel of 400 establishments in four imaginary towns over 2015–2020, with no entry or exit. Cedar and Maple are treated; Birch and Elm are controls. The principal comparison averages 2015–2017 as pre-policy and 2018–2020 as post-policy.\",\n  \"design\": \"DID\",\n  \"design_subtype\": \"Canonical two-group, two-period difference-in-differences with a common treatment date and no staggered adoption\",\n  \"variation_source\": \"Eligibility under a preannounced administrative boundary rule interacted with the common January 1, 2018 implementation date.\",\n  \"main_spec\": \"employment_it = alpha_i + lambda_t + beta * (treated_i * post_t) + error_it. Establishment and calendar-year fixed effects; standard errors clustered by town. The paper states that four towns are too few clusters for conventional asymptotic inference.\",\n  \"key_result\": \"This fictional software fixture states a fabricated positive coefficient of two additional full-time-equivalent employees per establishment after the credit, relative to the control change. This is an invented test-input statement, not scientific evidence or a credible estimate of an actual causal effect.\",\n  \"evidence\": [\n    {\n      \"quote\": \"Title: A Fictional Payroll Credit and Employment in Imaginary Towns\\nAuthors: Ada Example; Lin Sample\\nYear: 2024\\nVenue: Synthetic Methods Working Notes\\nDOI: not assigned\",\n      \"page\": 1,\n      \"verified\": false,\n      \"origin\": \"paper_text\"\n    },\n    {\n      \"quote\": \"The research question is whether the\\ncredit increases employment in small manufacturing establishments. The treatment\\nconcept is a reduction in employers' payroll tax costs; the outcome concept is\\nemployment. The measured treatment variable is the interaction between a treated\\ntown indicator and an indicator for years from 2018 onward. The outcome variable\\nis the number of full-time-equivalent employees at each establishment.\",\n      \"page\": 1,\n      \"verified\": false,\n      \"origin\": \"paper_text\"\n    },\n    {\n      \"quote\": \"This is\\na canonical two-group, two-period difference-in-differences design. There is one\\ncommon treatment date and no staggered adoption.\",\n      \"page\": 1,\n      \"verified\": false,\n      \"origin\": \"paper_text\"\n    },\n    {\n      \"quote\": \"The tax\\ncredit begins on January 1, 2018. A balanced establishment panel covers 2015 to\\n2020. For the principal comparison we average 2015-2017 as the pre-policy period\\nand 2018-2020 as the post-policy period. The unit of analysis is an establishment.\\nThe synthetic panel includes 400 establishments in four towns, with observations\\nfor each establishment in each of the six calendar years.\",\n      \"page\": 1,\n      \"verified\": false,\n      \"origin\": \"paper_text\"\n    },\n    {\n      \"quote\": \"JEL classifications: H20 for the treatment, J21 for the outcome.\",\n      \"page\": 1,\n      \"verified\": false,\n      \"origin\": \"paper_text\"\n    },\n    {\n      \"quote\": \"employment_it = alpha_i + lambda_t + beta * (treated_i * post_t) + error_it.\\nIt includes establishment fixed effects and calendar-year fixed effects. We\\nreport standard errors clustered by town.\",\n      \"page\": 2,\n      \"verified\": false,\n      \"origin\": \"paper_text\"\n    },\n    {\n      \"quote\": \"The identifying variation is the policy eligibility boundary interacted with\\nthe common 2018 implementation date.\",\n      \"page\": 2,\n      \"verified\": false,\n      \"origin\": \"paper_text\"\n    },\n    {\n      \"quote\": \"The fictional main coefficient is positive: two additional full-time-equivalent\\nemployees per establishment after the payroll credit, relative to the control\\nchange. This number is fabricated solely to test extraction of a stated direction\\nand magnitude. The paper makes no claim that two employees is a credible estimate\\nof any actual causal effect, and no extraction result should present it as one.\",\n      \"page\": 2,\n      \"verified\": false,\n      \"origin\": \"paper_text\"\n    }\n  ]\n}"}}
{"type":"turn.completed","usage":{"input_tokens":12829,"cached_input_tokens":0,"cache_write_input_tokens":0,"output_tokens":1072,"reasoning_output_tokens":0}}
```

## Codex validated DesignExtraction

```json
{
  "title": "A Fictional Payroll Credit and Employment in Imaginary Towns",
  "authors": [
    "Ada Example",
    "Lin Sample"
  ],
  "year": 2024,
  "venue": "Synthetic Methods Working Notes",
  "doi": null,
  "research_question": "Does the fictional payroll tax credit increase employment in small manufacturing establishments?",
  "x_concept": "A reduction in employers' payroll tax costs",
  "y_concept": "Employment",
  "x_variable": "Interaction between a treated town indicator and an indicator for years from 2018 onward",
  "y_variable": "Number of full-time-equivalent employees at each establishment",
  "x_jel": [
    "H20"
  ],
  "y_jel": [
    "J21"
  ],
  "unit_of_analysis": "Establishment",
  "sample_scope": "Fictional balanced panel of 400 establishments in four imaginary towns over 2015–2020, with no entry or exit. Cedar and Maple are treated; Birch and Elm are controls. The principal comparison averages 2015–2017 as pre-policy and 2018–2020 as post-policy.",
  "design": "DID",
  "design_subtype": "Canonical two-group, two-period difference-in-differences with a common treatment date and no staggered adoption",
  "variation_source": "Eligibility under a preannounced administrative boundary rule interacted with the common January 1, 2018 implementation date.",
  "main_spec": "employment_it = alpha_i + lambda_t + beta * (treated_i * post_t) + error_it. Establishment and calendar-year fixed effects; standard errors clustered by town. The paper states that four towns are too few clusters for conventional asymptotic inference.",
  "key_result": "This fictional software fixture states a fabricated positive coefficient of two additional full-time-equivalent employees per establishment after the credit, relative to the control change. This is an invented test-input statement, not scientific evidence or a credible estimate of an actual causal effect.",
  "evidence": [
    {
      "quote": "Title: A Fictional Payroll Credit and Employment in Imaginary Towns\nAuthors: Ada Example; Lin Sample\nYear: 2024\nVenue: Synthetic Methods Working Notes\nDOI: not assigned",
      "page": 1,
      "verified": false,
      "origin": "paper_text"
    },
    {
      "quote": "The research question is whether the\ncredit increases employment in small manufacturing establishments. The treatment\nconcept is a reduction in employers' payroll tax costs; the outcome concept is\nemployment. The measured treatment variable is the interaction between a treated\ntown indicator and an indicator for years from 2018 onward. The outcome variable\nis the number of full-time-equivalent employees at each establishment.",
      "page": 1,
      "verified": false,
      "origin": "paper_text"
    },
    {
      "quote": "This is\na canonical two-group, two-period difference-in-differences design. There is one\ncommon treatment date and no staggered adoption.",
      "page": 1,
      "verified": false,
      "origin": "paper_text"
    },
    {
      "quote": "The tax\ncredit begins on January 1, 2018. A balanced establishment panel covers 2015 to\n2020. For the principal comparison we average 2015-2017 as the pre-policy period\nand 2018-2020 as the post-policy period. The unit of analysis is an establishment.\nThe synthetic panel includes 400 establishments in four towns, with observations\nfor each establishment in each of the six calendar years.",
      "page": 1,
      "verified": false,
      "origin": "paper_text"
    },
    {
      "quote": "JEL classifications: H20 for the treatment, J21 for the outcome.",
      "page": 1,
      "verified": false,
      "origin": "paper_text"
    },
    {
      "quote": "employment_it = alpha_i + lambda_t + beta * (treated_i * post_t) + error_it.\nIt includes establishment fixed effects and calendar-year fixed effects. We\nreport standard errors clustered by town.",
      "page": 2,
      "verified": false,
      "origin": "paper_text"
    },
    {
      "quote": "The identifying variation is the policy eligibility boundary interacted with\nthe common 2018 implementation date.",
      "page": 2,
      "verified": false,
      "origin": "paper_text"
    },
    {
      "quote": "The fictional main coefficient is positive: two additional full-time-equivalent\nemployees per establishment after the payroll credit, relative to the control\nchange. This number is fabricated solely to test extraction of a stated direction\nand magnitude. The paper makes no claim that two employees is a credible estimate\nof any actual causal effect, and no extraction result should present it as one.",
      "page": 2,
      "verified": false,
      "origin": "paper_text"
    }
  ]
}
```

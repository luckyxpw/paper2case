# T18 DeepSeek 可选抽取后端

已接入可选的 `deepseek` provider，使用 strict function calling、原有网关重试与本地 Pydantic 校验；默认仍是 auto，model 默认留空。完整测试 **623 passed**。真实冒烟因执行环境没有 DEEPSEEK_API_KEY 而跳过；两条查询端配置仅写文档，均未实测。本轮没有发布或推送。

## Done

- 已处理 reviews/T17_final_review.md、reviews/T18_pre_review.md。审查方的两份审查文件、STATUS、PLAN 先单独提交 `441fbe8`，信息为 `docs: T17 final review, T18 pre-review`。未执行 T17 留给下次发布处理的占位文件待办。
- `LLMConfig.provider` 加入 deepseek；新增带注释的 `base_url` 默认 beta 端点、`thinking` 默认 false。主动配置和示例配置保持一致；模型名仍由配置提供，源码中没有默认模型名，没有改变 auto 检测顺序。
- key 只从 DEEPSEEK_API_KEY 获取，缺失时提示变量名；没有回退读取其他 provider 的 key，没有读文件获取 key。OpenAI SDK 的内部重试关闭，沿用配置的超时。
- Chat Completions 只定义一个 function，名称为 schema_name，strict=true，tool_choice 强制指定该函数；只从 function.arguments 解析输出。无函数、空白参数、异常 finish_reason、错函数或多调用都作为 provider error 进入已有网关重试与用量记录；Pydantic 校验失败同样最多重试两次。429 复用原网关的两次退避与三次尝试上限，没有另建重试路径。
- DeepSeek 专用 schema 转换只在原 structured_schema 之后运行，内联本地 $ref、移除 $defs，拒绝递归、外部或无法解析的引用；保留枚举和描述，每个 object 都关闭额外属性并要求全部字段。长度/数量限制写入描述，本地原始模型仍执行这些约束。
- request_meta 仅在 deepseek 下增加 base_url 和 thinking。sha256(model + effective system + user + canonical schema) 公式没有改；原 API 的缓存命名空间没有受新增配置字段影响。
- usage 读取 prompt_tokens、completion_tokens、prompt_cache_hit_tokens，缺少缓存命中字段时记 0；如有 completion_tokens_details.reasoning_tokens，也写入 usage 和缓存的用量记录，不重复加到 output_tokens。旧 provider 的用量结构没有增加无关字段。
- `p2c doctor` 新增 deepseek 项，只有 key_present 与 selected 两个布尔值，不显示 key 或片段、不构造 API client、不发 DeepSeek 请求，不参与整体 ok/退出码。
- README 和 docs/USAGE 增加使用 DeepSeek：PowerShell setx 后重开终端、可选模型、strict 配置、价格量级、Claude Code 环境变量和 Codex 自定义 provider。查询端都标注“未实测”，提醒质量取决于工具调用和 Skill 遵循能力；保留已有 MCP 注册，key 不写 TOML。

## Stats

| 项目 | 结果 |
|---|---|
| 针对性测试 | 92 passed，32.433 秒 |
| 完整 pytest | 623 passed，0 failed、0 errors、0 skipped；182.464 秒 |
| 新增测试 | 37 个，其中 test_deepseek.py 32 个、doctor 4 个、配置 1 个 |
| 真实 schema | DesignExtraction、ThreatExtraction、CritiqueExtraction 全部通过转换检查 |
| 旧传输 schema 回归 | 两种 API × 三个真实 schema，6 个逐字节哈希断言 |
| 缓存验证 | thinking/base_url 分别隔离；旧 API 变更这两个字段仍命中旧请求 |
| 真实 LLM 调用 / token / 费用 | 0 / 0 / $0；mock 用量不计为真实使用 |
| 真实调用日志 | 仍为 408 行，SHA-256 不变 |
| 受保护文件 | 44 个哈希未变，包含 KB、taxonomy/schema、Skill、检索、依赖和审查方文档 |
| 默认配置 | auto、model 空、thinking=false |
| 真实冒烟 | 跳过；环境没有 key |
| 查询端 e2e | 两端均未执行；没有启动 Claude e2e |
| 发布 | 未创建新版本、未打标签、未推送 |

新报告的路径检查为 4 passed；本轮缓存和报告的哨兵假 key 扫描为 0 命中，报告隐私检查通过，README 的 TOML 与两份文档的 YAML 示例均通过本地解析和配置校验。

旧 OpenAI 与 Anthropic 传输 schema 的相同字节对应以下 SHA-256；改动前的完整规范化 JSON 保存在本地 cache/T18/transport_schemas_before.json，改动后再次按字符串逐一比较一致：

| Schema | SHA-256 |
|---|---|
| DesignExtraction | `69d9263c216f36b8d0f3dbc4ed65e785ca86b28de751181bca6803f0a0d0aed5` |
| ThreatExtraction | `6c0796181247a1a84fc682bd7244b496d44fed30a7590a5ee161f3f4c0745352` |
| CritiqueExtraction | `c0ee3d45eb23fadf96ca42edb6bbb12ef3656230d315a1754a7935b9f5658a34` |

机器可读结果见 [T18_deepseek_checks.json](T18_deepseek_checks.json)。JUnit 为 cache/T18/targeted_pytest.xml、cache/T18/full_pytest.xml；这些本地记录不进入发布仓库。

## Samples

mock 成功请求携带单个 strict function，强制函数名与 response_model 一致，thinking 被显式关闭；响应从 arguments 进入 Pydantic。测试示例的一次响应记录 input=24、output=7、cache_read=8、reasoning=3，重复请求只读缓存，不追加调用或 usage。这些是合成测试数字。

空白参数先记失败及已有用量，再在同一 request_hash 下重试成功；非法 JSON、错误字段类型、违反最小长度均在本地失败并重试。连续 429 记录三次失败，退避 1 秒、2 秒后停止；异常中的哨兵假 key 未出现在缓存、usage 或临时报告里。

## Failures / 限制

1. **真实冒烟待用户设置 key 后执行**。执行环境只检查了变量是否存在，没有向用户索取 key，没有读取凭据文件；未执行两页文本的真实 DesignExtraction。因此没有服务端 schema 接受结果、真实 token 或质量结论，也没有把 mock 当成真实 API 实测。
2. 官方现行 Chat Completions 文档明确：thinking 模式不支持 required 或指定函数的 tool_choice，会返回 400。本任务要求强制指定唯一函数，因此实现对 thinking=true 在本地给出明确 ValueError，保留 false 默认与缓存隔离字段；没有悄悄改用 auto、json_object 或 Responses 抽取。依据 [Chat Completions 的 tool_choice 限制](https://api-docs.deepseek.com/api/create-chat-completion/)，访问日期 2026-11-26。
3. 查询端 Claude Code 和 Codex 接 DeepSeek 都只有文档方案，**未实测**。没有改客户端配置或查询端代码，不声称工具调用、MCP、Skill 遵循质量已验证。
4. 现有 corpus --provider 增量编排仍只接受 CLI；本轮 DeepSeek 接入既有 extract、threats、critique 的通用 LLM 网关，没有扩大 corpus 范围。

## Deviations

新增了上述 thinking=true 的本地拒绝，原因是实现前重新核对的官方文档与“强制指定函数”同时约束了可用模式。strict=false、自动选择工具、其他返回格式都没有作为回退。其余按预审执行；源码、测试和文档改动只在当前任务范围。

## Open questions

- 若后续确实需要 thinking=true，应由审查方明确是否调整强制函数要求，或等待上游支持该组合；当前交付只支持所要求的非 thinking strict 抽取。
- API key 设置后再安排真实小样本冒烟，核实 beta 服务端是否接受三类实际 schema 的可空字段等细节；本轮没有真实服务端保证。

## 官方依据（访问日期：2026-11-26）

- [DeepSeek strict 工具调用](https://api-docs.deepseek.com/guides/tool_calls/)：beta base_url、function.strict、object 的 required/additionalProperties 和不支持的长度/数量约束。文档现已出现 $def/$ref 示例；本轮仍按预审要求展开引用，保留本地校验。
- [DeepSeek thinking](https://api-docs.deepseek.com/guides/thinking_mode/)：OpenAI SDK 通过 extra_body.thinking.type=disabled 关闭 thinking；thinking 模式下 temperature 不生效。
- [DeepSeek Chat Completions](https://api-docs.deepseek.com/api/create-chat-completion/)：tool_choice 形式及 thinking 限制、tool_calls 正常结束原因、缓存与 reasoning token 字段。
- [DeepSeek 价格](https://api-docs.deepseek.com/quick_start/pricing/)：当前 Flash 为 V4.1-Flash、Pro 为 V4-Pro，按峰谷与缓存分别计价。README 与 USAGE 给出美元量级并注明日期；没有将价格或模型名写成代码默认值。
- [DeepSeek Claude Code 指南](https://api-docs.deepseek.com/quick_start/agent_integrations/claude_code/)：ANTHROPIC_BASE_URL、ANTHROPIC_AUTH_TOKEN、ANTHROPIC_MODEL 与默认模型映射变量。只写说明，没有实际启动该路径。
- [DeepSeek Codex 指南](https://api-docs.deepseek.com/quick_start/agent_integrations/codex/)与 [Codex 自定义 provider](https://developers.openai.com/codex/config-advanced/#custom-model-providers)：查询端使用 Responses 兼容端点。认证采用 Codex 官方 env_key，未采用把 token 写入配置文件的方式。
- 本机已核对 codex --help、codex --version，PATH 上版本为 0.142.4；--help 说明配置文件与 -c 覆盖方式，具体 model_providers/env_key/wire_api 键以官方文档补充。未改 Codex/Claude CLI 参数实现或本机配置。

## How to verify

在开发仓库根目录执行，不需要 API key；LLM 测试使用 fake client：

```powershell
.venv/Scripts/python.exe -X utf8 -m pytest -q tests/test_deepseek.py tests/test_llm.py tests/test_config.py tests/test_install.py
.venv/Scripts/python.exe -X utf8 -m pytest -q
```

复核默认配置仍为 auto、model 为空；检查 doctor 的 DeepSeek 项只有两个布尔值。真实 key 只通过环境变量提供，不应粘贴进报告或命令日志。本轮报告随功能提交为 `T18: deepseek provider`，然后停止，不推送。

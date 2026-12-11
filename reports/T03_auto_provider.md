# T03 auto 后端限流处理

## Done
T03 的批处理级 auto 选择现在会检查本地 usage 最近 15 分钟的明确 Claude CLIRateLimit。若之后没有 Claude 成功记录，且 Codex CLI 可探测、用户未明确指定 llm.model，则本批次使用 Codex。配置文件保持 auto，默认模型选择器沿用本机设置，不更换模型名。每个 provider 仍由 llm.py 执行结构化输出、校验、三次总尝试上限、独立缓存和用量记录。

逻辑 run 的 checkpoint 指纹基于请求配置，运行时 provider 的实际信息进入网关缓存键，因此已完成的 run 不因切换后端被重新调用。原生 CLI 账号与隔离方式保持既有实现。

## Stats
pytest 315 passed。首批 Claude 两个活动请求各三次失败，均为 CLIRateLimit，记录 token 为 0；其余 46 个请求被取消排队。随后 auto 探测到桌面版 Codex CLI 0.167.0-alpha.4.1，保留账号默认 gpt-6.1-sol 选择器；前两次完整论文抽取已成功，无工具调用。

## Samples
单测验证近期明确限流才回退、有更新的 Claude 成功记录则不回退、显式模型选择器不被自动改投后端。完整 pilot 结果另见 T03_pilot.md。

## Failures
Claude 当前订阅额度拒绝请求。原有每次最多重试两次的规则已遵守；没有持续向它发送剩余请求。

## Deviations
PLAN 未细化 auto 的订阅限流可用性判断。本轮在用户已授权 auto 的范围内补充批处理选择，依据真实限流记录使用另一已安装后端；没有 API key 调用，也没有调整模型名。实际模型版本未由 Codex CLI 回传时，报告区分“选择器”和“服务端实际模型名”。

## Open questions
15 分钟是本地选择回看窗口，不代表服务端额度重置时间。后续可由审查决定是否推广到所有抽取阶段，当前只用于 T03 批处理。

## How to verify
运行 .venv/Scripts/python.exe -m pytest -q。探测依据为现有 probe_cli 调用本机 --version、--help、exec --help。官方 OpenAI documentation 已核对：
- [Non-interactive mode](https://learn.chatgpt.com/docs/non-interactive-mode)：exec 可复用本机认证，支持 output-schema。
- [Authentication](https://learn.chatgpt.com/docs/auth)：ChatGPT 登录提供订阅访问。

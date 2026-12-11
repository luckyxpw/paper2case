# T11-fix2：可用的镜像安装路线与流程图粗体层级

## Done

- 已处理 `reviews/T11_fix_review.md`。先以 `0e20d91`（`docs: T11-fix review`）单独提交该审查文件及审查方更新的 STATUS；未修改审查正文。任务范围以该文件为准。
- README 的网络说明改为两条路线：A 使用本机已有 Python 3.11，禁止自动下载解释器；B 导出带哈希的锁定依赖，创建新 venv，经清华镜像安装依赖，再用同一镜像安装 editable 项目及其 hatchling 构建后端。删除没有验证过的 Python 镜像占位地址及“设置后再删除 PyPI 镜像”的无效步骤。
- 2026-11-18 在 `cache/T11_fix2/clone` 创建临时本地 clone；使用独立、初始为空的 `cache/T11_fix2/mirror-cache`，没有复制已有 venv 或包缓存。复制待提交 README 后，逐条执行其 B 路线原文，真实联网从清华镜像安装成功。导出文件留在 clone 的忽略目录 `cache/`，`uv.lock` 安装前后及离线运行后 SHA-256 相同。
- 设置子进程 `UV_OFFLINE=1` 后，实际运行默认 `uv run --project <clone> python -m p2c doctor`、安装 dry-run，以及从 clone 的 `launcher()` 取得的原始 serve 命令。没有添加 `--no-sync`，也没有设置 `UV_NO_SYNC`；serve 完成 MCP 初始化、列出 10 个工具，同题检索返回 3 条。没有修改 `src/p2c/install.py`，未覆盖用户级注册。
- 流程图使用通用 `labelled_vertex()`：原卡片保留为空白方框和连线目标，标题、正文、文件名按字重分成独立原生文字单元。恢复四个阶段标题、准备方案标题、文件名行、仅审查分支标题和页脚第二行的粗体。
- 核对原有节点几何及连线关系未变；保留三色、原文字及字体回退。独立 `.drawio` 和嵌入 XML 的 SVG 均保留，两份 SVG 逐字节一致。亲自查看 MuPDF 与 draw.io 的最终 PNG：粗体、中文、①–⑤、文件名、箭头均清楚，无裁切或重叠。
- 补充两份 SVG 的粗体回归断言。按审查要求删除旧的三个 `T11_fix_*.png`，本流程只保留最终 MuPDF 和 draw.io 渲染各一张；其他论文图未改。

项目根目录为 **`.`**。交付包括 [README](../README.md)、[生成器](../docs/figures/generate_usage_flow.py)、[源文件](../figures/usage_flow.drawio)、[SVG](../figures/usage_flow.svg)、[MuPDF PNG](../figures/usage_flow_mupdf.png)、[draw.io PNG](../figures/usage_flow_drawio.png)、[图件核验](../figures/usage_flow_checks.json)及[安装实测记录](T11_fix2_smoke.json)。完整原始命令日志保留在忽略目录 `cache/T11_fix2/command_*.log`，不进 git。

## Stats

| 检查 | 结果 |
|---|---|
| 最终全套 pytest | **442 passed，74.40 秒（2026-11-20）** |
| 首次全套 / 超时项单独复跑 | 441 passed、1 Stata timeout / 1 passed（273.68 秒） |
| SVG 原生文字 / 粗体文字行 | 30 / 13 |
| `foreignObject`、`switch`、警告文字 | 均为 0 |
| 两份 SVG、原方框几何及连接关系 | 一致 / 未变 |
| SVG 尺寸 | 1136 × 1140 px |
| MCP 离线目录 / 同题检索 | 10 个工具 / 3 条结果 |
| 新 LLM 调用 | **0**；usage 保持 379 条，SHA-256 未变 |
| 已安装 Skill、PLAN、specs、lockfile、依赖定义、launcher | SHA-256 与任务前一致 |
| 用户配置 | 11-18 安装实测前后相同；11-20 复核见下文 |

临时 clone 中实际执行的命令如下；逐字参数、退出码与日志名另存于安装实测 JSON。

| 步骤 | 退出码 | 耗时（秒） |
|---|---:|---:|
| README：创建 cache | 0 | 9.12 |
| README：`uv export --frozen --no-emit-project` | 0 | 8.83 |
| README：`uv venv --python <已有解释器> --no-python-downloads` | 0 | 19.91 |
| README：镜像安装导出依赖，`--require-hashes` | 0 | 185.48 |
| README：镜像安装 `-e . --no-deps` | 0 | 147.41 |
| 离线默认 `uv run … doctor` | 1（正常诊断 JSON，见下文） | 177.03 |
| 离线默认 `uv run … install --target codex --dry-run` | 0 | 45.39 |
| 离线原始注册 serve 命令，stdio 初始化及实际检索 | 0 | 277.81 |

## Samples

实际启动参数为 `uv run --project <clone> python -m p2c serve`，与 `launcher()` 输出一致，从 clone 外的工作目录启动。工具列表包含三路检索及 Stata 工具；以 education → wages、IV 查询调用 `search_same_question`，返回 3 条，断言没有 MCP 错误。模块路径确认来自 clone。

SVG 的四个阶段标题均有显式 `font-weight="bold"`；`query_spec.json · retrieval.json · ledger.md`、`plan.json · data_request.md`、`report.md · results/ · logs/` 以及页脚第二行也保持粗体。

## Failures

- 上一轮的镜像段落没有实际走镜像，且去掉 HTML 时丢失了局部粗体。本轮通过真实网络安装和两种渲染复核修正，保留此次失败说明。
- 临时 clone 的 `doctor` 退出 1：用户注册仍指向主仓库，已安装 Skill 与源码不同，首次 serve 前也尚未构库；本机 Claude 版本探测及 Stata 版本检查另外出现超时。它已经正常进入 Paper2Case 并输出完整诊断 JSON，不是 uv 缺包或网络下载失败。没有通过改写用户注册把 clone 的检查变绿。
- 首次 doctor 观察窗 120 秒、首次 MCP 观察窗 180 秒不足；保留失败，延长本次测试包装器的观察时间后完成。没有修改产品超时配置，也没有使用跳过同步的参数。
- draw.io PNG 导出出现 `UnknownVizError` 和超时。顺序重试并加 `--disable-gpu` 后成功；最终真实 PNG 已查看。SVG 导出的一次超时也在顺序重试后解决。
- 首轮完整 pytest 有一个既有 SSIV 集成测试在 shock-balance 阶段超出 180 秒，其余 441 项通过。单独按原测试、不改代码或时限复跑得到 1 passed；随后进行最后一轮完整测试，结果见 Stats。测试和临时安装的原始失败没有隐去。
- 另有一轮测试在工具连接中断后没有可核验的完成记录，未计入成功。2026-11-20 恢复后重新运行全量并持久化日志、退出码和耗时。
- 11-20 复核发现用户目录下的 `.codex/config.toml`、`.claude.json` 与 11-18 快照不同；没有据此把当前配置宣称为未变，也没有还原或改写这些文件。11-18 安装实测前后哈希一致的记录保留，工作区受保护文件及已安装 Skill 仍一致。

## Deviations

- B 路线导出默认 dev 组，而不是示例中的 `--no-dev`。默认 `uv run` 会同步默认组；预先从镜像安装这一组可避免启动时补装 pytest 等包。它们仍是既有 lockfile 的固定版本，未增加或替换依赖。该组合已在 uv 离线模式下验证。
- 临时 clone 和专用缓存放在工作区的忽略目录，便于留存证据并避免写入其他项目。没有实际安装 clone 的用户级 Skill/MCP 注册。
- 未提供未验证的 Python 镜像地址，按审查允许的路线仅保留使用本机已有 Python 3.11 的方法。

参数依据：本机 uv **0.13.7** 的 `uv help export`、`uv help venv`、`uv help pip install`、`uv help run`；[uv 导出文档](https://docs.astral.sh/uv/concepts/projects/export/)、[CLI 参数文档](https://docs.astral.sh/uv/reference/cli/)、[清华 PyPI 镜像说明](https://mirrors.tuna.tsinghua.edu.cn/help/pypi/)。draw.io Desktop 为 **32.6.10**；MuPDF 为 **1.28.2**。未安装或升级依赖。

## Open questions

无本轮实现阻塞项，无需修改 launcher。T12 未启动；`reviews/T12_pre_review.md` 保持原样。公开发布与历史 CCIE 处理继续由用户另行决定，本轮不改写历史、不创建 remote、不 push。

## How to verify

在项目根目录执行：

```powershell
.venv/Scripts/python.exe -X utf8 -m pytest -q
.venv/Scripts/python.exe -X utf8 docs/figures/generate_usage_flow.py --dry-run
.venv/Scripts/python.exe -X utf8 docs/figures/generate_usage_flow.py --drawio-bin 'D:\draw.io\draw.io.exe'
git diff --check
git show --no-patch v1.0.1
git rev-parse 'v1.0.1^{}'
git rev-parse 'v1.0^{}'
git remote -v
```

镜像验证：在一个新 clone 中按 README 的 B 路线逐条执行，再在同一测试环境设置 `UV_OFFLINE=1`，运行 `uv run --project <clone> python -m p2c doctor`，并用 MCP stdio 客户端启动 `launcher()` 返回的原始命令。仅做安装 dry-run，不覆盖现有用户注册。`doctor` 的注册、Skill 或尚未构库提示需要与 uv 安装/启动失败区分。

修复提交为 `T11-fix2: mirror install route, bold headings`。本地附注标签 **`v1.0.1` 从 `9a21bc6aef70bf53f85728c7c5bbd6f820e36f6f` 移到包含本报告的 T11-fix2 提交**；新指向可用上述命令核对，避免在提交内写入自身哈希。标签说明保持 `Paper2Case v1.0.1: usage guide and release preparation`。`v1.0` 仍为 `5a9c8e72e4155a3cda23bae0fff79005ae83f19b`。完成后停下，等待审查。

# T11-fix：原生 SVG 文字与安装网络提示

## Done

- 已处理 `reviews/T11_review.md`。按要求先以 `3921210`（`docs: T11 review`）单独提交该审查文件和审查方更新的 `docs/STATUS.md`；未修改两者正文。T11-fix 的任务规格来自该审查文件，`docs/CODEX_PROMPTS.md` 无对应段落。
- 流程图生成器改为 `html=0;whiteSpace=nowrap`，显式换行，所有标签导出为原生 SVG `<text>`。导出后用标准库将字体、字号、颜色、字重和对齐属性显式写入文字元素，解决 MuPDF 继承父 `<g>` 属性不完整的问题。不引入依赖。
- 保留两泳道、四阶段、五确认点、仅审查分支、全部文字、节点几何、连接关系和原有三色。中文字体回退列表保持不变。保留独立 `.drawio`，SVG 继续由本机 draw.io Desktop 导出并嵌入可编辑 XML。
- `figures/usage_flow.svg` 与 `docs/figures/usage_flow.svg` 逐字节一致；不含 `foreignObject`、`switch` 或 `Text is not SVG`。
- 使用 PyMuPDF 1.28.2 将最终 SVG 渲染为 PNG，并亲自查看；另外使用 draw.io Desktop 32.6.10 渲染交叉检查。两份实际图中的中文、文件名、箭头和①–⑤均清楚可见，无裁切或文字重叠。保留修复前 MuPDF 基线与最终两份渲染。
- README 安装部分补充当前 PowerShell 会话的 `UV_DEFAULT_INDEX`、`UV_PYTHON_INSTALL_MIRROR` 设置及已有 Python 3.11 的绝对路径用法。明确 Python 镜像所需目录结构、锁文件与索引切换限制，以及仅在缓存完整时使用 `--offline`。
- 新增三个 SVG 兼容性用例：检查两份图的原生文字、四阶段、①–⑤、六种主要文件名、显式文字属性、字体回退、可编辑 XML及副本一致性。

交付根目录为 **`.`**，主要文件：

- [可编辑源文件](../figures/usage_flow.drawio)、[主 SVG](../figures/usage_flow.svg)、[文档 SVG](../docs/figures/usage_flow.svg)。
- [MuPDF 最终渲染](../figures/T11_fix_native_mupdf.png)、[draw.io 交叉渲染](../figures/T11_fix_native_drawio.png)、[修复前基线](../figures/T11_fix_baseline_mupdf.png)。
- [核验记录](../figures/T11_fix_checks.json)、[生成脚本](../docs/figures/generate_usage_flow.py)、[兼容性测试](../tests/test_usage_figure.py)。

## Stats

| 检查 | 结果 |
|---|---|
| 全套 pytest | **440 passed，236.02 秒** |
| SVG 定向测试 | 3 passed，0.38 秒 |
| 原生文字元素 | 30 个 |
| `foreignObject` / `switch` / 警告文字 | 均为 0 |
| SVG 尺寸 | 1136 × 1140 px |
| 两份 SVG 一致性 | 通过 |
| 原图节点几何、文字与连接关系比对 | 通过 |
| 本机 Python + `uv sync --locked --no-python-downloads --offline --dry-run` | 退出 0；61 个包，无须修改 |
| 新 LLM 调用 | **0**；usage 仍为 379 条 |
| `git diff --check` | 通过 |

`uv.lock`、`pyproject.toml`、PLAN、taxonomy、diagnostics 和审查提交中的 STATUS 均无内容变更。未安装或替换依赖，未改用户级配置。

## Samples

实际 SVG 文字包含“描述研究想法”“设计审查”“按清单提供数据”“自动运行 Stata”、①–⑤，以及 `query_spec.json`、`retrieval.json`、`ledger.md`、`plan.json`、`data_request.md`、`report.md`。图件已保留，可直接复核，不使用随机抽样。

## Failures

- 仅设置 `html=0` 仍不足以消除 HTML：draw.io 的 `whiteSpace=wrap` 会继续生成 `foreignObject`。改为禁用自动折行并保留显式换行，最终无 HTML 标签。
- 首版原生 SVG 在 MuPDF 中发生居中偏移和字体回退变化；根因是文字属性放在父 `<g>`。将属性显式写到各 `<text>` 后重新渲染，已复核解决。
- Git 当前进程没有默认作者身份；本轮提交用命令级 `-c user.name=Codex -c user.email=codex@localhost`，沿用既有提交身份，没有改全局配置。
- 网络下载链路未重新执行。镜像变量核查依据见下节；本轮验证的是已有 Python 与现有完整缓存的只读 dry-run。不能据此声称首次网络安装已验证成功。

## Deviations

- 除审查要求的原生标签外，额外显式写入 SVG 文字属性，用于修复实际渲染中发现的兼容性问题；节点几何、文本及颜色未变。
- README 未宣称切换镜像可以透明覆盖锁文件中的下载 URL。uv 的 `--frozen` 沿用既有 URL，而切换索引可能要求更新锁文件；因此保持本仓库锁文件的示例使用 `--locked` 并撤销临时索引设置。
- 没有修改 PLAN、specs 或审查文件；没有启动 T12，原先未跟踪的 `reviews/T12_pre_review.md` 保持原状。

### 参数依据

- 本机 `.tools/bin/uv.exe --version` 为 **0.13.7**；`uv help sync` 确认 `UV_DEFAULT_INDEX`、`--python`、`--locked`、`--no-python-downloads`、`--dry-run` 的含义；`uv help python install` 确认 `--mirror` 的路径替换规则。
- Python 镜像环境变量依据 [uv 官方 `UV_PYTHON_INSTALL_MIRROR`](https://docs.astral.sh/uv/reference/environment/#uv_python_install_mirror)；PyPI 变量依据 [uv 官方 `UV_DEFAULT_INDEX`](https://docs.astral.sh/uv/reference/environment/#uv_default_index)。
- PyPI 示例地址依据[清华镜像帮助](https://mirrors.tuna.tsinghua.edu.cn/help/pypi/)；解释器路径依据 [uv Python 版本请求文档](https://docs.astral.sh/uv/concepts/python-versions/#requesting-a-version)。
- 锁定语义依据 [uv 锁定与同步文档](https://docs.astral.sh/uv/concepts/projects/sync/)及 [uv 官方仓库关于 frozen 下载 URL 的讨论](https://github.com/astral-sh/uv/issues/19625)。
- 本机 draw.io Desktop `--help` 确认 `--export --format svg --embed-diagram --theme light --embed-svg-fonts false --border 18`；本轮仅使用现有安装。

## Open questions

无本轮实现阻塞项。公开发布方式与历史 CCIE 内容继续由用户另行决定；本轮不改写历史、不创建 remote、不 push。

## How to verify

在 `.` 执行：

```powershell
.venv/Scripts/python.exe -X utf8 -m pytest -q
.venv/Scripts/python.exe -X utf8 docs/figures/generate_usage_flow.py --dry-run
.venv/Scripts/python.exe -X utf8 docs/figures/generate_usage_flow.py --drawio-bin 'D:\draw.io\draw.io.exe'
.venv/Scripts/python.exe -X utf8 -c "import pymupdf; d=pymupdf.open('figures/usage_flow.svg'); d[0].get_pixmap().save('figures/T11_fix_native_mupdf.png')"
git diff --check
git show --no-patch v1.0.1
git rev-parse 'v1.0.1^{}'
git rev-parse 'v1.0^{}'
git remote -v
```

本轮修复提交信息：`T11-fix: native SVG text, network tips`。本地附注标签 **`v1.0.1` 从 `fb17a19babf84c7e358534110db97b92176efd32` 移到包含本报告的 T11-fix 提交**（新指向由上面的 `git rev-parse 'v1.0.1^{}'` 给出，避免在提交内写入自身哈希）。附注说明保持 `Paper2Case v1.0.1: usage guide and release preparation`。`v1.0` 仍指向 `5a9c8e72e4155a3cda23bae0fff79005ae83f19b`。完成后停下，等待审查。

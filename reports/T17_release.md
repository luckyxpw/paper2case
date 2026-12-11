# T17 v1发布准备（隐私门禁未通过，尚未推送）

已完成MIT文件、构建验证、开发仓库测试并生成独立快照；**公开发布尚未完成**。发布树隐私检查确认4处阻断，快照仓库也未配置提交身份。按 `reviews/T17_pre_review.md` 的“任一项不通过就停下，不推送”停止，未进入安装、远程认证、提交或推送步骤。

## Done

- 已处理 `reviews/T16_review.md`、`reviews/T17_pre_review.md`；审查方文件和STATUS先单独提交 `144192d`（`docs: T16 review, T17 release pre-review`）。T16下载继续暂缓，未开始抽取。
- 新增标准MIT文本，Copyright (c) 2026 luckyxpw；README许可证一节明确两份CCIE派生Parquet不在本项目MIT范围内，沿用原作者版权、来源及应要求移除的说明。pyproject声明license="MIT"，依赖及uv.lock未变。标准文本对照 [OSI的MIT许可](https://opensource.org/license/mit)。
- 源修改提交 `5d39ca20e2ec234f544219c5b1c3c66f43311963`（`T17: MIT license, release-safe tests`）。唯一测试内容调整将一个安装路径示例改为通用工具路径，保留原路径门禁的断言含义；没有删测试。
- 核对缺失文件兼容性：test_llm_cli验证的是隔离运行目录不加载AGENTS；portable_paths只将审查目录列作忽略，不读取这些文件；handoff/report等模块中的reviews引用是静态说明，没有打开被排除文件。project_root依赖保留的pyproject与taxonomy。未发现需要加“文件存在才读取”的运行代码。
- 从上述HEAD用git archive提取受跟踪文件到相对开发项目根的 `../paper2case_release/`。创建前目录不存在，未覆盖任何旧目录。只排除预审点名的目录/文件；独立git init为main，当前内容已暂存、没有提交或标签、没有remote，未复制开发Git对象或历史。

## Stats

| 项目 | 结果 |
|---|---|
| 开发仓库pytest | 586 passed，JUnit 66.26秒 |
| wheel构建 | uv build --offline --wheel成功 |
| wheel元数据 | License-Expression: MIT；包含LICENSE |
| 受跟踪文件快照 | 440个文件 |
| 快照总大小 | 20,697,392字节（约20.70MB） |
| 明确排除 | 37个文件 |
| 隐私检查 | 未通过：4处确认阻断，3处原始候选属误匹配/合成测试值 |
| 真实密钥 | 按本轮模式扫描未发现；代码/测试字面量已逐条复核 |
| CCIE本地原始产物 | 无违规文件；轻量设计卡evidence全部为空 |
| 模型调用 | 0；用量日志SHA-256未变 |
| 提交身份 | name/email均未配置，未代填身份 |
| 发布提交/标签/推送 | 均未创建或尝试 |

快照来源提交固定为5d39ca2；本报告与附件写在开发仓库，创建时间晚于快照，**不在该待发布树中**。完整440文件、字节数及SHA-256见 [T17_snapshot_manifest.csv](T17_snapshot_manifest.csv)；检查摘要见 [T17_release_checks.json](T17_release_checks.json)。每个发布文件与归档内容的哈希一致。

## Samples / 发布扫描命中

扫描覆盖整个待发布文件清单：文本、Parquet递归字符串列、DOCX内部XML/关系、PDF正文及元数据，其他二进制做可打印文本候选检查，累计414,361段。以下公开报告仅列位置和类别，不再复制真实路径或邮箱值；审查方可直接打开原文件定位。

| 文件 | 位置 | 命中与处理状态 |
|---|---|---|
| docs/待下载论文清单_S1_S3.docx | word/document.xml，第4段 | 仍含项目绝对路径，确认阻断；建议审查方决定改为相对路径或允许排除此旧开发清单 |
| reports/T08_cli_smoke.json | 第18行 | 软件供应商的公开联系邮箱；未落在预审明确的邮箱例外位置，仍列阻断 |
| reports/T08_package_versions.json | 第264行 | 软件包作者的公开联系邮箱；未自动扩展邮箱例外，仍列阻断 |
| reports/T08_stata_diagnostics.md | 第327行 | 同类软件包作者联系邮箱，仍列阻断 |

原始候选另有两幅PNG压缩字节被宽松UTF-8解码偶然拼成邮箱样式，已核对PNG文本元数据没有对应邮箱，不作为邮箱泄露。`tests/test_llm_cli.py`第321行触发sk形状的字符串是明确synthetic测试常量，仅传给mock输出解析器以验证凭据不写日志，已核对函数及字符串标记；没有改测试或复制该值。

api_key/token赋值候选共3条：china_candidates中的api_key=是URL参数拒绝检查，另外两条是现有配置/LLM测试占位值；均未发现实际凭据。真实凭据值未复制到报告或缓存。邮箱命中值以遮蔽形式留在本地cache/T17审计定位中。

### 相对开发HEAD排除的文件

- `AGENTS.md`。
- `docs/CODEX_PROMPTS.md`。
- `docs/STATUS.md`。
- `reviews/T02_fix_review.md`。
- `reviews/T02_pre_review.md`。
- `reviews/T02_review.md`。
- `reviews/T03_pre_review.md`。
- `reviews/T03_review.md`。
- `reviews/T04_review.md`。
- `reviews/T05_review.md`。
- `reviews/T06_review.md`。
- `reviews/T07_review.md`。
- `reviews/T08_review.md`。
- `reviews/T09_fix_review.md`。
- `reviews/T09_review.md`。
- `reviews/T10_pre_review.md`。
- `reviews/T10_review.md`。
- `reviews/T10b_fix_review.md`。
- `reviews/T10b_review.md`。
- `reviews/T11_fix2_review.md`。
- `reviews/T11_fix_review.md`。
- `reviews/T11_pre_review.md`。
- `reviews/T11_review.md`。
- `reviews/T12_cases_review.md`。
- `reviews/T12_pre_review.md`。
- `reviews/T12_review.md`。
- `reviews/T13_fix_review.md`。
- `reviews/T13_pre_review.md`。
- `reviews/T13_review.md`。
- `reviews/T14_pre_review.md`。
- `reviews/T14_review.md`。
- `reviews/T15_pre_review.md`。
- `reviews/T15b_pre_review.md`。
- `reviews/T16_pre_review.md`。
- `reviews/T16_pre_review_addendum.md`。
- `reviews/T16_review.md`。
- `reviews/T17_pre_review.md`。

预审明确保留reports、eval、PLAN、manifest等，因此本轮未另删开发过程文件。另发现`.claude/skills/paper2case/.gitkeep`是空的开发目录占位；上述旧下载DOCX和历史T08报告具有过程性质且本次扫描命中，供审查方决定是否脱敏或调整排除范围。历史报告中的审查路径引用也保留为静态出处。

## Failures / 尚未通过的门禁

1. **隐私门禁未通过。** 四项真实命中如上。用户的邮箱例外只涵盖指定noreply情形及README公开引用资料，不能由代理把其他公开联系方式自行豁免；也没有自行扩大排除范围或改写旧DOCX/报告。
2. **提交身份缺失。** 快照仓库有效Git配置没有user.name和user.email，故没有创建提交或注释标签，也没有使用本代理身份。
3. **后续检查未执行。** 隐私门禁失败后停止，没有做要求的干净clone安装/doctor/pytest/MCP、远端是否存在且为空检查、认证、push或推送后clone。未把开发仓库测试当作这些检查已经通过。远程存在性与空仓库状态仍未知。

## Deviations

未完成发布，停在预审要求的失败位置。只完成了开发源码准备、独立无历史快照及扫描；没有绕过邮箱/路径约束，没有给任何仓库添加remote，没有force push，没有GitHub Release页面，也没有修改检索、Skill、知识库或taxonomy。快照保留供审查，后续可据文件清单核对现有内容与来源后继续，不应未经检查覆盖未知文件。

## Open questions / 恢复所需条件

- 请审查方决定四处命中的处理：DOCX路径相对化或排除旧开发清单；三份历史报告邮箱如何脱敏，或是否明确允许相应公开联系信息例外。本轮没有代替审查方做范围决定。
- 用户需在发布仓库配置提交署名及GitHub提供的noreply邮箱。以下命令中的占位值需替换为用户选择；本次只使用GitHub的noreply邮箱：

```powershell
git -C ../paper2case_release config user.name "<你的提交署名>"
git -C ../paper2case_release config user.email "<GitHub提供的noreply地址>"
```

- 目标仍为luckyxpw/paper2case的空公开仓库。若尚未创建，应不初始化README/许可证/gitignore；若已创建，恢复后将按预审用git ls-remote核验。当前没有判断它不存在，也没有尝试认证。
- 原有一次性main与v1.2.1推送授权已记录。满足门禁后按同一目标继续；开发仓库继续无remote、不推送历史。

## How to verify

在开发仓库根目录执行：

```powershell
.venv/Scripts/python.exe -X utf8 -m pytest -q
.tools/bin/uv.exe build --offline --wheel --out-dir cache/T17/dist
git -C ../paper2case_release rev-list --all --count
git -C ../paper2case_release diff --cached --stat
git -C ../paper2case_release config --get user.name
git -C ../paper2case_release config --get user.email
```

本轮快照提交数应为0，文件已暂存；不存在发布标签。cache/T17记录源归档、清单、逐文件扫描、误匹配复核和开发pytest XML，均未复制入快照。开发仓库受保护文件与模型日志哈希未变。

报告按要求提交为 `T17: release report`。当前状态为**发布前门禁停止**，不能表述为已发布；等待审查文件处理和用户提交身份配置后恢复。

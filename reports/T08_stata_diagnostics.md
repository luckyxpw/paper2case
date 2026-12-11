# T08 Stata 诊断模板库

执行日期：2026-11-07。核对工作区：`.`。

## Done

- [x] 已处理 `reviews/T02_pre_review.md`。审查方文档此前已独立提交为 `250eab8`；本次只执行 T08，T02 仍停在 GATE，未启动 T03。
- [x] 执行期间读到新的 `reviews/T02_review.md`（T02 审查通过，但要求 T02-fix）。这份审查及其并行 PLAN 修改保留给后续 T02-fix/T03 任务，本次没有执行或纳入 T08 commit，也没有把它标为修正已完成。
- [x] 实现只读 diagnostics 注册表加载、全部 **16 个 core 模板**，以及 `00_setup.do`、`01_datacheck.do`。9 个 optional 模板未实现；setup 已覆盖清单中所有包及所需附加依赖。
- [x] `runner.py` 按配置 stata.exe → 常见安装目录 → PATH 查找原生程序。Windows 使用 `/e do <绝对路径>`，cwd 为 do-file 所在目录，隐藏启动、shell=False；解析 r(###)、进程状态、最后 50 行和耗时。旧日志不能冒充本次成功；支持超时、--limit 和 --dry-run。
- [x] 本机实际执行程序为 `${STATA_EXE}`，版本 **18**；`python -m p2c doctor` 可检测路径与版本。该命令目前提供本任务的 Stata 检查，MCP/Skill 检查仍属 T05。
- [x] 通过真正的 `python -m p2c stata run <do> --timeout 45 --limit 1` 跑通原生命令行冒烟，并用人工构造的 y=2x 自查斜率；结果见 [T08_cli_smoke.json](T08_cli_smoke.json)。root doctor 命令也实际返回 Stata 18。
- [x] `render.py` 使用严格占位符替换，不增加模板引擎依赖；变量名、数值、路径和关键参数先验证。输入 .dta/.csv 复制到 work/ 后处理，结果经 postfile 存入工作 DTA，再导出标准 results/<id>.csv。
- [x] `rules.py` 用 AST 白名单解释数值比较及 and/or，禁止 eval、函数调用、属性、索引和算术代码。缺失/非有限值使用三值逻辑返回 na；例如簇数≥50时未运行 wild bootstrap，OR 规则仍能正确判定。
- [x] 依赖安装在 `cache/stata/ado/plus`；不修改 Stata 安装目录或全局 PATH。先检测缺失项，只有缺失包才准备下载并执行安装。GitHub 源固定到提交；SSC 运行时文件保留 URL、SHA-256 和版本头。重复 setup 验证未重新安装。
- [x] 完成固定 seed=20261107 的已知真值模拟和 mpdta 冒烟，包含异质效应、预趋势、少簇、不平衡面板、强/弱工具、排他性违反、30 个冲击的 SSIV，以及多变量联合平衡检验。
- [x] 所有需要 Stata 的集成测试标记为 `pytest.mark.stata`；没有本机 Stata 时自动跳过。依赖或固定样本尚未准备时也明确跳过，不在 pytest 中静默联网安装。
- [x] 最终测试：**268 passed in 62.29s**。

## Stats

共 16 个 core 模板、2 个工具模板；29/29 用例验证通过（26 个模拟、3 个 mpdta）。实际运行 Stata MP 18，准备了 22 个本地依赖；重复 setup 安装数为 0；LLM 调用数为 0。所有用例的输入源文件均保持不变。

“验证通过”表示结果与预先指定的真值或预期警告一致；表里的诊断规则 failed 可以是正确检测到植入问题，并非程序运行失败。模拟固定了一个种子，并对部分组别均值作了中心化以检验代数恢复；这不是覆盖率或检验功效的 Monte Carlo 研究。

Wild bootstrap 的 p_wild=0 是 9999 次重抽样下程序报告的数值，不解释为数学上概率恰好为零。

### 全部 core 模板：真值、估计、规则与耗时

| 模板 | 基准数据/真值或预期 | 实际结果 | 诊断规则 | Stata 秒 |
|---|---|---|---|---:|
| did_twfe | did_clean: ATT=6.9117647; biased TWFE expected | beta=0.652; se=0.2754291 | na | 10.910 |
| did_cs | did_clean: ATT=6.9117647 | att=6.911765; pretrend_joint_p=1 | passed | 14.826 |
| did_bjs | did_clean: ATT=6.9117647 | att=6.911764; pretrend_joint_p=1 | passed | 10.879 |
| did_bacon | did_clean: Late-v-Early weight >.20 | weight_late_vs_early=0.48; twfe_beta=0.652 | failed | 18.570 |
| did_honest | did_clean: event-0 effect=1; Mbar>=1 retains sign | breakdown_mbar=2; ci_lo_mbar1=0.8223819; ci_hi_mbar1=1.177618 | passed | 58.907 |
| did_placebo_time | did_clean: pre-effect=0 | placebo_beta=-1.041188e-16; placebo_p=1 | passed | 8.624 |
| did_wildboot | did_few: effect=2; clusters=30 | n_clusters=30; p_wild=0 | passed | 22.933 |
| iv_2sls | iv_strong: beta=1.5 | beta_2sls=1.5; beta_ols=1.75853; kp_f=1390.244 | na | 12.999 |
| iv_effective_f | iv_strong: strong first stage=1 | eff_f=1390.244; crit_tau10=23.10851 | passed | 17.832 |
| iv_ar | iv_strong: beta=1.5; bounded CI expected | ar_ci_lo=1.44973; ar_ci_hi=1.548885; ar_ci_bounded=1 | passed | 20.071 |
| iv_balance | iv_strong: instrument independent of x0 | joint_p=1; n_vars=1 | passed | 11.623 |
| iv_plausexog | iv_exclusion: beta=0, direct effect=.10; fragile UCI | max_delta_excluding_zero=0.1 | failed | 15.859 |
| ssiv_rotemberg | ssiv: sum(alpha)=1; weighted beta=1.8 | top5_weight_sum=0.6670419; neg_weight_sum=-0.004457445; alpha_sum=1; weighted_iv_beta=1.8 | na | 6.914 |
| ssiv_shock_level | ssiv: beta=1.8; eff_n=29.76344 | beta=1.8; eff_n_shocks=29.76344; fs_f=169.8745 | passed | 11.966 |
| ssiv_shock_balance | ssiv: independent shock balance | joint_p=1 | passed | 10.624 |
| ssiv_pretrend | ssiv_panel: pre-period effect=0 | pre_coef=1.600776e-18; pre_p=1 | passed | 17.535 |

每个用例的秒数保留最近一次实际 Stata 成功计算的计时，不把续跑跳过的时间当作重新计算时间。完整数值、CSV 行、执行参数、log 尾部和输入不变性记录在 [T08_validation.json](T08_validation.json)。

### 变体与真实数据

| 用例 | 预期规则 | 实际规则 | 验证结果 | 实际计算秒 |
|---|---|---|---|---:|
| did_clean__did_twfe | na | na | passed | 10.910 |
| did_clean__did_cs | passed | passed | passed | 14.826 |
| did_clean__did_bjs | passed | passed | passed | 10.879 |
| did_clean__did_bacon | failed | failed | passed | 18.570 |
| did_clean__did_honest | passed | passed | passed | 58.907 |
| did_clean__did_placebo_time | passed | passed | passed | 8.624 |
| did_few__did_wildboot | passed | passed | passed | 22.933 |
| did_clean__did_wildboot | passed | passed | passed | 9.132 |
| did_pretrend__did_cs | failed | failed | passed | 15.643 |
| did_pretrend__did_honest | failed | failed | passed | 55.959 |
| did_pretrend__did_placebo_time | failed | failed | passed | 14.083 |
| did_unbalanced__did_bacon | na | na | passed | 7.167 |
| iv_strong__iv_2sls | na | na | passed | 12.999 |
| iv_strong__iv_effective_f | passed | passed | passed | 17.832 |
| iv_weak__iv_effective_f | failed | failed | passed | 15.281 |
| iv_strong__iv_ar | passed | passed | passed | 20.071 |
| iv_weak__iv_ar | failed | failed | passed | 14.872 |
| iv_strong__iv_balance | passed | passed | passed | 11.623 |
| iv_balance_joint__iv_balance | failed | failed | passed | 9.719 |
| iv_exclusion__iv_plausexog | failed | failed | passed | 15.859 |
| iv_exclusion_robust__iv_plausexog | passed | passed | passed | 22.436 |
| ssiv__ssiv_rotemberg | na | na | passed | 6.914 |
| ssiv__ssiv_shock_level | passed | passed | passed | 11.966 |
| ssiv__ssiv_shock_balance | passed | passed | passed | 10.624 |
| ssiv_panel__ssiv_pretrend | passed | passed | passed | 17.535 |
| ssiv_balance_joint__ssiv_shock_balance | failed | failed | passed | 7.388 |
| mpdta__did_cs | observational smoke | passed | passed | 6.276 |
| mpdta__did_bjs | observational smoke | passed | passed | 7.585 |
| mpdta__did_honest | observational smoke | failed | passed | 41.448 |

mpdta 没有已知的因果效应真值，3 项只检验命令、标准化输出和后处理跑通，不把其规则结果强行要求为 passed。HonestDiD 的目标是首个处理后事件期，CSDID simple 和默认 BJS 是各自总体 ATT；这些量不应被当作完全相同的 estimand。

## Samples

### 主要验证结果

1. 异质、动态 DID：真实 ATT=6.9117647；TWFE 约 0.652，CSDID 和 BJS 恢复真值。Bacon 的 Late-v-Early 权重约 0.48，按规则正确发出警告。
2. 植入预趋势：CSDID 联合检验拒绝，HonestDiD 的 breakdown Mbar 为 0.25，低于 1。干净数据在 Mbar=1 时仍保留正区间；报告 2 的 breakdown 表示在所测 0:.25:2 网格上的右删失下界。
3. 弱 IV：有效 F 低于临界值；单工具 AR-Wald 的接受域用聚类 sandwich 协方差解析反演，确认两端无界。强 IV 区间有界并覆盖 beta=1.5；端点另外验证满足对应二次不等式边界。
4. 排他性违反：脆弱例子的 UCI 最大 delta 小于 .25，规则正确警告；另一个 beta=0、直接效应=.6 的无效工具仍可在假定的 delta 范围内通过，作为“敏感性通过不证明排他性成立”的明确反例。
5. SSIV：真实 beta=1.8，BHJ 冲击层面回归及 Rotemberg 加权 IV 恢复该值；权重和为 1。有效冲击数约 29.7634，与直接按 30 个冲击的标准化平均暴露计算 1/HHI 一致。份额和随地区变化，估计时明确控制份额和。

### 每个 core 模板的 log 摘要

以下摘自实际 Stata 日志；完整日志只保存在本地 cache，报告不发布 Stata 许可证信息。对应标准化结果见上面的表及 JSON。

#### did_twfe

```text
treat |       .652   .2754291     2.37   0.019     .1094214    1.194579
```

exit=0; errors=0; log_sha256=4a2881871dcc2d3b

#### did_cs

```text
ATT |   6.911765   .1471273    46.98   0.000       6.6234    7.200129
```

exit=0; errors=0; log_sha256=1b8bb5e774e44c50

#### did_bjs

```text
tau |   6.911764   .0176479   391.65   0.000     6.877175    6.946354
```

exit=0; errors=0; log_sha256=40e1bf31606864d1

#### did_bacon

```text
treat |       .652   .1418281     4.60   0.000      .374022     .929978
```

exit=0; errors=0; log_sha256=4e028fcdff36d28a

#### did_honest

```text
> /did_honest.csv saved
end of do-file
```

exit=0; errors=0; log_sha256=f0ef72d8b96af706

#### did_placebo_time

```text
_p2c_fake |  -1.04e-16   .0272803    -0.00   1.000    -.0537406    .0537406
```

exit=0; errors=0; log_sha256=87f05eb59fcab8e2

#### did_wildboot

```text
treat |          2   .0329178    60.76   0.000     1.932676    2.067324
```

exit=0; errors=0; log_sha256=6c549b0ecae32b48

#### iv_2sls

```text
d |    1.75853   .0163736   107.40   0.000     1.726041    1.791019
d | Coefficient  std. err.      t    P>|t|     [95% conf. interval]
z |          1   .0268197    37.29   0.000     .9467838    1.053216
z |        1.5    .052881    28.37   0.000     1.395073    1.604927
d |        1.5   .0251312    59.69   0.000     1.450744    1.549256
```

exit=0; errors=0; log_sha256=5280d11a34211647

#### iv_effective_f

```text
d |        1.5   .0251312    59.69   0.000     1.450744    1.549256
(Kleibergen-Paap rk Wald F statistic):       1390.244
Effective F statistic:    1,390.244
```

exit=0; errors=0; log_sha256=7ac1df35ab786f8b

#### iv_ar

```text
d |        1.5   .0251312    59.69   0.000     1.450744    1.549256
(Kleibergen-Paap rk Wald F statistic):       1390.244
```

exit=0; errors=0; log_sha256=b98d5a041846362b

#### iv_balance

```text
z |   1.86e-17   .0242331     0.00   1.000    -.0474961    .0474961
```

exit=0; errors=0; log_sha256=40622744f3f4b7b9

#### iv_plausexog

```text
z |         .1    .047116     2.12   0.034     .0073735    .1926265
```

exit=0; errors=0; log_sha256=407556d54487a823

#### ssiv_rotemberg

```text
file ${LOCALAPPDATA}\Temp\ST_ae84_000006.tmp saved as .dta
> ssiv_rotemberg.csv saved
end of do-file
```

exit=0; errors=0; log_sha256=0f8d338200db6a15

#### ssiv_shock_level

```text
d |        1.8   .0143087   125.80   0.000     1.771956    1.828044
(Kleibergen-Paap rk Wald F statistic):        169.875
```

exit=0; errors=0; log_sha256=e9406329267ef78a

#### ssiv_shock_balance

```text
g |   4.73e-10   .0207889     0.00   1.000    -.0407454    .0407454
```

exit=0; errors=0; log_sha256=414f11ef97374cc2

#### ssiv_pretrend

```text
_p2c_z |   1.60e-18   .0327541     0.00   1.000    -.0644595    .0644595
```

exit=0; errors=0; log_sha256=c7410ca2c2d30a0a


### 工具模板

`01_datacheck` 在平衡与不平衡两份模拟面板上实际运行，balanced 分别为 1、0；记录 isid、xtset/xtdescribe、处理时点分布及逐变量缺失比例。见 [T08_utility_checks.json](T08_utility_checks.json)。

## Failures

已定位并修复的运行问题：

- 本机 SSC HTTPS 端点失败、Stata 原生远程安装明显缓慢；采用经核实的 SSC HTTP 分发地址/作者 GitHub 固定提交，先缓存运行文件，再由 Stata 本地 net install。文件版本与指纹可审查；没有改用来源不明的镜像。
- CSDID 的当前固定版本在 cluster 与 ivar 同名时会把单位变量同时作为 collapse 的目标和 by 变量。模板生成值相同的独立聚类列，保持相同聚类含义。
- 切换 PLUS 路径后需要刷新 Mata 库索引，否则 ivreg2 / HonestDiD 的结构或函数不可见；setup 与模板初始化均处理这一点。
- boottest 固定提交中的预编译 mlib 由 Stata 19.5 生成，本机 18 无法读取。setup 使用同一提交里的作者 boottest.mata 在本机重编译，仅当库无法加载时执行；没有修改作者算法。库的 SHA-256 另行记录。
- boottest 不支持 reghdfe 同时吸收多组固定效应。wild bootstrap 模板改用吸收单位固定效应、显式包含时间虚拟变量的等价 TWFE 设定。
- SUEST 在只有一个模型时使用 mean 作为方程名，多模型时使用模型名前缀；两条分支均已实际验证。
- SSIV pretrend 的临时结果变量与 p 值标量有共同前缀，Stata 的变量缩写曾使 post 读到变量值。现在显式使用 scalar() 消歧，并验证零系数、正标准误与接近 1 的 p 值同时成立；报告使用修正后的结果。

## Deviations

### AR 区间的处理

`weakiv` 对聚类 VCE 采用网格反演；“entire grid”只说明当前有限网格未被拒绝，不能证明整个实数域上的置信集无界。本任务对单个排除工具、单个内生变量另外用共同样本的两个 reduced-form 方程及聚类 SUEST 协方差计算：

```text
(pi_y - b*pi_x)^2 <= chi2_1(.95) * (V_yy - 2*b*V_yx + b^2*V_xx)
```

这是转换结果 Y-bX 的工具系数检验的 AR-Wald/Fieller 型解析反演。它与 weakiv 的 LM 统计量在备择下不必给出相同 p 值；原生 weakiv_ar_p 仍作为对照保存，没有声称两个程序逐点完全相同。多工具时保留原生网格输出，但不凭有限网格认证全局有界性，ar_ci_bounded 返回 na。

依据：[weakiv 作者帮助文件](https://github.com/kfinlay/weakiv/blob/master/weakiv.sthlp) 的网格与置信集说明、[Andrews/Stock/Sun 的 Stata 弱工具推断附录](https://economics.mit.edu/sites/default/files/2023-06/appendix.pdf)、[Fieller 二次反演公式](https://www.itl.nist.gov/div898/software/dataplot/refman1/auxillar/ratimean.htm)。本实现采用大样本聚类协方差，不声称有限样本精确覆盖率。

### 当前输入约定

- 模板一次处理一个 outcome；变量名使用普通 Stata 名称，固定效应由 absorb 中的变量给出。没有由 LLM 填写可执行代码。
- SSIV 的 main/weights/balance 目前面向单一冲击时期的长份额表，Rotemberg 行业 ID 为数值型；多期冲击、相关冲击的聚类推断不在这次验证范围内。shock-level robust 推断依赖冲击独立，不能不加条件地声称适用于任意相关冲击。
- SSIV pretrend 必须显式给出 pre_period、exposure_period 和 cluster，且前者严格早于后者。注册表目前未完整列出这些参数，渲染器会提前给出缺项错误，而不是猜测真实数据的处理前时期。
- HonestDiD 使用 CSDID long2 的共同基期，通过系数标签选择前后期并去掉汇总系数；默认目标为事件时间 0，Mbar 网格步长 .25。没有把多期平均 ATT 冒充该目标。
- 本次仅在 Windows / Stata MP 18 实测。其他系统的命令分支按规格提供，尚无实际运行证据。

## Open questions

1. 多工具、聚类 AR 的全局置信集界定目前保守返回 na。T09 对多工具研究计划接入自动判断前，应审查是否增加更完整的全局反演；有限网格的边界不能当作无界证明。
2. 后续注册表/AnalysisPlan 应显式表达 SSIV 的冲击时期、冲击聚类、长份额表字段以及预趋势窗口；本任务未修改只读 specs。
3. UCI、预趋势和冲击数等规则的通过都不能替代识别论证。报告中已保留无效工具通过敏感性规则的反例，供查询端解释规则时使用。

## How to verify

```powershell
Set-Location -LiteralPath '.'
$env:PYTHONIOENCODING='utf-8'
& '.\.venv\Scripts\python.exe' -m p2c doctor
& '.\.venv\Scripts\python.exe' -m p2c stata setup --limit 2 --dry-run
& '.\.venv\Scripts\python.exe' -m p2c stata setup
& '.\.venv\Scripts\python.exe' -m p2c stata validate --limit 2 --dry-run
& '.\.venv\Scripts\python.exe' -m p2c stata validate
& '.\.venv\Scripts\python.exe' -m pytest -q
# 强制重算某个已生成的脚本，可直接运行 p2c stata run <绝对 do 路径> --timeout 600。
```

已有验证用例按模板内容和输入 SHA-256 断点续跑；升级第三方包后应使用 validate_case(..., resume=False) 强制复核。集成测试会重新检查当前结果；首次计算或模板/输入改变时实际调用 Stata。

第三方包来源与实际版本详见 [T08_package_versions.json](T08_package_versions.json)。Windows 批处理参数依据 [Stata 官方说明](https://www.stata.com/support/faqs/windows/batch-mode/)；其他方法依据作者帮助文件与固定提交源码。

### 安装来源与版本

| 包 | 实际版本头/标识 | 安装来源 |
|---|---|---|
| ftools | version 2.50.0 09jan2026 | [GitHub 7b3663e49ea5](https://raw.githubusercontent.com/sergiocorreia/ftools/7b3663e49ea5c5b81638c55be29edf416e68e8b7/src/ftools.ado) |
| reghdfe | version 6.12.5 27Dec2023 | [GitHub c1a7f8a5f166](https://raw.githubusercontent.com/sergiocorreia/reghdfe/c1a7f8a5f166ba09745f25718cbc64951bf1f980/src/reghdfe.ado) |
| ranktest | ranktest 2.0.04  21sept2020 /  authors mes & fw; KP stat based on code by fk | [SSC](http://fmwww.bc.edu/repec/bocode/r/ranktest.ado) |
| ivreg2 | ivreg2 4.1.12  14aug2024 /  authors cfb & mes | [SSC](http://fmwww.bc.edu/repec/bocode/i/ivreg2.ado) |
| avar | avar 1.0.07  28July2015 /  authors cfb/mes | [SSC](http://fmwww.bc.edu/repec/bocode/a/avar.ado) |
| drdid | Ver 1.71 bug with weights | [GitHub e368c107bbb8](https://raw.githubusercontent.com/friosavila/csdid_drdid/e368c107bbb805c6f057dcf7acba1cf21699a5f1/code/drdid.ado) |
| csdid | v1.71  by FRA. adds weights back | [GitHub e368c107bbb8](https://raw.githubusercontent.com/friosavila/csdid_drdid/e368c107bbb805c6f057dcf7acba1cf21699a5f1/code/csdid.ado) |
| did_imputation | no version header; sha256=None | [GitHub 767c8d6670a7](https://raw.githubusercontent.com/borusyak/did_imputation/767c8d6670a751170910d419bbafd323df92ef08/did_imp) |
| bacondecomp | no version header; sha256=None | [SSC](http://fmwww.bc.edu/repec/bocode/b/bacondecom) |
| honestdid | no version header; sha256=None | [GitHub f56934c399d3](https://raw.githubusercontent.com/mcaceresb/stata-honestdid/f56934c399d357fac9f3036fc15ce3adf8968597/honestdid.ad) |
| boottest | boottest 4.5.5 24 October 2026 /  Copyright (C) 2015-26 David Roodman | [GitHub 13182315c896](https://raw.githubusercontent.com/droodman/boottest/13182315c896438ced53d84a9b9be8f8a854a0e6/boottest.ado) |
| ivreghdfe | no version header; sha256=None | [GitHub bfb5577a6dbd](https://raw.githubusercontent.com/sergiocorreia/ivreghdfe/bfb5577a6dbdfb029ab4ab6a7e93f7257a827b42/src/ivreghdfe.ad) |
| weakivtest | no version header; sha256=None | [SSC](http://fmwww.bc.edu/repec/bocode/w/weakivtest.) |
| weakiv | weakiv 2.4.07 1Oct2015 /  authors Finlay-Magnusson-Schaffer | [SSC](http://fmwww.bc.edu/repec/bocode/w/weakiv.ado) |
| mvtnorm | no version header; sha256=None | [SSC](http://fmwww.bc.edu/repec/bocode/m/mvnormalden.ad) |
| plausexog | no version header; sha256=None | [SSC](http://fmwww.bc.edu/repec/bocode/p/plausexog.ad) |
| bartik_weight | no version header; sha256=None | [GitHub 722ceb85484d](https://raw.githubusercontent.com/paulgp/bartik-weight/722ceb85484d6a2bf77985edf2403515eacd1770/code/bartik_w) |
| ssaggregate | no version header; sha256=None | [GitHub 802724b4d7e2](https://raw.githubusercontent.com/borusyak/shift-share/802724b4d7e2b16645fd3d0d45dd54d8491de349/ssaggregat) |
| eventstudyinteract | no version header; sha256=None | [SSC](http://fmwww.bc.edu/repec/bocode/e/eve) |
| ppmlhdfe | version 2.3.4 11jan2025 /  Authors: Sergio Correia, Paulo Guimarães, Thomas Zylkin | [GitHub b85665d8f674](https://raw.githubusercontent.com/sergiocorreia/ppmlhdfe/b85665d8f674e93c1e07446a9a2b29be7f797910/src/ppmlhdfe.ado) |
| hdfe | reghdfe 3.2.9 21feb2016 /  Sergio Correia (sergio.correia@duke.edu) | [SSC](http://fmwww.bc.edu/repec/bocode/h/hdfe.ado) |
| acreg | Version December 2020  (1.1.0) /  ACREG: Arbitrary Correlation Regression | [SSC](http://fmwww.bc.edu/repec/bocode/a/acreg.ado) |

### 规格与隔离记录

```text
docs/PLAN_v1.md 7f4d74789b7fdf030761ae31016fc6ebae626e2f40b4bbbb38d867e4b7fb8e55
specs/diagnostics_v1.yaml 8c35b000a5735c9eeca02a298234639b3a12be2abac1884dd13ebfef23f9a245
specs/threat_taxonomy_v1.yaml 59da51275873fa253a6e055803ccfc3192ebe14b0fd333d7e7fd8e834e407c61
```

只在公共 config/CLI 中增加 Stata 配置和入口；T02/T03 抽取模块及其数据产物没有改动。本任务没有 LLM 调用，没有修改用户原始数据，也没有启动 T03。

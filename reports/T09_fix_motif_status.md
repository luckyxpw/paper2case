# T09-fix 母题状态语义与 Claude 补测

## Done

已处理 reviews/T09_review.md。审查方的诊断注册表和审查意见已先单独提交 `08278c9`，message 为 `docs: T09 review, diagnostics rule_tests`。

当前验收：complete；四个端到端演示完成4/4，Claude 成功查询耗时对照状态为 completed。本轮止于 T09-fix，没有开始 T10。

- rule_tests 缺省等于 motifs，显式空列表保持为空。pass_rule 只回填这些母题；诊断还需与 plan 中显式请求的母题相交，不扩写台账。
- handled_by_estimator 只对 main 生效，且所有结果变量的主结果均须通过执行指纹核验。主模板选择本身不算执行；缺失或过期结果仍为待定。
- 主估计量已实际处理的母题显示“已处理（估计量或设定）”，不由预趋势、有效冲击数等规则判为通过/未通过。报告同时保留其他诊断数值；处理方式明确对应 csdid、冲击层面 robust 标准误或份额和控制。
- README 补充 Codex 交互式 run_stata 的正常 MCP 审批提示，以及仅针对该工具的项目级 approval_mode 配置；本轮未修改用户全局权限。依据：[OpenAI 官方 MCP 配置](https://learn.chatgpt.com/docs/extend/mcp?surface=cli)。

## Stats

```text
........................................................................ [ 17%]
........................................................................ [ 35%]
........................................................................ [ 52%]
........................................................................ [ 70%]
........................................................................ [ 88%]
................................................                         [100%]
408 passed in 54.54s
```

本轮网关事件从170增至177：success=7。所有调用均经过 p2c.llm；没有换模型规避限额。

| 运行时 | 场景 | 状态 | 草稿/修正＋最终执行秒 | 累计秒（含已记录的失败执行） | 最终执行阶段秒 | 累计超过1200秒 |
|---|---|---|---:|---:|---:|---|
| codex | mpdta | completed | 474.124 | 698.921 | 107.75 | False |
| codex | ssiv | completed | 461.907 | 651.047 | 101.297 | False |
| claude | mpdta | completed | 1192.798 | 1785.813 | 286.516 | True |
| claude | ssiv | completed | 703.422 | 703.422 | 172.047 | False |

Codex 秒数来自原始端到端记录，本轮只重新判定台账，Stata 重算0次。Claude 秒数为实际补跑调用，排除版本探测；历史429失败另保留在运行摘要的 failed_attempts。每次 native 调用上限1200秒，多阶段总耗时单独显示。

## Codex 修改前后对照

### mpdta

| 母题 | 修改前 | 修改后 |
|---|---|---|
| DID-CONTROL-CHOICE | 待定；无可自动判定的模板结果 | 待定；无可自动判定的模板结果 |
| DID-INFERENCE | 待定；无可自动判定的模板结果 | 待定；无可自动判定的模板结果 |
| DID-MEASUREMENT | 待定；无可自动判定的模板结果 | 待定；无可自动判定的模板结果 |
| DID-PT-TREND | 未通过；did_cs[lemp] passed att=-0.039951275, att_se=0.012034013, att_p=0.00090061595, pretrend_joint_p=0.16812249, es_coef_by_e=na; did_honest[lemp] failed breakdown_mbar=0, ci_lo_mbar1=-0.072442519, ci_hi_mbar1=0.038326325 | 未通过；did_cs[lemp] passed att=-0.039951275, att_se=0.012034013, att_p=0.00090061595, pretrend_joint_p=0.16812249, es_coef_by_e=na; did_honest[lemp] failed breakdown_mbar=0, ci_lo_mbar1=-0.072442519, ci_hi_mbar1=0.038326325 |
| DID-TWFE-STAGGERED | 通过；did_cs[lemp] passed att=-0.039951275, att_se=0.012034013, att_p=0.00090061595, pretrend_joint_p=0.16812249, es_coef_by_e=na; did_bjs[lemp] passed att=-0.041651038, att_se=0.013633718, pretrend_joint_p=0.27401839 | 已处理（估计量或设定）；did_cs：用 csdid 分组—时期 ATT 替代交错处理 TWFE 的比较与加权；不以 pass_rule 判定，不证明识别假设 |

复核 26 个数据/脚本/日志/CSV/esttab 文件，SHA-256 和 mtime_ns 均未改变。完整指纹证据见 T09_fix_codex_recheck.json。

### ssiv

| 母题 | 修改前 | 修改后 |
|---|---|---|
| IV-EXCLUSION | 待定；无可自动判定的模板结果 | 待定；无可自动判定的模板结果 |
| SSIV-INCOMPLETE-SHARES | 通过；ssiv_shock_level[y] passed beta=1.8, se=0.01466379, eff_n_shocks=29.763436, fs_f=171.30082 | 已处理（估计量或设定）；ssiv_shock_level：在 ssaggregate 残差化时控制各地区的基期份额和；不以 pass_rule 判定，不证明识别假设 |
| SSIV-INFERENCE | 通过；ssiv_shock_level[y] passed beta=1.8, se=0.01466379, eff_n_shocks=29.763436, fs_f=171.30082 | 已处理（估计量或设定）；ssiv_shock_level：使用 BHJ 冲击层面的 robust 标准误；以冲击近似独立为条件；不以 pass_rule 判定，不证明识别假设 |
| SSIV-SHARES | 待定；ssiv_rotemberg[y] na top5_weight_sum=0.66672344, neg_weight_sum=-0.0044463978, top5_list=na, alpha_sum=1, weighted_iv_beta=1.8 | 待定；ssiv_rotemberg[y] na top5_weight_sum=0.66672344, neg_weight_sum=-0.0044463978, top5_list=na, alpha_sum=1, weighted_iv_beta=1.8 |
| SSIV-SHOCKS | 通过；ssiv_shock_level[y] passed beta=1.8, se=0.01466379, eff_n_shocks=29.763436, fs_f=171.30082; ssiv_shock_balance[y] passed joint_p=0.99999998 | 通过；ssiv_shock_level[y] passed beta=1.8, se=0.01466379, eff_n_shocks=29.763436, fs_f=171.30082; ssiv_shock_balance[y] passed joint_p=0.99999998 |

复核 28 个数据/脚本/日志/CSV/esttab 文件，SHA-256 和 mtime_ns 均未改变。完整指纹证据见 T09_fix_codex_recheck.json。

## Claude 查询耗时对照

同一 retro-institutions 输入、截止年2000、完整原文/comment/reply与CCIE别名排除表；模型选择保持账号默认。仅运行步骤1–6。

| 版本 | 完成状态 | 实际秒数 | get_card 次数 |
|---|---|---:|---:|
| 修改前 T07 | completed | 499.312 | 5 |
| 修改后 T09-fix | completed | 610.922 | 3 |

本次观察耗时差为+111.610秒（相对+22.4%），get_card 次数差为-2。这是单例前后观察，工具目录与 Skill 均有变化，不能把时间差全部归因于减少 get_card。
实际模型：修改前 `claude-opus-4-8`，修改后 `claude-opus-4-8`。两次均为真实调用，不以缓存回放时间代替。

## Samples：最终 report.md 全文

### codex / mpdta

输出目录：`${LOCALAPPDATA}\Temp\p2c-execution-8bytbzye\paper2case_outputs\study`；report SHA-256：`5e2569b21dd8026e5033315817d2076020fcbea550c0cc23722167359841730f`。

```markdown
# 分析执行报告

did_cs 简单加权总体 ATT，目标为有识别支持的受处理县年；不得解释为全国一般均衡效应。

诊断通过 ≠ 识别成立。规则仅检查所列统计量，不证明平行趋势、排他性或冲击外生性。

## 主结果

| 模板 | 结果变量 | 统计量 | 数值 | 标准误 | p | 置信区间 | N |
|---|---|---|---|---|---|---|---|
| did_cs | lemp | att | -.039951275155177 | .0120340127701854 | .0009006159518932 | [-.0635375067742355, -.0163650435361185] | 2500 |
| did_cs | lemp | att_se | .0120340127701854 |  |  | [, ] | 2500 |
| did_cs | lemp | att_p | .0009006159518932 |  |  | [, ] | 2500 |
| did_cs | lemp | pretrend_joint_p | .1681224949238968 |  |  | [, ] | 2500 |
| did_cs | lemp | es_coef_by_e | -.0125109147987771 | .0090594603487007 | .1672857466816753 | [-.0302671308015991, .0052453012040449] | 2500 |
| did_cs | lemp | es_coef_by_e | -.0693826409146197 | .0172694903924675 | .0000587832538871 | [-.1032302201152165, -.035535061714023] | 2500 |
| did_cs | lemp | es_coef_by_e | -.0005630846263852 | .01329164473655 | .9662086830183844 | [-.0266142296053246, .0254880603525542] | 2500 |
| did_cs | lemp | es_coef_by_e | -.024458744971169 | .0142364022105193 | .0857888516915384 | [-.0523615805732132, .0034440906308752] | 2500 |
| did_cs | lemp | es_coef_by_e | -.0199318167892598 | .0118263640580582 | .0919169210449168 | [-.0431110644111128, .0032474308325932] | 2500 |
| did_cs | lemp | es_coef_by_e | -.050957367065195 | .0168934762686781 | .0025580130641874 | [-.0840679721254861, -.0178467620049039] | 2500 |
| did_cs | lemp | es_coef_by_e | -.1372587388894044 | .0364356642876861 | .0001651195080313 | [-.2086713286460615, -.0658461491327473] | 2500 |

### esttab 主表：lemp

|              |     estimate |           se |            p |        ci\_lo |        ci\_hi |            N |
| ------------ | :----------: | :----------: | :----------: | :----------: | :----------: | :----------: |
| lemp         |  -0.03995128 |   0.01203401 |   0.00090062 |  -0.06353751 |  -0.01636504 | 2500.00000000 |

## 诊断与自动规则

| 模板 | 结果变量 | 规则 | 判定 | 规则检验的母题 | 数值 |
|---|---|---|---|---|---|
| did_cs | lemp | pretrend_joint_p >= 0.10 | passed | DID-PT-TREND, DID-ANTICIPATION | att=-0.039951275155177; att_se=0.0120340127701854; att_p=0.0009006159518932; pretrend_joint_p=0.1681224949238968; es_coef_by_e=None |
| did_bjs | lemp | pretrend_joint_p >= 0.10 | passed | DID-PT-TREND, DID-PT-PRETEST | att=-0.0416510379142778; att_se=0.0136337176067913; pretrend_joint_p=0.2740183915820777 |
| did_honest | lemp | breakdown_mbar >= 1 | failed | DID-PT-TREND, DID-PT-PRETEST | breakdown_mbar=0.0; ci_lo_mbar1=-0.0724425187438132; ci_hi_mbar1=0.0383263251802199 |

## 台账状态与仍需判断的威胁

- DID-CONTROL-CHOICE: 待定；无可自动判定的模板结果
- DID-INFERENCE: 待定；无可自动判定的模板结果
- DID-MEASUREMENT: 待定；无可自动判定的模板结果
- DID-PT-TREND: 未通过；did_cs[lemp] passed att=-0.039951275, att_se=0.012034013, att_p=0.00090061595, pretrend_joint_p=0.16812249, es_coef_by_e=na; did_honest[lemp] failed breakdown_mbar=0, ci_lo_mbar1=-0.072442519, ci_hi_mbar1=0.038326325
- DID-TWFE-STAGGERED: 已处理（估计量或设定）；did_cs：用 csdid 分组—时期 ATT 替代交错处理 TWFE 的比较与加权；不以 pass_rule 判定，不证明识别假设

通过只指上述统计诊断；未检验的识别假设仍需论证。待定包含缺少数据、未运行、描述性输出或无法判定。
已处理（估计量或设定）只表示已实际运行的主估计量/设定处理了对应问题，处理方式列在各母题状态中；该状态不由 pass_rule 判定，不等于统计检验通过或识别成立。诊断模板的 handled_by_estimator 不生效。
主结果和诊断可能针对不同 estimand（如总体 ATT 与事件时间 0）；不要直接混作同一个效应。
SSIV 单期冲击推断依赖冲击近似独立；有效冲击数通过不证明冲击外生。多工具情形未做全局 AR 判定。
数据检查和数值计算只在 work/ 副本进行，data/ 原件已核对 SHA-256。
平衡检验不把被检验的处理前变量同时作为自身控制变量；其他控制和份额和控制照常保留。
主表由 esttab 的矩阵模式导出，逐项使用模板标准化 CSV 的原始估计、se、p、CI、N；不重新近似计算显著性。完整数值和运行记录见 results/、logs/。
```

### codex / ssiv

输出目录：`${LOCALAPPDATA}\Temp\p2c-execution-fgtlpj4e\paper2case_outputs\study`；report SHA-256：`c97afc41c5a26ab6d957c4b9e5f5287df266452dcb6b4c8dd6b3db467b933e0c`。

```markdown
# 分析执行报告

模拟横截面中，由初始行业份额加权外部行业冲击诱导的地区就业调整d对y的IV响应；不直接解释为全体地区ATE或总体就业效应。所有效应仅为模拟演示，不作实证结论。

诊断通过 ≠ 识别成立。规则仅检查所列统计量，不证明平行趋势、排他性或冲击外生性。

## 主结果

| 模板 | 结果变量 | 统计量 | 数值 | 标准误 | p | 置信区间 | N |
|---|---|---|---|---|---|---|---|
| ssiv_shock_level | y | beta | 1.800000002680821 | .0146637902974665 | 0 | [1.771259501820938, 1.828740503540703] | 30 |
| ssiv_shock_level | y | se | .0146637902974665 |  |  | [, ] | 30 |
| ssiv_shock_level | y | eff_n_shocks | 29.76343585875201 |  |  | [, ] | 30 |
| ssiv_shock_level | y | fs_f | 171.3008239794486 |  |  | [, ] | 30 |

### esttab 主表：y

|              |     estimate |           se |            p |        ci\_lo |        ci\_hi |            N |
| ------------ | :----------: | :----------: | :----------: | :----------: | :----------: | :----------: |
| y            |   1.80000000 |   0.01466379 |   0.00000000 |   1.77125950 |   1.82874050 |  30.00000000 |

## 诊断与自动规则

| 模板 | 结果变量 | 规则 | 判定 | 规则检验的母题 | 数值 |
|---|---|---|---|---|---|
| ssiv_shock_level | y | eff_n_shocks >= 20 | passed | SSIV-SHOCKS | beta=1.800000002680821; se=0.0146637902974665; eff_n_shocks=29.76343585875201; fs_f=171.3008239794486 |
| ssiv_rotemberg | y | 仅报告 | na | SSIV-SHARES | top5_weight_sum=0.6667234404955428; neg_weight_sum=-0.0044463978065338; top5_list=None; alpha_sum=0.9999999999999998; weighted_iv_beta=1.8000000000001 |
| ssiv_shock_balance | y | joint_p >= 0.10 | passed | SSIV-SHOCKS | joint_p=0.9999999818392653 |

## 台账状态与仍需判断的威胁

- IV-EXCLUSION: 待定；无可自动判定的模板结果
- SSIV-INCOMPLETE-SHARES: 已处理（估计量或设定）；ssiv_shock_level：在 ssaggregate 残差化时控制各地区的基期份额和；不以 pass_rule 判定，不证明识别假设
- SSIV-INFERENCE: 已处理（估计量或设定）；ssiv_shock_level：使用 BHJ 冲击层面的 robust 标准误；以冲击近似独立为条件；不以 pass_rule 判定，不证明识别假设
- SSIV-SHARES: 待定；ssiv_rotemberg[y] na top5_weight_sum=0.66672344, neg_weight_sum=-0.0044463978, top5_list=na, alpha_sum=1, weighted_iv_beta=1.8
- SSIV-SHOCKS: 通过；ssiv_shock_level[y] passed beta=1.8, se=0.01466379, eff_n_shocks=29.763436, fs_f=171.30082; ssiv_shock_balance[y] passed joint_p=0.99999998

通过只指上述统计诊断；未检验的识别假设仍需论证。待定包含缺少数据、未运行、描述性输出或无法判定。
已处理（估计量或设定）只表示已实际运行的主估计量/设定处理了对应问题，处理方式列在各母题状态中；该状态不由 pass_rule 判定，不等于统计检验通过或识别成立。诊断模板的 handled_by_estimator 不生效。
主结果和诊断可能针对不同 estimand（如总体 ATT 与事件时间 0）；不要直接混作同一个效应。
SSIV 单期冲击推断依赖冲击近似独立；有效冲击数通过不证明冲击外生。多工具情形未做全局 AR 判定。
数据检查和数值计算只在 work/ 副本进行，data/ 原件已核对 SHA-256。
平衡检验不把被检验的处理前变量同时作为自身控制变量；其他控制和份额和控制照常保留。
主表由 esttab 的矩阵模式导出，逐项使用模板标准化 CSV 的原始估计、se、p、CI、N；不重新近似计算显著性。完整数值和运行记录见 results/、logs/。
```

### claude / mpdta

| 母题 | 执行前 | 执行后 |
|---|---|---|
| ANY-SPILLOVER | 未解决（当前数据无邻接信息，方案不处理） | 待定；无可自动判定的模板结果 |
| DID-ANTICIPATION | 待补数据（当前仅 first_treat=生效年，无公告日） | 通过；did_cs[lemp] passed att=-0.039951275, att_se=0.012034013, att_p=0.00090061595, pretrend_joint_p=0.16812249, es_coef_by_e=na |
| DID-CONCURRENT | 待补数据（需政策时间线；当前方案未纳入） | 待定；无可自动判定的模板结果 |
| DID-INFERENCE | 待检验（did_cs 已按县聚类；少簇稳健性 did_wildboot 未纳入用户方案） | 待定；无可自动判定的模板结果 |
| DID-PT-PRETEST | 待检验（did_honest；did_bjs 预趋势联合检验） | 未通过；did_bjs[lemp] passed att=-0.027767359, att_se=0.0090891451, pretrend_joint_p=0.27401839; did_honest[lemp] failed breakdown_mbar=0, ci_lo_mbar1=-0.072442519, ci_hi_mbar1=0.038326325 |
| DID-PT-TREND | 待检验（did_cs 预趋势 + did_honest；不证明平行趋势成立） | 未通过；did_cs[lemp] passed att=-0.039951275, att_se=0.012034013, att_p=0.00090061595, pretrend_joint_p=0.16812249, es_coef_by_e=na; did_honest[lemp] failed breakdown_mbar=0, ci_lo_mbar1=-0.072442519, ci_hi_mbar1=0.038326325 |
| DID-SELECTION-TIMING | 未解决（当前数据与三估计量方案无设计层应对） | 待定；无可自动判定的模板结果 |
| DID-TWFE-STAGGERED | 待检验（主 did_cs + 对比 did_bjs 由估计量处理） | 已处理（估计量或设定）；did_cs：用 csdid 分组—时期 ATT 替代交错处理 TWFE 的比较与加权；不以 pass_rule 判定，不证明识别假设 |

输出目录：`${LOCALAPPDATA}\Temp\p2c-execution-3ek_59ub\paper2case_outputs\study`；report SHA-256：`8c0976f37c60acbce43799582895e52e5dee3bc0d08f74184683846e47536c80`。

```markdown
# 分析执行报告

处理组总体 ATT（简单加权）：最低工资政策对青年就业对数 lemp 的平均处理效应，never-treated 县(first_treat=0)作对照；并报告事件时间动态（含事件时间0效应）。

诊断通过 ≠ 识别成立。规则仅检查所列统计量，不证明平行趋势、排他性或冲击外生性。

## 主结果

| 模板 | 结果变量 | 统计量 | 数值 | 标准误 | p | 置信区间 | N |
|---|---|---|---|---|---|---|---|
| did_cs | lemp | att | -.039951275155177 | .0120340127701854 | .0009006159518932 | [-.0635375067742355, -.0163650435361185] | 2500 |
| did_cs | lemp | att_se | .0120340127701854 |  |  | [, ] | 2500 |
| did_cs | lemp | att_p | .0009006159518932 |  |  | [, ] | 2500 |
| did_cs | lemp | pretrend_joint_p | .1681224949238968 |  |  | [, ] | 2500 |
| did_cs | lemp | es_coef_by_e | -.0125109147987771 | .0090594603487007 | .1672857466816753 | [-.0302671308015991, .0052453012040449] | 2500 |
| did_cs | lemp | es_coef_by_e | -.0693826409146197 | .0172694903924675 | .0000587832538871 | [-.1032302201152165, -.035535061714023] | 2500 |
| did_cs | lemp | es_coef_by_e | -.0005630846263852 | .01329164473655 | .9662086830183844 | [-.0266142296053246, .0254880603525542] | 2500 |
| did_cs | lemp | es_coef_by_e | -.024458744971169 | .0142364022105193 | .0857888516915384 | [-.0523615805732132, .0034440906308752] | 2500 |
| did_cs | lemp | es_coef_by_e | -.0199318167892598 | .0118263640580582 | .0919169210449168 | [-.0431110644111128, .0032474308325932] | 2500 |
| did_cs | lemp | es_coef_by_e | -.050957367065195 | .0168934762686781 | .0025580130641874 | [-.0840679721254861, -.0178467620049039] | 2500 |
| did_cs | lemp | es_coef_by_e | -.1372587388894044 | .0364356642876861 | .0001651195080313 | [-.2086713286460615, -.0658461491327473] | 2500 |

### esttab 主表：lemp

|              |     estimate |           se |            p |        ci\_lo |        ci\_hi |            N |
| ------------ | :----------: | :----------: | :----------: | :----------: | :----------: | :----------: |
| lemp         |  -0.03995128 |   0.01203401 |   0.00090062 |  -0.06353751 |  -0.01636504 | 2500.00000000 |

## 诊断与自动规则

| 模板 | 结果变量 | 规则 | 判定 | 规则检验的母题 | 数值 |
|---|---|---|---|---|---|
| did_cs | lemp | pretrend_joint_p >= 0.10 | passed | DID-PT-TREND, DID-ANTICIPATION | att=-0.039951275155177; att_se=0.0120340127701854; att_p=0.0009006159518932; pretrend_joint_p=0.1681224949238968; es_coef_by_e=None |
| did_bjs | lemp | pretrend_joint_p >= 0.10 | passed | DID-PT-TREND, DID-PT-PRETEST | att=-0.0277673586095185; att_se=0.0090891450711942; pretrend_joint_p=0.2740183915820777 |
| did_honest | lemp | breakdown_mbar >= 1 | failed | DID-PT-TREND, DID-PT-PRETEST | breakdown_mbar=0.0; ci_lo_mbar1=-0.0724425187438132; ci_hi_mbar1=0.0383263251802199 |

## 台账状态与仍需判断的威胁

- ANY-SPILLOVER: 待定；无可自动判定的模板结果
- DID-ANTICIPATION: 通过；did_cs[lemp] passed att=-0.039951275, att_se=0.012034013, att_p=0.00090061595, pretrend_joint_p=0.16812249, es_coef_by_e=na
- DID-CONCURRENT: 待定；无可自动判定的模板结果
- DID-INFERENCE: 待定；无可自动判定的模板结果
- DID-PT-PRETEST: 未通过；did_bjs[lemp] passed att=-0.027767359, att_se=0.0090891451, pretrend_joint_p=0.27401839; did_honest[lemp] failed breakdown_mbar=0, ci_lo_mbar1=-0.072442519, ci_hi_mbar1=0.038326325
- DID-PT-TREND: 未通过；did_cs[lemp] passed att=-0.039951275, att_se=0.012034013, att_p=0.00090061595, pretrend_joint_p=0.16812249, es_coef_by_e=na; did_honest[lemp] failed breakdown_mbar=0, ci_lo_mbar1=-0.072442519, ci_hi_mbar1=0.038326325
- DID-SELECTION-TIMING: 待定；无可自动判定的模板结果
- DID-TWFE-STAGGERED: 已处理（估计量或设定）；did_cs：用 csdid 分组—时期 ATT 替代交错处理 TWFE 的比较与加权；不以 pass_rule 判定，不证明识别假设

通过只指上述统计诊断；未检验的识别假设仍需论证。待定包含缺少数据、未运行、描述性输出或无法判定。
已处理（估计量或设定）只表示已实际运行的主估计量/设定处理了对应问题，处理方式列在各母题状态中；该状态不由 pass_rule 判定，不等于统计检验通过或识别成立。诊断模板的 handled_by_estimator 不生效。
主结果和诊断可能针对不同 estimand（如总体 ATT 与事件时间 0）；不要直接混作同一个效应。
SSIV 单期冲击推断依赖冲击近似独立；有效冲击数通过不证明冲击外生。多工具情形未做全局 AR 判定。
数据检查和数值计算只在 work/ 副本进行，data/ 原件已核对 SHA-256。
平衡检验不把被检验的处理前变量同时作为自身控制变量；其他控制和份额和控制照常保留。
主表由 esttab 的矩阵模式导出，逐项使用模板标准化 CSV 的原始估计、se、p、CI、N；不重新近似计算显著性。完整数值和运行记录见 results/、logs/。
```

### claude / ssiv

| 母题 | 执行前 | 执行后 |
|---|---|---|
| ANY-MISSING-INTERCEPT | 未解决（结论限定，非检验项） | 待定；无可自动判定的模板结果 |
| IV-WEAK | 待检验（主模板处理，待运行） | 待定；无可自动判定的模板结果 |
| SSIV-INCOMPLETE-SHARES | 待检验（主模板处理，待运行） | 已处理（估计量或设定）；ssiv_shock_level：在 ssaggregate 残差化时控制各地区的基期份额和；不以 pass_rule 判定，不证明识别假设 |
| SSIV-INFERENCE | 待检验（主模板处理，待运行） | 已处理（估计量或设定）；ssiv_shock_level：使用 BHJ 冲击层面的 robust 标准误；以冲击近似独立为条件；不以 pass_rule 判定，不证明识别假设 |
| SSIV-MECHANICAL | 未解决（模板未实现，待补） | 待定；无可自动判定的模板结果 |
| SSIV-SHARES | 待检验（Rotemberg 可跑）；预趋势待补数据 | 待定；ssiv_rotemberg[y] na top5_weight_sum=0.66704191, neg_weight_sum=-0.0044574448, top5_list=na, alpha_sum=1, weighted_iv_beta=1.8 |
| SSIV-SHOCKS | 待检验 | 通过；ssiv_shock_level[y] passed beta=1.8, se=0.014308668, eff_n_shocks=29.763436, fs_f=169.87454; ssiv_shock_balance[y] passed joint_p=0.99999998 |

输出目录：`${LOCALAPPDATA}\Temp\p2c-execution-ci5o7iu6\paper2case_outputs\study`；report SHA-256：`a15adea9a0d4e65fdb1f640a3595e972da980bf21c1c341d06995e7eb9157cbc`。

```markdown
# 分析执行报告

模拟演示下的 shift-share IV（2SLS）估计：以地区基期行业就业份额 share 加权外部行业冲击 g 构成的工具，识别地区就业调整 d 对结果 y 的（跨地区相对）因果效应；通过 BHJ 冲击层面等价回归给出与 AKM 一致的推断。属 LATE/相对暴露效应，非总体或一般均衡效应；不作实证结论。

诊断通过 ≠ 识别成立。规则仅检查所列统计量，不证明平行趋势、排他性或冲击外生性。

## 主结果

| 模板 | 结果变量 | 统计量 | 数值 | 标准误 | p | 置信区间 | N |
|---|---|---|---|---|---|---|---|
| ssiv_shock_level | y | beta | 1.799999992383587 | .0143086682931335 | 0 | [1.771955517862315, 1.828044466904859] | 30 |
| ssiv_shock_level | y | se | .0143086682931335 |  |  | [, ] | 30 |
| ssiv_shock_level | y | eff_n_shocks | 29.76343585875201 |  |  | [, ] | 30 |
| ssiv_shock_level | y | fs_f | 169.8745404468231 |  |  | [, ] | 30 |

### esttab 主表：y

|              |     estimate |           se |            p |        ci\_lo |        ci\_hi |            N |
| ------------ | :----------: | :----------: | :----------: | :----------: | :----------: | :----------: |
| y            |   1.79999999 |   0.01430867 |   0.00000000 |   1.77195552 |   1.82804447 |  30.00000000 |

## 诊断与自动规则

| 模板 | 结果变量 | 规则 | 判定 | 规则检验的母题 | 数值 |
|---|---|---|---|---|---|
| ssiv_shock_level | y | eff_n_shocks >= 20 | passed | SSIV-SHOCKS | beta=1.799999992383587; se=0.0143086682931335; eff_n_shocks=29.76343585875201; fs_f=169.8745404468231 |
| ssiv_rotemberg | y | 仅报告 | na | SSIV-SHARES | top5_weight_sum=0.6670419141219444; neg_weight_sum=-0.0044574448283026; top5_list=None; alpha_sum=0.9999999999999998; weighted_iv_beta=1.79999999999989 |
| ssiv_shock_balance | y | joint_p >= 0.10 | passed | SSIV-SHOCKS | joint_p=0.9999999818392653 |

## 台账状态与仍需判断的威胁

- ANY-MISSING-INTERCEPT: 待定；无可自动判定的模板结果
- IV-WEAK: 待定；无可自动判定的模板结果
- SSIV-INCOMPLETE-SHARES: 已处理（估计量或设定）；ssiv_shock_level：在 ssaggregate 残差化时控制各地区的基期份额和；不以 pass_rule 判定，不证明识别假设
- SSIV-INFERENCE: 已处理（估计量或设定）；ssiv_shock_level：使用 BHJ 冲击层面的 robust 标准误；以冲击近似独立为条件；不以 pass_rule 判定，不证明识别假设
- SSIV-MECHANICAL: 待定；无可自动判定的模板结果
- SSIV-SHARES: 待定；ssiv_rotemberg[y] na top5_weight_sum=0.66704191, neg_weight_sum=-0.0044574448, top5_list=na, alpha_sum=1, weighted_iv_beta=1.8
- SSIV-SHOCKS: 通过；ssiv_shock_level[y] passed beta=1.8, se=0.014308668, eff_n_shocks=29.763436, fs_f=169.87454; ssiv_shock_balance[y] passed joint_p=0.99999998

通过只指上述统计诊断；未检验的识别假设仍需论证。待定包含缺少数据、未运行、描述性输出或无法判定。
已处理（估计量或设定）只表示已实际运行的主估计量/设定处理了对应问题，处理方式列在各母题状态中；该状态不由 pass_rule 判定，不等于统计检验通过或识别成立。诊断模板的 handled_by_estimator 不生效。
主结果和诊断可能针对不同 estimand（如总体 ATT 与事件时间 0）；不要直接混作同一个效应。
SSIV 单期冲击推断依赖冲击近似独立；有效冲击数通过不证明冲击外生。多工具情形未做全局 AR 判定。
数据检查和数值计算只在 work/ 副本进行，data/ 原件已核对 SHA-256。
平衡检验不把被检验的处理前变量同时作为自身控制变量；其他控制和份额和控制照常保留。
主表由 esttab 的矩阵模式导出，逐项使用模板标准化 CSV 的原始估计、se、p、CI、N；不重新近似计算显著性。完整数值和运行记录见 results/、logs/。
```

## Failures

Claude mpdta 首次补跑耗时1309.468秒（方案716.453、执行593.015），执行未完成。方案把 BJS horizons 写成整数2；原参数字典校验未拒绝，渲染器随后报 int object is not iterable。现已在 AnalysisPlan 与渲染器共用的参数校验中要求非空整数数组，list_diagnostics 同时公开类型提示；未把标量2静默解释为某个窗口。保留完整检索与台账，只对方案作有明确错误依据的结构修正，再续跑执行阶段。原失败执行的耗时计入累计列。

补跑还发现验收摘要中的 required_execution_calls_observed 被循环变量覆盖成了单个任务结果。现使用独立的布尔判定，明确要求 render/run/check 三种真实工具均出现；已有完整运行依据原始工具调用重新核对，不重新调用 LLM 或 Stata。

本轮未出现新的限额拒绝。前一轮的429失败记录保留为历史；不计作本次代码失败。

## Deviations

Codex 两例按审查要求仅重判已有结果；没有重新运行 native LLM 或 Stata。独立 pytest 集成用例仍会在隔离目录验证真实 Stata。

Claude mpdta 的 BJS horizons 修正为[0,1,2]，Codex 为[0,1]。两端的 CS 主结果可以按同一设定核对，但 BJS 的事件期平均目标不同，不能把数值差异归因于客户端。

SSIV 两端的输入文件逐字节一致，点估计均为1.8；Codex 主设定额外控制x0，Claude未添加该控制，因此标准误和Rotemberg权重略有差别。完整输入指纹和参数对照见 T09_fix_inputs.json。


## Open questions

无。

## How to verify

```powershell
Set-Location -LiteralPath '.'
& '.\.venv\Scripts\python.exe' -m pytest -q
& '.\.venv\Scripts\python.exe' -m p2c stata demo --runtime claude --scenario mpdta
& '.\.venv\Scripts\python.exe' -m p2c stata demo --runtime claude --scenario ssiv
```

成功演示会按状态续跑，重复请求不再收费；原始证据与完整工具日志仅留在本地 cache，不随报告再分发 CCIE 内容。

只读规格 SHA-256：

```json
{
  "docs/PLAN_v1.md": "e9f5001b843df72a3899be37ad99d43079b060ccab439ea65fae2c1524bd1ded",
  "specs/diagnostics_v1.yaml": "7af4b92402d2b16f307080b6f07fbfb60db3b1f50ecb3c67e02e9c9e0507b8b6",
  "specs/threat_taxonomy_v1.yaml": "57a7a240a5832dcd0e553f398b913d03d99795492f55e9cdde39ed624c7b9ac8"
}
```

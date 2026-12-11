> 这是 T09 初次交付的历史记录；最新状态语义、双端演示与补测结果见 [T09-fix 报告](T09_fix_motif_status.md)。

# T09 执行层接入 Skill

## Done

已处理 reviews/T07_review.md；复核 reviews/T08_review.md 的 AR 与参数要求。审查方文件先以独立提交 `818f41c` 保存，message 为 `docs: T07 review, T10 prompt, classic methods draft`。

实现完成；端到端验收目前为 Codex 2/2、Claude 0/2。Claude 订阅额度拒绝，尚不能将 T09 全部验收标为通过。未开始 T10。

- AnalysisPlan 校验 design/模板、所需角色、必填参数、母题在实际台账中且受模板覆盖；拒绝未实现模板、重复任务、未知参数与未支持的权重。已导出 specs/schemas/AnalysisPlan.json。
- 新增 list_diagnostics、render_do_files、run_stata、check_results；检索工具保持薄封装。list_diagnostics 直接提供完整 schema 和可接受参数，兼容本机 Codex 无文件读取接口的情况。
- Skill 增加步骤7–9与确认④⑤；普通对话每次确认均等待用户。只对进入台账或判断依据的卡调用 get_card，同卡不重复获取。
- data/ 原件用 SHA-256 核对，转换在 work/ 副本进行；仅执行未修改的登记脚本。结果绑定 plan、输入、脚本与运行指纹，缺失/错误/过期 CSV 不得成为通过。
- 支持多个 outcome 的独立脚本和 CSV；单期横截面不会调用需要多期的 xtdescribe；SSIV 单期主分析核对单位唯一性与声明的冲击期。

## Stats

```text
........................................................................ [ 18%]
........................................................................ [ 36%]
........................................................................ [ 54%]
........................................................................ [ 72%]
........................................................................ [ 90%]
........................................                                 [100%]
400 passed in 67.21s (0:01:07)
```

LLM usage 由158增至170，本轮12个网关事件；CLIRateLimit=2, ValidationError=2, success=8。没有通过模型替换规避限额，也没有重跑抽取或评测全量。

| 运行时 | 场景 | 结果 | 草稿/结构修正＋最终执行（秒） | 含先前尝试的累计耗时（秒） | 最终执行阶段（秒） |
|---|---|---|---:|---:|---:|
| codex | mpdta | completed | 474.124 | 698.921 | 107.75 |
| codex | ssiv | completed | 461.907 | 651.047 | 101.297 |
| claude | mpdta | failed | 118.515 | — | — |
| claude | ssiv | not_run_quota_blocked | — | — | — |

计时排除 CLI 版本探测；累计列包括原始草稿、一次方案结构修正、失败执行、已成功的初次执行，以及补齐 esttab 后的最终执行，排除人工排查间隔。native 耗时为实际调用；已完成的 Stata 任务可按指纹复用。每次 native 调用超时上限1200秒；多阶段总耗时单独报告，不将它混为单次调用上限。

### Claude 查询耗时对照

同一 retro-institutions 想法、截止年2000和排除别名列表，provider使用账号默认模型；只执行审查步骤1–6。

| 版本 | 完成状态 | 实际秒数 | get_card 调用数 |
|---|---|---:|---:|
| 修改前（T07） | completed | 499.312 | 5 |
| 修改后（T09） | failed：CLIRateLimit | 436.656 | 4（中断前已发出） |

修改后这次没有成功完成，不能据秒数差计算加速比或声称优化有效。新增执行工具也改变了工具目录；需要额度恢复后补成功对照。原始计时见 T09_query_after.json，原始调用日志仅保存在 cache/。

## Samples

下列台账状态和 report.md 全文来自真实执行产物。状态‘通过’只指列出的统计规则；没有改变 severity，也没有认证识别假设。主结果和敏感性分析的 estimand 分别标注。

### codex / mpdta

输出目录：`${LOCALAPPDATA}\Temp\p2c-execution-8bytbzye\paper2case_outputs\study`。report SHA-256：`0579ff0f6178aa8171f152ff86ece0b3bd77194bff0eda66394d945e5370aa5c`。

原始检索、核验证据与四个确认选择在本地缓存；query/ledger/plan/data_request 由结构化传输适配层落盘。真实 run_stata/check_results 完成计算、台账回填和报告生成，不将适配层写文件算作 Codex 原生文件工具写入。

| 母题 | 执行前状态 | 执行后状态与数值 |
|---|---|---|
| DID-CONTROL-CHOICE | 待补数据 | 待定；无可自动判定的模板结果 |
| DID-INFERENCE | 待检验 | 待定；无可自动判定的模板结果 |
| DID-MEASUREMENT | 待补数据 | 待定；无可自动判定的模板结果 |
| DID-PT-TREND | 待检验 | 未通过；did_cs[lemp] passed att=-0.039951275, att_se=0.012034013, att_p=0.00090061595, pretrend_joint_p=0.16812249, es_coef_by_e=na; did_honest[lemp] failed breakdown_mbar=0, ci_lo_mbar1=-0.072442519, ci_hi_mbar1=0.038326325 |
| DID-TWFE-STAGGERED | 待检验 | 通过；did_cs[lemp] passed att=-0.039951275, att_se=0.012034013, att_p=0.00090061595, pretrend_joint_p=0.16812249, es_coef_by_e=na; did_bjs[lemp] passed att=-0.041651038, att_se=0.013633718, pretrend_joint_p=0.27401839 |

| Stata任务 | 进程/日志状态 | 最终执行是否复用 | 原始计算秒 |
|---|---|---|---:|
| setup | passed | False | 2.387 |
| datacheck | passed | True | 0.973 |
| did_cs | passed | False | 6.793 |
| did_bjs | passed | True | 3.616 |
| did_honest | passed | True | 31.785 |

#### report.md 全文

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

| 模板 | 结果变量 | 规则 | 判定 | 数值 |
|---|---|---|---|---|
| did_cs | lemp | pretrend_joint_p >= 0.10 | passed | att=-0.039951275155177; att_se=0.0120340127701854; att_p=0.0009006159518932; pretrend_joint_p=0.1681224949238968; es_coef_by_e=None |
| did_bjs | lemp | pretrend_joint_p >= 0.10 | passed | att=-0.0416510379142778; att_se=0.0136337176067913; pretrend_joint_p=0.2740183915820777 |
| did_honest | lemp | breakdown_mbar >= 1 | failed | breakdown_mbar=0.0; ci_lo_mbar1=-0.0724425187438132; ci_hi_mbar1=0.0383263251802199 |

## 台账状态与仍需判断的威胁

- DID-CONTROL-CHOICE: 待定；无可自动判定的模板结果
- DID-INFERENCE: 待定；无可自动判定的模板结果
- DID-MEASUREMENT: 待定；无可自动判定的模板结果
- DID-PT-TREND: 未通过；did_cs[lemp] passed att=-0.039951275, att_se=0.012034013, att_p=0.00090061595, pretrend_joint_p=0.16812249, es_coef_by_e=na; did_honest[lemp] failed breakdown_mbar=0, ci_lo_mbar1=-0.072442519, ci_hi_mbar1=0.038326325
- DID-TWFE-STAGGERED: 通过；did_cs[lemp] passed att=-0.039951275, att_se=0.012034013, att_p=0.00090061595, pretrend_joint_p=0.16812249, es_coef_by_e=na; did_bjs[lemp] passed att=-0.041651038, att_se=0.013633718, pretrend_joint_p=0.27401839

通过只指上述统计诊断；未检验的识别假设仍需论证。待定包含缺少数据、未运行、描述性输出或无法判定。
主结果和诊断可能针对不同 estimand（如总体 ATT 与事件时间 0）；不要直接混作同一个效应。
SSIV 单期冲击推断依赖冲击近似独立；有效冲击数通过不证明冲击外生。多工具情形未做全局 AR 判定。
数据检查和数值计算只在 work/ 副本进行，data/ 原件已核对 SHA-256。
平衡检验不把被检验的处理前变量同时作为自身控制变量；其他控制和份额和控制照常保留。
主表由 esttab 的矩阵模式导出，逐项使用模板标准化 CSV 的原始估计、se、p、CI、N；不重新近似计算显著性。完整数值和运行记录见 results/、logs/。
```

### codex / ssiv

输出目录：`${LOCALAPPDATA}\Temp\p2c-execution-fgtlpj4e\paper2case_outputs\study`。report SHA-256：`51ca7699792597f62b45c3e7f91b62a95a764bc7494bb14c5c97434fb59b161c`。

原始检索、核验证据与四个确认选择在本地缓存；query/ledger/plan/data_request 由结构化传输适配层落盘。真实 run_stata/check_results 完成计算、台账回填和报告生成，不将适配层写文件算作 Codex 原生文件工具写入。

| 母题 | 执行前状态 | 执行后状态与数值 |
|---|---|---|
| IV-EXCLUSION | 未解决 | 待定；无可自动判定的模板结果 |
| SSIV-INCOMPLETE-SHARES | 待检验 | 通过；ssiv_shock_level[y] passed beta=1.8, se=0.01466379, eff_n_shocks=29.763436, fs_f=171.30082 |
| SSIV-INFERENCE | 待检验；近似独立为用户声明 | 通过；ssiv_shock_level[y] passed beta=1.8, se=0.01466379, eff_n_shocks=29.763436, fs_f=171.30082 |
| SSIV-SHARES | 权重待检验；预趋势待补数据 | 待定；ssiv_rotemberg[y] na top5_weight_sum=0.66672344, neg_weight_sum=-0.0044463978, top5_list=na, alpha_sum=1, weighted_iv_beta=1.8 |
| SSIV-SHOCKS | 待检验；外生性未解决 | 通过；ssiv_shock_level[y] passed beta=1.8, se=0.01466379, eff_n_shocks=29.763436, fs_f=171.30082; ssiv_shock_balance[y] passed joint_p=0.99999998 |

| Stata任务 | 进程/日志状态 | 最终执行是否复用 | 原始计算秒 |
|---|---|---|---:|
| setup | passed | False | 2.318 |
| datacheck | passed | True | 2.568 |
| ssiv_shock_level | passed | False | 6.259 |
| ssiv_rotemberg | passed | True | 3.37 |
| ssiv_shock_balance | passed | True | 6.671 |

#### report.md 全文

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

| 模板 | 结果变量 | 规则 | 判定 | 数值 |
|---|---|---|---|---|
| ssiv_shock_level | y | eff_n_shocks >= 20 | passed | beta=1.800000002680821; se=0.0146637902974665; eff_n_shocks=29.76343585875201; fs_f=171.3008239794486 |
| ssiv_rotemberg | y | 仅报告 | na | top5_weight_sum=0.6667234404955428; neg_weight_sum=-0.0044463978065338; top5_list=None; alpha_sum=0.9999999999999998; weighted_iv_beta=1.8000000000001 |
| ssiv_shock_balance | y | joint_p >= 0.10 | passed | joint_p=0.9999999818392653 |

## 台账状态与仍需判断的威胁

- IV-EXCLUSION: 待定；无可自动判定的模板结果
- SSIV-INCOMPLETE-SHARES: 通过；ssiv_shock_level[y] passed beta=1.8, se=0.01466379, eff_n_shocks=29.763436, fs_f=171.30082
- SSIV-INFERENCE: 通过；ssiv_shock_level[y] passed beta=1.8, se=0.01466379, eff_n_shocks=29.763436, fs_f=171.30082
- SSIV-SHARES: 待定；ssiv_rotemberg[y] na top5_weight_sum=0.66672344, neg_weight_sum=-0.0044463978, top5_list=na, alpha_sum=1, weighted_iv_beta=1.8
- SSIV-SHOCKS: 通过；ssiv_shock_level[y] passed beta=1.8, se=0.01466379, eff_n_shocks=29.763436, fs_f=171.30082; ssiv_shock_balance[y] passed joint_p=0.99999998

通过只指上述统计诊断；未检验的识别假设仍需论证。待定包含缺少数据、未运行、描述性输出或无法判定。
主结果和诊断可能针对不同 estimand（如总体 ATT 与事件时间 0）；不要直接混作同一个效应。
SSIV 单期冲击推断依赖冲击近似独立；有效冲击数通过不证明冲击外生。多工具情形未做全局 AR 判定。
数据检查和数值计算只在 work/ 副本进行，data/ 原件已核对 SHA-256。
平衡检验不把被检验的处理前变量同时作为自身控制变量；其他控制和份额和控制照常保留。
主表由 esttab 的矩阵模式导出，逐项使用模板标准化 CSV 的原始估计、se、p、CI、N；不重新近似计算显著性。完整数值和运行记录见 results/、logs/。
```

### claude / mpdta

状态：failed。LLM request failed after 1 attempts (f219a359e514): CLIRateLimit

无成功执行后的台账和 report.md；不以其他运行时或本地集成测试代替。

### claude / ssiv

状态：not_run_quota_blocked。因同一 Claude 五小时额度已被明确拒绝，未再发起 SSIV 请求。

无成功执行后的台账和 report.md；不以其他运行时或本地集成测试代替。

## Failures

1. Claude 的 mpdta 草稿在118.515秒时因429中断；查询计时试验在436.656秒时同样被限额拒绝。原生 rate_limit_event 给出 five_hour/rejected、org_level_disabled，重置为2026-11-15 21:30（Asia/Shanghai）。未再消耗请求尝试同一额度下的 SSIV，也未把中断计为1200秒超时。
2. 初版 Codex 无法读取新增格式引用，方案 JSON 结构不合格。保留两个原始失败事件，只对方案做一次结构修正；检索、QuerySpec、台账和来源没有重做。现将准确 schema 通过工具返回，修复前的已完成检索可用于明确记录的一次方案修正。
3. 首次 mpdta 执行被原生 MCP 审批拒绝（requires approval；policy=never），首次 SSIV 执行则把辅助表 basename 误解为研究根目录路径。修复前分别69.484秒和66.984秒，结果均未计为成功。辅助表现在支持 data/ 内的 basename 或明确相对路径，仍拒绝越界。
4. 按官方配置对执行演示进程中的 paper2case.run_stata 单独设置 approval_mode=approve；保持原始工具注释，不把执行器伪装成只读工具。普通查询没有这一预授权；未改动用户全局权限配置或宿主管理策略。依据：[官方 MCP 配置](https://learn.chatgpt.com/docs/extend/mcp?surface=cli)、[配置参考](https://learn.chatgpt.com/docs/config-file/config-reference)。
5. 真实 SSIV 集成测试发现单期 time 列会使 xtdescribe 报 r(459)，现只在多期面板调用；平衡检验若主控制中含被检验变量，会机械地剔除其变化，现对平衡回归去掉自身控制，保留其他控制与份额和。已用包含 x0 主控制的真实 Stata 用例复核，不改变主估计的控制集合。

## Deviations

- Claude 两例、成功的前后耗时对照未完成，等待订阅额度恢复；报告明确保留这三项验收缺口。
- 演示分为审查/方案和数据接入/执行两个 native 调用，中间由适配层模拟用户按清单放入数据；普通产品交互仍保留五个确认点。Codex 本机文件策略限制通过已获审查接受的结构化传输适配层处理，没有执行模型生成的任意代码。
- 主表使用 esttab 矩阵模式，将标准化 CSV 的实际 estimate、se、p、CI、N 原值排版，避免重新近似推断。estout 来自作者仓库固定提交80cbefd8471650096ca7b5a67484fa2b845dce7a，实装版本3.34，仅安装到项目 cache/stata/ado/plus；记录见 T09_estout.json。语法依据：[作者 esttab 帮助](https://github.com/benjann/estout/blob/80cbefd8471650096ca7b5a67484fa2b845dce7a/esttab.hlp)。
- SSIV v1 自动主流程使用单期地区数据、长份额和单期冲击；本轮未混入多期预趋势数据，不将缺面板的预趋势声称为通过。非模板结果不参加自动判定。

## Open questions

1. 额度恢复后继续当前 T09，补 Claude 的 mpdta/SSIV 与成功查询耗时对照；当前不能宣布双端验收全部完成。

## How to verify

```powershell
Set-Location -LiteralPath '.'
& '.\.venv\Scripts\python.exe' -m pytest -q
& '.\.venv\Scripts\python.exe' -m p2c stata demo --runtime codex --scenario mpdta --dry-run
& '.\.venv\Scripts\python.exe' -m p2c stata demo --runtime codex --scenario ssiv
# 额度恢复后补测；无需更换模型或提供密钥。
& '.\.venv\Scripts\python.exe' -m p2c stata demo --runtime claude --scenario mpdta
& '.\.venv\Scripts\python.exe' -m p2c stata demo --runtime claude --scenario ssiv
```

完整运行摘要：T09_demo_*.json；完整数值、日志和输入指纹在各输出目录。已有成功演示按状态续跑，不重复调用 LLM。usage 中两条旧执行请求虽然结构化返回成功，但产品运行状态为 incomplete；不能用网关 success 代替端到端成功。

只读规格 SHA-256：

```json
{
  "docs/PLAN_v1.md": "e9f5001b843df72a3899be37ad99d43079b060ccab439ea65fae2c1524bd1ded",
  "specs/diagnostics_v1.yaml": "0c1d26285367defe694ccab1336c71a238484b0b8c17c8063e018124df4713fb",
  "specs/threat_taxonomy_v1.yaml": "57a7a240a5832dcd0e553f398b913d03d99795492f55e9cdde39ed624c7b9ac8"
}
```

运行到 T09 后停止；T10 仅在用户明确说‘执行 T10’时启动。

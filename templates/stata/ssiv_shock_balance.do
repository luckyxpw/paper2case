version 17
{{begin}}
{{ssiv_exposure_commands}}
ssaggregate {{predetermined_vars}}, n({{shock_id}}) s({{share_var}}) l({{unit}}) sfilename("{{shares_work}}") controls("_p2c_share_sum {{controls}}")
merge 1:1 {{shock_id}} using "{{shocks_work}}", assert(match) nogen
local _p2c_models
local _p2c_hypotheses
local j=0
foreach variable of varlist {{predetermined_vars}} {
    local ++j
    quietly regress `variable' {{shock_var}} [aw=s_n]
    estimates store _p2c_sbal`j'
    local _p2c_models `_p2c_models' _p2c_sbal`j'
    local _p2c_hypotheses `_p2c_hypotheses' ([_p2c_sbal`j'_mean]{{shock_var}}=0)
}
suest `_p2c_models', vce(robust)
if `j'==1 local _p2c_hypotheses = subinstr("`_p2c_hypotheses'","_p2c_sbal1_mean","mean",.)
test `_p2c_hypotheses'
post _p2c ("ssiv_shock_balance") ("joint_p") (r(p)) (.) (.) (.) (.) (e(N)) ("joint shock-level robust balance test; independent shocks")
{{finish}}

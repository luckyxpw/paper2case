version 17
{{begin}}
local _p2c_models
local _p2c_hypotheses
local j=0
foreach variable of varlist {{predetermined_vars}} {
    local ++j
    quietly regress `variable' {{instrument}} {{controls}} {{factor_fe}}
    estimates store _p2c_bal`j'
    local _p2c_models `_p2c_models' _p2c_bal`j'
    foreach instrument of varlist {{instrument}} {
        local _p2c_hypotheses `_p2c_hypotheses' ([_p2c_bal`j'_mean]`instrument'=0)
    }
}
suest `_p2c_models', vce(cluster {{cluster}})
if `j'==1 local _p2c_hypotheses = subinstr("`_p2c_hypotheses'","_p2c_bal1_mean","mean",.)
test `_p2c_hypotheses'
scalar _p2c_joint = r(p)
scalar _p2c_sig = 0
forvalues k=1/`j' {
    local _p2c_equation "_p2c_bal`k'_mean"
    if `j'==1 local _p2c_equation "mean"
    test [`_p2c_equation']: {{instrument}}
    scalar _p2c_sig = _p2c_sig + (r(p)<.10)
}
post _p2c ("iv_balance") ("joint_p") (_p2c_joint) (.) (.) (.) (.) (e(N)) ("cluster-robust joint SUEST Wald test; native factor FEs")
post _p2c ("iv_balance") ("n_vars") (`j') (.) (.) (.) (.) (e(N)) ("")
post _p2c ("iv_balance") ("n_sig_10pct") (_p2c_sig) (.) (.) (.) (.) (e(N)) ("")
{{finish}}

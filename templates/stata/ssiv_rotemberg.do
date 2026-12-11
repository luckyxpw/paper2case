version 17
{{begin}}
{{ssiv_exposure_commands}}
{{rotemberg_reshape_commands}}
bartik_weight, y({{outcome}}) x({{endog}}) z(`_p2c_share_list') weightstub(`_p2c_shock_list') controls(_p2c_share_sum {{controls}})
matrix _p2c_alpha = r(alpha)
matrix _p2c_share_beta = r(beta)
mata: st_numscalar("_p2c_alpha_sum", sum(st_matrix("_p2c_alpha")))
mata: st_numscalar("_p2c_weighted_beta", (st_matrix("_p2c_alpha")'*st_matrix("_p2c_share_beta"))[1,1])
assert abs(_p2c_alpha_sum-1)<1e-8
preserve
clear
svmat double _p2c_alpha, names(_p2c_a)
generate long _p2c_index = _n
generate double _p2c_abs = abs(_p2c_a1)
quietly summarize _p2c_a1 if _p2c_a1<0, meanonly
scalar _p2c_negative = cond(r(N)>0,r(sum),0)
gsort -_p2c_abs
quietly summarize _p2c_a1 in 1/5, meanonly
scalar _p2c_top5 = r(sum)
local _p2c_toplist
forvalues j=1/5 {
    local k = _p2c_index[`j']
    local id : word `k' of `_p2c_shock_ids'
    local alpha = _p2c_a1[`j']
    local _p2c_toplist `_p2c_toplist' `id':`alpha';
}
restore
post _p2c ("ssiv_rotemberg") ("top5_weight_sum") (_p2c_top5) (.) (.) (.) (.) (_N) ("signed sum of five largest absolute weights")
post _p2c ("ssiv_rotemberg") ("neg_weight_sum") (_p2c_negative) (.) (.) (.) (.) (_N) ("signed sum of negative Rotemberg weights")
post _p2c ("ssiv_rotemberg") ("top5_list") (.) (.) (.) (.) (.) (_N) ("`_p2c_toplist'")
post _p2c ("ssiv_rotemberg") ("alpha_sum") (_p2c_alpha_sum) (.) (.) (.) (.) (_N) ("internal weight identity")
post _p2c ("ssiv_rotemberg") ("weighted_iv_beta") (_p2c_weighted_beta) (.) (.) (.) (.) (_N) ("Rotemberg-weighted just-identified IV estimates")
{{finish}}

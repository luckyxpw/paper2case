version 17
{{begin}}
{{ssiv_exposure_commands}}
xtset {{unit}} {{time}}
* Declared exposure period {{exposure_period}} is strictly after the pre-period.
generate double _p2c_pre_delta = D.{{outcome}}
keep if {{time}}=={{pre_period}}
reghdfe _p2c_pre_delta _p2c_z _p2c_share_sum {{controls}}, {{absorb_option}} vce(cluster {{cluster}})
scalar _p2c_p = 2*ttail(e(df_r),abs(_b[_p2c_z]/_se[_p2c_z]))
post _p2c ("ssiv_pretrend") ("pre_coef") (_b[_p2c_z]) (_se[_p2c_z]) (scalar(_p2c_p)) (.) (.) (e(N)) ("outcome change strictly before exposure; user-specified pre_period")
post _p2c ("ssiv_pretrend") ("pre_p") (scalar(_p2c_p)) (.) (.) (.) (.) (e(N)) ("")
{{finish}}

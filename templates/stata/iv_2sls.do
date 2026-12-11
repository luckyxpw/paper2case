version 17
{{begin}}
reghdfe {{outcome}} {{endog}} {{controls}}, {{absorb_option}} vce(cluster {{cluster}})
scalar _p2c_ols = _b[{{endog}}]
reghdfe {{endog}} {{instrument}} {{controls}}, {{absorb_option}} vce(cluster {{cluster}})
scalar _p2c_fs = _b[{{first_instrument}}]
reghdfe {{outcome}} {{instrument}} {{controls}}, {{absorb_option}} vce(cluster {{cluster}})
scalar _p2c_rf = _b[{{first_instrument}}]
ivreghdfe {{outcome}} {{controls}} ({{endog}}={{instrument}}), {{iv_absorb_option}} cluster({{cluster}})
scalar _p2c_p = 2*normal(-abs(_b[{{endog}}]/_se[{{endog}}]))
post _p2c ("iv_2sls") ("beta_2sls") (_b[{{endog}}]) (_se[{{endog}}]) (_p2c_p) (_b[{{endog}}]-invnormal(.975)*_se[{{endog}}]) (_b[{{endog}}]+invnormal(.975)*_se[{{endog}}]) (e(N)) ("cluster-robust; first-stage/RF coefficient uses first listed excluded IV")
post _p2c ("iv_2sls") ("se_2sls") (_se[{{endog}}]) (.) (.) (.) (.) (e(N)) ("")
post _p2c ("iv_2sls") ("beta_ols") (_p2c_ols) (.) (.) (.) (.) (e(N)) ("")
post _p2c ("iv_2sls") ("fs_coef") (_p2c_fs) (.) (.) (.) (.) (e(N)) ("")
post _p2c ("iv_2sls") ("rf_coef") (_p2c_rf) (.) (.) (.) (.) (e(N)) ("")
post _p2c ("iv_2sls") ("kp_f") (e(widstat)) (.) (.) (.) (.) (e(N)) ("")
{{finish}}

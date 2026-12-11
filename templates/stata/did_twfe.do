version 17
{{begin}}
reghdfe {{outcome}} {{treat}} {{controls}}, absorb({{unit}} {{time}}) vce(cluster {{cluster}})
scalar _p2c_b = _b[{{treat}}]
scalar _p2c_se = _se[{{treat}}]
scalar _p2c_p = 2*ttail(e(df_r),abs(_p2c_b/_p2c_se))
post _p2c ("did_twfe") ("beta") (_p2c_b) (_p2c_se) (_p2c_p) (_p2c_b-invttail(e(df_r),.025)*_p2c_se) (_p2c_b+invttail(e(df_r),.025)*_p2c_se) (e(N)) ("TWFE benchmark; not the preferred staggered-adoption estimator")
post _p2c ("did_twfe") ("se") (_p2c_se) (.) (.) (.) (.) (e(N)) ("")
post _p2c ("did_twfe") ("p") (_p2c_p) (.) (.) (.) (.) (e(N)) ("")
post _p2c ("did_twfe") ("n") (e(N)) (.) (.) (.) (.) (e(N)) ("")
post _p2c ("did_twfe") ("n_clusters") (e(N_clust)) (.) (.) (.) (.) (e(N)) ("")
{{finish}}

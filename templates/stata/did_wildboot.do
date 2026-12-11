version 17
{{begin}}
* Equivalent TWFE specification; boottest supports a single absorbed FE set.
reghdfe {{outcome}} {{treat}} {{controls}} i.{{time}}, absorb({{unit}}) vce(cluster {{cluster}})
scalar _p2c_clusters = e(N_clust)
scalar _p2c_n = e(N)
scalar _p2c_pc = 2*ttail(e(df_r),abs(_b[{{treat}}]/_se[{{treat}}]))
scalar _p2c_pw = .
if _p2c_clusters<50 {
    boottest {{treat}}, cluster({{cluster}}) weight(webb) reps(9999) seed({{seed}}) nograph
    scalar _p2c_pw = r(p)
}
post _p2c ("did_wildboot") ("n_clusters") (_p2c_clusters) (.) (.) (.) (.) (_p2c_n) ("")
post _p2c ("did_wildboot") ("p_conventional") (_p2c_pc) (.) (.) (.) (.) (_p2c_n) ("")
post _p2c ("did_wildboot") ("p_wild") (_p2c_pw) (.) (.) (.) (.) (_p2c_n) ("Webb, B=9999 when clusters<50; omitted otherwise")
{{finish}}

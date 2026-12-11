version 17
{{begin}}
xtset {{unit}} {{time}}
quietly levelsof {{time}}, local(_p2c_times)
scalar _p2c_global_t = wordcount("`_p2c_times'")
bysort {{unit}}: generate long _p2c_T = _N
quietly summarize _p2c_T, meanonly
if r(min)!=r(max) | r(min)!=_p2c_global_t {
    post _p2c ("did_bacon") ("weight_late_vs_early") (.) (.) (.) (.) (.) (_N) ("SKIPPED: unbalanced panel")
    post _p2c ("did_bacon") ("twfe_beta") (.) (.) (.) (.) (.) (_N) ("SKIPPED: unbalanced panel")
}
else {
    bacondecomp {{outcome}} {{treat}}, ddetail
    matrix _p2c_groups = e(sumdd)
    matrix list _p2c_groups
    {{bacon_weight_command}}
    post _p2c ("did_bacon") ("weight_late_vs_early") (_p2c_bad_weight) (.) (.) (.) (.) (e(N)) ("later treated versus already-treated controls")
    post _p2c ("did_bacon") ("twfe_beta") (_b[{{treat}}]) (.) (.) (.) (.) (e(N)) ("")
}
{{finish}}

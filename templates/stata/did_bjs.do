version 17
{{begin}}
generate double _p2c_first = {{first_treat}}
replace _p2c_first = . if _p2c_first==0
did_imputation {{outcome}} {{unit}} {{time}} _p2c_first, pretrends({{pretrends}}) cluster({{cluster}}) {{bjs_controls_option}} {{horizons_option}} autosample
scalar _p2c_pre = e(pre_p)
{{bjs_att_command}}
post _p2c ("did_bjs") ("att") (r(estimate)) (r(se)) (r(p)) (r(lb)) (r(ub)) (e(N)) ("{{bjs_estimand_note}}")
post _p2c ("did_bjs") ("att_se") (r(se)) (.) (.) (.) (.) (e(N)) ("")
post _p2c ("did_bjs") ("pretrend_joint_p") (_p2c_pre) (.) (.) (.) (.) (e(N)) ("")
{{finish}}

version 17
{{begin}}
egen long _p2c_cluster = group({{cluster}})
csdid {{outcome}} {{controls}}, ivar({{unit}}) time({{time}}) gvar({{first_treat}}) cluster(_p2c_cluster) {{control_group_option}}
estimates store _p2c_cs
scalar _p2c_n = e(N)
estat pretrend
scalar _p2c_pre = r(pchi2)
estat simple
matrix _p2c_simple = r(table)
post _p2c ("did_cs") ("att") (_p2c_simple[1,1]) (_p2c_simple[2,1]) (_p2c_simple[4,1]) (_p2c_simple[5,1]) (_p2c_simple[6,1]) (_p2c_n) ("simple ATT; weights across treated group-time cells")
post _p2c ("did_cs") ("att_se") (_p2c_simple[2,1]) (.) (.) (.) (.) (_p2c_n) ("")
post _p2c ("did_cs") ("att_p") (_p2c_simple[4,1]) (.) (.) (.) (.) (_p2c_n) ("")
post _p2c ("did_cs") ("pretrend_joint_p") (_p2c_pre) (.) (.) (.) (.) (_p2c_n) ("failure to reject is not proof of parallel trends")
estat event, window(-{{pretrends}} {{post_periods}})
matrix _p2c_event = r(table)
local _p2c_names : colnames _p2c_event
forvalues j=1/`=colsof(_p2c_event)' {
    local _p2c_name : word `j' of `_p2c_names'
    post _p2c ("did_cs") ("es_coef_by_e") (_p2c_event[1,`j']) (_p2c_event[2,`j']) (_p2c_event[4,`j']) (_p2c_event[5,`j']) (_p2c_event[6,`j']) (_p2c_n) ("`_p2c_name'")
}
{{finish}}

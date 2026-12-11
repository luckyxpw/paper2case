version 17
{{begin}}
egen long _p2c_cluster = group({{cluster}})
csdid {{outcome}} {{controls}}, ivar({{unit}}) time({{time}}) gvar({{first_treat}}) cluster(_p2c_cluster) long2 {{control_group_option}}
estat event, window(-{{pretrends}} {{post_periods}}) post
{{honest_matrix_commands}}
honestdid, b(_p2c_b) vcov(_p2c_v) pre(1/{{pretrends}}) post({{honest_post_start}}/{{honest_post_end}}) delta(rm) mvec(0(.25)2) l_vec(_p2c_l)
{{honest_result_commands}}
{{finish}}

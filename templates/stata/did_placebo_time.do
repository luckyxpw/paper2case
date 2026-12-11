version 17
{{begin}}
generate byte _p2c_fake = {{first_treat}}>0 & {{time}}>={{first_treat}}-{{shift}}
keep if {{first_treat}}==0 | {{time}}<{{first_treat}}
reghdfe {{outcome}} _p2c_fake {{controls}}, absorb({{unit}} {{time}}) vce(cluster {{cluster}})
scalar _p2c_p = 2*ttail(e(df_r),abs(_b[_p2c_fake]/_se[_p2c_fake]))
post _p2c ("did_placebo_time") ("placebo_beta") (_b[_p2c_fake]) (_se[_p2c_fake]) (_p2c_p) (.) (.) (e(N)) ("only actual pre-treatment and never-treated observations")
post _p2c ("did_placebo_time") ("placebo_p") (_p2c_p) (.) (.) (.) (.) (e(N)) ("")
{{finish}}

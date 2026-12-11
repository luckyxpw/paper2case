version 17
{{begin}}
ivreg2 {{outcome}} {{controls}} {{factor_fe}} ({{endog}}={{instrument}}), cluster({{cluster}})
weakivtest, level(.05)
post _p2c ("iv_effective_f") ("eff_f") (r(F_eff)) (.) (.) (.) (.) (r(N)) ("Montiel Olea-Pflueger robust effective F")
post _p2c ("iv_effective_f") ("crit_tau10") (r(c_TSLS_10)) (.) (.) (.) (.) (r(N)) ("5-percent level; maximal TSLS Nagar bias tau=10 percent")
{{finish}}

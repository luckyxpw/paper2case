version 17
{{begin}}
ivreg2 {{outcome}} {{controls}} {{factor_fe}} ({{endog}}={{instrument}}), cluster({{cluster}})
weakiv, level(95)
scalar _p2c_ar_p = e(ar_p)
scalar _p2c_native_ar_p = e(ar_p)
scalar _p2c_n = e(N)
local _p2c_set `"`e(ar_cset)'"'
scalar _p2c_bounded = !regexm(lower(`"`_p2c_set'"'),"inf|empty|null|entire|grid|∞") & `"`_p2c_set'"'!=""
if regexm(lower(`"`_p2c_set'"'),"entire|grid") scalar _p2c_bounded = .
local _p2c_numbers `"`_p2c_set'"'
foreach delimiter in "[" "]" "(" ")" "," {
    local _p2c_numbers = subinstr(`"`_p2c_numbers'"',"`delimiter'"," ",.)
}
scalar _p2c_lo = .
scalar _p2c_hi = .
if _p2c_bounded & wordcount(`"`_p2c_numbers'"')==2 {
    scalar _p2c_lo = real(word(`"`_p2c_numbers'"',1))
    scalar _p2c_hi = real(word(`"`_p2c_numbers'"',2))
}
{{ar_analytic_commands}}
post _p2c ("iv_ar") ("ar_p") (_p2c_ar_p) (.) (.) (.) (.) (_p2c_n) ("{{ar_method_note}}")
post _p2c ("iv_ar") ("weakiv_ar_p") (_p2c_native_ar_p) (.) (.) (.) (.) (_p2c_n) ("native weakiv LM comparison; transformed-outcome Wald AR may differ under alternatives")
post _p2c ("iv_ar") ("ar_ci_lo") (_p2c_lo) (.) (.) (.) (.) (_p2c_n) (`"`_p2c_set'"')
post _p2c ("iv_ar") ("ar_ci_hi") (_p2c_hi) (.) (.) (.) (.) (_p2c_n) (`"`_p2c_set'"')
post _p2c ("iv_ar") ("ar_ci_bounded") (_p2c_bounded) (.) (.) (.) (.) (_p2c_n) ("single IV analytic; multi-IV grid remains NA if its boundary is accepted")
{{finish}}

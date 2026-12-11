version 17
{{begin}}
regress {{outcome}} {{first_instrument}} {{controls}}, {{vce_option}}
scalar _p2c_rf = abs(_b[{{first_instrument}}])
scalar _p2c_max = 0
foreach delta in {{delta_grid}} {
    local _p2c_bound = `delta'*_p2c_rf
    plausexog uci {{outcome}} {{controls}} ({{endog}}={{first_instrument}}), gmin(-`_p2c_bound') gmax(`_p2c_bound') grid(21) level(.95) {{vce_option}}
    scalar _p2c_lo = e(lb_{{endog}})
    scalar _p2c_hi = e(ub_{{endog}})
    if (_p2c_lo>0 & _p2c_lo<.) | _p2c_hi<0 {
        scalar _p2c_max = max(_p2c_max,`delta')
    }
    post _p2c ("iv_plausexog") ("uci_by_delta") (`delta') (.) (.) (_p2c_lo) (_p2c_hi) (e(N)) ("gamma is bounded relative to the reduced form; not an exclusion-validity test")
}
post _p2c ("iv_plausexog") ("max_delta_excluding_zero") (_p2c_max) (.) (.) (.) (.) (e(N)) ("largest tested delta, not an interpolated breakdown value; zero if no grid point excludes zero")
{{finish}}

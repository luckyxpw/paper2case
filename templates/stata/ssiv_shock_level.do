version 17
{{begin}}
{{ssiv_exposure_commands}}
ssaggregate {{outcome}} {{endog}}, n({{shock_id}}) s({{share_var}}) l({{unit}}) sfilename("{{shares_work}}") controls("_p2c_share_sum {{controls}}")
merge 1:1 {{shock_id}} using "{{shocks_work}}", assert(match) nogen
assert s_n>0 & s_n<.
quietly summarize s_n, meanonly
generate double _p2c_hhi = (s_n/r(sum))^2
quietly summarize _p2c_hhi, meanonly
scalar _p2c_eff = 1/r(sum)
ivreg2 {{outcome}} ({{endog}}={{shock_var}}) [aw=s_n], robust
post _p2c ("ssiv_shock_level") ("beta") (_b[{{endog}}]) (_se[{{endog}}]) (2*normal(-abs(_b[{{endog}}]/_se[{{endog}}]))) (_b[{{endog}}]-invnormal(.975)*_se[{{endog}}]) (_b[{{endog}}]+invnormal(.975)*_se[{{endog}}]) (e(N)) ("BHJ shock-level IV; HC inference assumes independent shocks; controls include share sum")
post _p2c ("ssiv_shock_level") ("se") (_se[{{endog}}]) (.) (.) (.) (.) (e(N)) ("")
post _p2c ("ssiv_shock_level") ("eff_n_shocks") (_p2c_eff) (.) (.) (.) (.) (e(N)) ("inverse HHI of normalized shock exposure weights")
post _p2c ("ssiv_shock_level") ("fs_f") (e(widstat)) (.) (.) (.) (.) (e(N)) ("")
{{finish}}

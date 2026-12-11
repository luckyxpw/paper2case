version 17
{{begin}}
describe
misstable summarize {{required_vars}}
foreach variable of varlist {{required_vars}} {
    quietly count if missing(`variable')
    post _p2c ("01_datacheck") ("missing_fraction") (r(N)/_N) (.) (.) (.) (.) (_N) ("`variable'")
}
{{data_structure_checks}}
{{finish}}

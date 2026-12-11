version 17
set more off
sysdir set PLUS "{{ado_dir}}"
{{package_commands}}
mata: mata mlib index
{{boottest_compile_commands}}
mata: mata mlib index
display "P2C_SETUP_DONE"

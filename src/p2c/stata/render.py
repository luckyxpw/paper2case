"""Strict placeholder rendering; user parameters cannot insert Stata commands."""

import re
from pathlib import Path

from p2c.config import project_root
from p2c.stata.catalog import load_diagnostics
from p2c.stata.packages import SOURCES, setup_commands

# Parameters exposed to AnalysisPlan. Internal T08 fixture specifications may
# contain unused helpers; executable research plans must not silently ignore them.
COMMON_PARAMS = {"seed", "controls", "absorb", "cluster"}
PLAN_PARAMS = {
    "did_twfe": set(), "did_cs": {"control_group", "pretrends", "post_periods"},
    "did_bjs": {"horizons", "pretrends"}, "did_bacon": set(),
    "did_honest": {"control_group", "pretrends", "post_periods"},
    "did_placebo_time": {"shift"}, "did_wildboot": set(),
    "iv_2sls": set(), "iv_effective_f": set(), "iv_ar": set(),
    "iv_balance": {"predetermined_vars"}, "iv_plausexog": {"delta_grid"},
    "ssiv_rotemberg": {"shock_period", "industry_id", "shock_id", "share_var", "shock_var"},
    "ssiv_shock_level": {"shock_period", "industry_id", "shock_id", "share_var", "shock_var"},
    "ssiv_shock_balance": {"shock_period", "industry_id", "shock_id", "share_var", "shock_var", "predetermined_vars"},
    "ssiv_pretrend": {"industry_id", "shock_id", "share_var", "shock_var", "pre_period", "exposure_period"},
}


def names(value, *, multiple=True) -> str:
    if isinstance(value, str) and ("\n" in value or "\r" in value):
        raise ValueError("Variable lists must not contain command separators")
    words = value.split() if isinstance(value, str) else list(value or [])
    if not multiple and len(words) != 1:
        raise ValueError("Exactly one Stata variable is required")
    if any(not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,31}", word) or word.startswith("_p2c") for word in words):
        raise ValueError("Only plain Stata variable names are accepted")
    return " ".join(words)


def path_string(path: Path) -> str:
    text = path.resolve().as_posix()
    if any(char in text for char in ('"', '`', '$', '\n', '\r')):
        raise ValueError("Path contains unsupported Stata string characters")
    return text


def integer(value, minimum=0, maximum=1000000000) -> int:
    if isinstance(value, bool) or int(value) != float(value) or not minimum <= int(value) <= maximum:
        raise ValueError("Invalid integer parameter")
    return int(value)


def horizon_values(value) -> list[int]:
    if not isinstance(value, (list,tuple)) or not value:
        raise ValueError("horizons must be a nonempty array of event-time integers, e.g. [0, 1]; a scalar count is ambiguous")
    return sorted({integer(h,0,100) for h in value})


def _load_file(source: Path, destination: Path) -> str:
    suffix = source.suffix.lower()
    if suffix not in {".csv", ".dta"}:
        raise ValueError("Data must be CSV or DTA")
    command = f'import delimited using "{path_string(destination)}", clear varnames(1) asdouble' if suffix == ".csv" else f'use "{path_string(destination)}", clear'
    return f'copy "{path_string(source)}" "{path_string(destination)}", replace\n'+command


def _honest_commands(pre: int, post: int) -> tuple[str, str]:
    labels = [f"Tm{k}" for k in range(pre+1, 1, -1)] + [f"Tp{k}" for k in range(post+1)]
    count = len(labels)
    commands = [f"matrix _p2c_b = J(1,{count},.)", f"matrix _p2c_v = J({count},{count},.)"]
    for i, label in enumerate(labels, 1):
        commands += [f'local _p2c_i = colnumb(e(b),"{label}")', 'if missing(`_p2c_i\') error 498',
                     f"matrix _p2c_b[1,{i}] = el(e(b),1,`_p2c_i')"]
        for j, other in enumerate(labels, 1):
            commands += [f'local _p2c_j = colnumb(e(b),"{other}")', 'if missing(`_p2c_j\') error 498',
                         f"matrix _p2c_v[{i},{j}] = el(e(V),`_p2c_i',`_p2c_j')"]
    commands += [f"matrix _p2c_l = J({post+1},1,0)", "matrix _p2c_l[1,1] = 1"]
    results = '''mata: st_matrix("_p2c_ci", `s(HonestEventStudy)'.CI)
matrix list _p2c_ci
scalar _p2c_breakdown = 2
scalar _p2c_lo1 = .
scalar _p2c_hi1 = .
forvalues j=2/`=rowsof(_p2c_ci)' {
    if _p2c_ci[`j',2]<=0 & _p2c_ci[`j',3]>=0 & _p2c_ci[`j',3]<. {
        scalar _p2c_breakdown = min(_p2c_breakdown,_p2c_ci[`j',1])
    }
    if abs(_p2c_ci[`j',1]-1)<1e-8 {
        scalar _p2c_lo1 = _p2c_ci[`j',2]
        scalar _p2c_hi1 = _p2c_ci[`j',3]
    }
}
post _p2c ("did_honest") ("breakdown_mbar") (_p2c_breakdown) (.) (.) (.) (.) (.) ("first zero-containing robust CI on 0:.25:2 grid; 2 is right-censored; target is event time 0")
post _p2c ("did_honest") ("ci_lo_mbar1") (_p2c_lo1) (.) (.) (_p2c_lo1) (_p2c_hi1) (.) ("relative magnitudes; C&S long2 common baseline; event time -1 omitted")
post _p2c ("did_honest") ("ci_hi_mbar1") (_p2c_hi1) (.) (.) (_p2c_lo1) (_p2c_hi1) (.) ("")'''
    return "\n".join(commands), results


def _ar_analytic(values: dict) -> str:
    if len(values["instrument"].split()) != 1:
        return "* Multiple IVs retain the native grid; its finite extent cannot certify full-set boundedness.\nscalar _p2c_bounded = ."
    y,x,z = values["outcome"], values["endog"], values["first_instrument"]
    controls,fe,cluster = values["controls"], values["factor_fe"], values["cluster"]
    return f'''quietly regress {y} {z} {controls} {fe}
estimates store _p2c_ary
quietly regress {x} {z} {controls} {fe}
estimates store _p2c_arx
quietly suest _p2c_ary _p2c_arx, vce(cluster {cluster})
scalar _p2c_by = _b[_p2c_ary_mean:{z}]
scalar _p2c_bx = _b[_p2c_arx_mean:{z}]
local _p2c_iy = colnumb(e(b),"_p2c_ary_mean:{z}")
local _p2c_ix = colnumb(e(b),"_p2c_arx_mean:{z}")
scalar _p2c_vyy = el(e(V),`_p2c_iy',`_p2c_iy')
scalar _p2c_vxx = el(e(V),`_p2c_ix',`_p2c_ix')
scalar _p2c_vyx = el(e(V),`_p2c_iy',`_p2c_ix')
scalar _p2c_q = invchi2(1,.95)
scalar _p2c_A = _p2c_bx^2-_p2c_q*_p2c_vxx
scalar _p2c_B = -2*_p2c_by*_p2c_bx+2*_p2c_q*_p2c_vyx
scalar _p2c_C = _p2c_by^2-_p2c_q*_p2c_vyy
scalar _p2c_D = _p2c_B^2-4*_p2c_A*_p2c_C
scalar _p2c_ar_p = chi2tail(1,_p2c_by^2/_p2c_vyy)
scalar _p2c_lo = .
scalar _p2c_hi = .
scalar _p2c_bounded = .
if _p2c_A>0 & _p2c_D>=0 {{
    scalar _p2c_lo = (-_p2c_B-sqrt(_p2c_D))/(2*_p2c_A)
    scalar _p2c_hi = (-_p2c_B+sqrt(_p2c_D))/(2*_p2c_A)
    scalar _p2c_bounded = 1
    local _p2c_set "analytic cluster AR: [`=_p2c_lo',`=_p2c_hi']"
}}
else if _p2c_A<0 {{
    scalar _p2c_bounded = 0
    local _p2c_set "analytic cluster AR: (-inf,+inf)"
    if _p2c_D>0 {{
        local left = (-_p2c_B+sqrt(_p2c_D))/(2*_p2c_A)
        local right = (-_p2c_B-sqrt(_p2c_D))/(2*_p2c_A)
        local _p2c_set "analytic cluster AR: (-inf,`left'] U [`right',+inf)"
    }}
}}
else {{
    local _p2c_set "degenerate quadratic: inspect reduced-form covariance"
}}
post _p2c ("iv_ar") ("ar_quad_a") (_p2c_A) (.) (.) (.) (.) (_p2c_n) ("AR acceptance: A*beta^2+B*beta+C<=0")
post _p2c ("iv_ar") ("ar_quad_b") (_p2c_B) (.) (.) (.) (.) (_p2c_n) ("")
post _p2c ("iv_ar") ("ar_quad_c") (_p2c_C) (.) (.) (.) (.) (_p2c_n) ("")'''


def render_text(diag_id: str, specification: dict, workdir: Path, *, root: Path | None = None) -> str:
    root = root or project_root()
    workdir = workdir.resolve()
    roles, params = dict(specification.get("roles", {})), specification.get("params", {})
    if not roles.get("cluster") and params.get("cluster"):
        roles["cluster"] = params["cluster"]
    catalog = load_diagnostics(root / "specs/diagnostics_v1.yaml")
    if diag_id not in {"00_setup", "01_datacheck"} and diag_id not in catalog:
        raise ValueError(f"Unknown diagnostic: {diag_id}")
    if diag_id in catalog:
        missing = []
        for parameter in catalog[diag_id].params_required:
            value = roles.get("cluster") if parameter == "cluster" else params.get(parameter)
            if value is None or value == "" or value == [] or value == {} or (isinstance(value, str) and not value.strip()):
                missing.append(parameter)
        if missing:
            raise ValueError(f"Missing required parameters for {diag_id}: {', '.join(missing)}")
    template = root / "templates/stata" / f"{diag_id}.do"
    if not template.is_file():
        raise ValueError(f"Template not implemented: {diag_id}")
    ado = Path(specification.get("ado_dir", root / "cache/stata/ado/plus"))
    sources = Path(specification.get("sources_dir", root / "cache/stata/sources"))
    values = {"ado_dir": path_string(ado)}
    if diag_id == "00_setup":
        limit = params.get("package_limit")
        values["package_commands"] = setup_commands(ado, sources, limit=integer(limit) if limit is not None else None)
        values["boottest_compile_commands"] = '''* Recompile upstream newer-version bytecode from its pinned author source.
capture mata: boottest_stata()
if _rc==3499 {
    findfile boottest.mata
    do "`r(fn)'"
}''' if "boottest" in list(SOURCES)[:limit] else ""
    else:
        for required in (catalog[diag_id].roles if diag_id in catalog else ["outcome"]):
            if not roles.get(required):
                raise ValueError(f"Missing role {required} for {diag_id}")
        for name in ("unit", "time", "outcome", "treat", "first_treat", "endog", "cluster"):
            values[name] = names(roles[name], multiple=False) if roles.get(name) else ""
        values["instrument"] = names(roles.get("instrument", []))
        values["first_instrument"] = values["instrument"].split()[0] if values["instrument"] else ""
        controls = names(roles.get("controls", params.get("controls", [])))
        predetermined = names(params.get("predetermined_vars", []))
        if diag_id in {"iv_balance", "ssiv_shock_balance"}:
            # Conditioning a tested outcome on itself mechanically removes its
            # variation. Retain other controls, excluding the joint test set.
            controls = " ".join(v for v in controls.split() if v not in predetermined.split())
        absorb = names(params.get("absorb", []))
        values.update({"controls": controls, "absorb_option": f"absorb({absorb})" if absorb else "noabsorb",
                       "iv_absorb_option": f"absorb({absorb})" if absorb else "",
                       "factor_fe": " ".join("i."+var for var in absorb.split()),
                       "vce_option": "vce(cluster "+values["cluster"]+")" if values["cluster"] else "vce(robust)"})
        values["predetermined_vars"] = predetermined
        if diag_id in {"iv_balance", "ssiv_shock_balance"} and not values["predetermined_vars"]:
            raise ValueError("predetermined_vars must be provided")
        if diag_id == "iv_plausexog" and len(values["instrument"].split()) != 1:
            raise ValueError("UCI template currently requires one excluded instrument")
        data = Path(specification["data_file"]).resolve()
        data_copy = workdir / "work" / ("input"+data.suffix.lower())
        values["seed"] = integer(params.get("seed", 20261107), 1, 2147483647)
        ado_setup = [] if diag_id == "01_datacheck" else [f'sysdir set PLUS "{path_string(ado)}"', 'mata: mata mlib index']
        begin = ['clear all', 'set more off', 'set graphics off', f'set seed {values["seed"]}', *ado_setup,
                 _load_file(data, data_copy), f'postfile _p2c str32 diag_id str40 stat double(value se p ci_lo ci_hi n) str244 note using "{path_string(workdir/"work"/(diag_id+"_posted.dta"))}", replace']
        values["begin"] = "\n".join(begin)
        if diag_id in {"iv_balance", "ssiv_shock_balance"}:
            values["begin"] += "\n* Balance: tested predetermined variables are excluded from their own RHS controls."
        values["finish"] = f'''postclose _p2c
preserve
use "{path_string(workdir/"work"/(diag_id+"_posted.dta"))}", clear
export delimited using "{path_string(workdir/"results"/(diag_id+".csv"))}", replace
restore'''
        values["required_vars"] = names(list(dict.fromkeys([word for key in ("unit", "time", "outcome", "first_treat", "treat", "endog", "instrument", "cluster") for word in values[key].split()]+controls.split()+values["predetermined_vars"].split())))
        if diag_id == "01_datacheck":
            unit, period, first = values["unit"], values["time"], values["first_treat"]
            checks = []
            if unit and period:
                checks += [f"isid {unit} {period}",
                           f"egen byte _p2c_tag = tag({unit})", "quietly count if _p2c_tag",
                           "scalar _p2c_units = r(N)", f'quietly levelsof {period}, local(_p2c_times)',
                           'scalar _p2c_periods = wordcount("`_p2c_times\'")',
                           f"if _p2c_periods>1 {{\n    xtset {unit} {period}\n    xtdescribe\n}}",
                           f"quietly bysort {unit}: generate long _p2c_count = _N",
                           "quietly summarize _p2c_count, meanonly",
                           "scalar _p2c_balanced = r(min)==r(max) & r(min)==_p2c_periods",
                           'post _p2c ("01_datacheck") ("balanced") (_p2c_balanced) (.) (.) (.) (.) (_N) ("balanced observation counts; inspect time patterns")',
                           'post _p2c ("01_datacheck") ("n_units") (_p2c_units) (.) (.) (.) (.) (_N) ("")',
                           'post _p2c ("01_datacheck") ("n_periods") (_p2c_periods) (.) (.) (.) (.) (_N) ("")']
            elif unit:
                checks += [f"isid {unit}"]
            if first:
                if unit:
                    checks += [f"bysort {unit}: assert {first} == {first}[1]"]
                checks += [f"assert {first}>=0 & {first}<.", f"tabulate {first}, missing"]
            checks += ['post _p2c ("01_datacheck") ("structure_ok") (1) (.) (.) (.) (.) (_N) ("declared keys and treatment timing checked")']
            values["data_structure_checks"] = "\n".join(checks)
        pre, post = integer(params.get("pretrends", 2), 1, 10), integer(params.get("post_periods", 2), 0, 10)
        values.update({"pretrends": pre, "post_periods": post, "shift": integer(params.get("shift", 2), 1, 100),
                       "honest_post_start": pre+1, "honest_post_end": pre+post+1})
        group = params.get("control_group", "nevertreated")
        if group not in {"nevertreated", "notyettreated"}:
            raise ValueError("control_group must be nevertreated or notyettreated")
        values["control_group_option"] = "notyet" if group == "notyettreated" else ""
        values["bjs_controls_option"] = f"controls({controls})" if controls else ""
        horizons = params.get("horizons")
        if horizons is None:
            values.update({"horizons_option": "", "bjs_att_command": "lincom tau", "bjs_estimand_note": "average over all treated observations retained by autosample"})
        else:
            hs = horizon_values(horizons)
            values.update({"horizons_option": "horizons("+" ".join(map(str,hs))+")", "bjs_att_command": "lincom ("+"+".join("tau"+str(h) for h in hs)+f")/{len(hs)}", "bjs_estimand_note": "equal-weight mean of requested horizons; may differ from simple CS ATT"})
        values["honest_matrix_commands"], values["honest_result_commands"] = _honest_commands(pre, post)
        values["ar_analytic_commands"] = _ar_analytic(values) if diag_id == "iv_ar" else ""
        values["ar_method_note"] = "single-IV transformed-outcome Wald AR; cluster-sandwich quadratic inversion" if len(values["instrument"].split()) == 1 else "native weakiv LM; grid only; boundedness not certified"
        values["bacon_weight_command"] = '''scalar _p2c_bad_weight = 0
    local _p2c_row = rownumb(_p2c_groups,"Late_v_Early")
    if !missing(`_p2c_row') scalar _p2c_bad_weight = _p2c_groups[`_p2c_row',2]'''
        deltas = [float(item) for item in params.get("delta_grid", [.1,.25,.5])]
        if not deltas or any(not 0 < item <= 2 for item in deltas):
            raise ValueError("Invalid delta grid")
        values["delta_grid"] = " ".join(str(item) for item in sorted(set(deltas)))
        if diag_id.startswith("ssiv_"):
            if not values["unit"]:
                raise ValueError("SSIV long shares require the unit role")
            if diag_id != "ssiv_pretrend":
                values["begin"] += f"\nisid {values['unit']}"
            if params.get("industry_id") and params.get("shock_id") and params["industry_id"] != params["shock_id"]:
                raise ValueError("industry_id and legacy shock_id must identify the same variable")
            values["shock_id"] = names(params.get("industry_id", params.get("shock_id", "shock")), multiple=False)
            if diag_id == "ssiv_shock_level":
                shock_period = integer(params["shock_period"], -100000, 100000)
                values["begin"] += f"\n* Declared single shock period: {shock_period}; industry id: {values['shock_id']}"
                if values["time"]:
                    values["begin"] += f"\nassert {values['time']} == {shock_period}"
            values["share_var"] = names(params.get("share_var", "share"), multiple=False)
            values["shock_var"] = names(params.get("shock_var", "g"), multiple=False)
            values["pre_period"] = integer(params.get("pre_period", 2), -100000, 100000)
            if diag_id == "ssiv_pretrend":
                if "pre_period" not in params or "exposure_period" not in params or not values["cluster"]:
                    raise ValueError("SSIV pretrend requires pre_period, exposure_period and cluster")
                values["exposure_period"] = integer(params["exposure_period"], -100000, 100000)
                if values["pre_period"] >= values["exposure_period"]:
                    raise ValueError("pre_period must be strictly before exposure_period")
            commands = []
            for role, stem in (("shares_file", "shares"), ("shocks_file", "shocks")):
                source = Path(roles[role]).resolve()
                copied = workdir / "work" / (stem+source.suffix.lower())
                destination = workdir / "work" / (stem+".dta")
                commands += ["preserve", _load_file(source,copied), f'save "{path_string(destination)}", replace', "restore"]
                values[stem+"_work"] = path_string(destination)
            unit, shock, share, growth = (values[key] for key in ("unit", "shock_id", "share_var", "shock_var"))
            commands += ['preserve', f'use "{values["shares_work"]}", clear', f'isid {unit} {shock}',
                         f'assert {share}>=0 & {share}<.', f'merge m:1 {shock} using "{values["shocks_work"]}", assert(match) nogen',
                         f'generate double _p2c_component={share}*{growth}',
                         f'collapse (sum) _p2c_z=_p2c_component _p2c_share_sum={share}, by({unit})',
                         'tempfile _p2c_exposure', 'save `_p2c_exposure\'', 'restore',
                         f'merge m:1 {unit} using `_p2c_exposure\', assert(match) nogen']
            if diag_id == "ssiv_shock_level":
                commands.insert(2, f"confirm numeric variable {shock}")
            values["ssiv_exposure_commands"] = "\n".join(commands)
            values["rotemberg_reshape_commands"] = f'''preserve
use "{values['shares_work']}", clear
confirm numeric variable {shock}
merge m:1 {shock} using "{values['shocks_work']}", assert(match) nogen
levelsof {shock}, local(_p2c_shock_ids)
local _p2c_share_list
local _p2c_shock_list
foreach k of local _p2c_shock_ids {{
    local _p2c_share_list `_p2c_share_list' {share}`k'
    local _p2c_shock_list `_p2c_shock_list' {growth}`k'
}}
keep {unit} {shock} {share} {growth}
reshape wide {share} {growth}, i({unit}) j({shock})
tempfile _p2c_wide
save `_p2c_wide'
restore
merge m:1 {unit} using `_p2c_wide', assert(match) nogen'''
    text = template.read_text(encoding="utf-8")
    def substitute(match):
        if match.group(1) not in values:
            raise ValueError(f"Unknown template placeholder {match.group(1)}")
        return str(values[match.group(1)])
    return re.sub(r"\{\{([a-z_]+)\}\}", substitute, text)


def render_do(diag_id: str, specification: dict, workdir: Path, *, root: Path | None = None, dry_run=False) -> Path:
    text = render_text(diag_id, specification, workdir, root=root)
    path = workdir.resolve() / "do" / f"{diag_id}.do"
    if not dry_run:
        for directory in (path.parent, workdir / "work", workdir / "results"):
            directory.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            path.write_text(text, encoding="utf-8")
    return path

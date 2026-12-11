import pytest

from p2c.config import project_root
from p2c.stata.catalog import load_diagnostics
from p2c.stata.render import names,render_do,render_text
from p2c.stata.validation import cases,case_specification


def test_every_core_template_renders_and_dry_run_writes_nothing(tmp_path):
    root=project_root();catalog=load_diagnostics()
    selected={}
    for case in cases(): selected.setdefault(case["diag_id"],case)
    core={key for key,value in catalog.items() if value.priority=="core"}
    assert len(core)==16 and core<=set(selected)
    for diag in sorted(core):
        spec=case_specification(selected[diag],root)
        text=render_text(diag,spec,tmp_path/diag)
        assert text.startswith("version 17\n") and "{{" not in text
        assert "postfile _p2c" in text and "export delimited" in text
        path=render_do(diag,spec,tmp_path/diag,dry_run=True)
        assert not path.exists()
    assert list(tmp_path.iterdir())==[]


@pytest.mark.parametrize("variables", ["y; erase x", "y\nexit", "`x'", "$secret", "x) ", "_p2c_override"])
def test_variables_cannot_inject_stata_commands(variables):
    with pytest.raises(ValueError): names(variables)


def test_honestdid_uses_common_baseline_and_explicit_coefficient_labels(tmp_path):
    root=project_root();case=next(case for case in cases() if case["diag_id"]=="did_honest")
    text=render_text("did_honest",case_specification(case,root),tmp_path)
    assert "long2" in text and 'colnumb(e(b),"Tm3")' in text and 'colnumb(e(b),"Tp0")' in text
    assert "Pre_avg" not in text
    assert "first zero-containing" in text


def test_setup_dry_run_does_not_download_or_install(tmp_path):
    path=render_do("00_setup",{"params":{"package_limit":1}},tmp_path,dry_run=True)
    assert not path.exists() and not list(tmp_path.iterdir())
    assert "boottest_stata" not in render_text("00_setup",{"params":{"package_limit":1}},tmp_path)


def test_core_roles_and_template_ids_are_validated(tmp_path):
    with pytest.raises(ValueError,match="Unknown diagnostic"):
        render_text("../../bad",{},tmp_path)
    with pytest.raises(ValueError,match="Missing role"):
        render_text("did_cs",{"roles":{}},tmp_path)


def test_ssiv_pretrend_cannot_use_a_post_exposure_period(tmp_path):
    root=project_root();case=next(case for case in cases() if case["diag_id"]=="ssiv_pretrend")
    spec=case_specification(case,root)
    spec["params"]["pre_period"]=3
    with pytest.raises(ValueError,match="strictly before"):
        render_text("ssiv_pretrend",spec,tmp_path)


@pytest.mark.parametrize("diagnostic,parameter", [
    ("ssiv_pretrend", "pre_period"), ("ssiv_pretrend", "exposure_period"),
    ("ssiv_pretrend", "cluster"), ("ssiv_shock_level", "shock_period"),
    ("ssiv_shock_level", "industry_id"), ("ssiv_shock_level", "share_var"),
    ("ssiv_shock_level", "shock_var"),
])
def test_required_parameters_fail_before_any_output(tmp_path, diagnostic, parameter):
    root = project_root()
    case = next(c for c in cases() if c["diag_id"] == diagnostic)
    spec = case_specification(case, root)
    spec["roles" if parameter == "cluster" else "params"].pop(parameter)
    with pytest.raises(ValueError, match="Missing required parameters.*" + parameter):
        render_do(diagnostic, spec, tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_cluster_role_and_zero_period_are_valid_and_industry_id_is_used(tmp_path):
    root = project_root()
    case = next(c for c in cases() if c["diag_id"] == "ssiv_shock_level")
    spec = case_specification(case, root)
    spec["params"].update(shock_period=0, industry_id="industry")
    text = render_text("ssiv_shock_level", spec, tmp_path)
    assert "n(industry)" in text and "confirm numeric variable industry" in text
    assert "single shock period: 0" in text
    spec["params"]["shock_id"] = "different"
    with pytest.raises(ValueError, match="same variable"):
        render_text("ssiv_shock_level", spec, tmp_path)


def test_cluster_parameter_can_supply_the_cluster_role(tmp_path):
    root = project_root()
    case = next(c for c in cases() if c["diag_id"] == "ssiv_pretrend")
    spec = case_specification(case, root)
    spec["params"]["cluster"] = spec["roles"].pop("cluster")
    assert "vce(cluster cluster)" in render_text("ssiv_pretrend", spec, tmp_path)

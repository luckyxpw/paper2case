"""Statistical integration cases use real Stata, never mocked estimation."""

import json

import pytest

from p2c.config import load_config, project_root
from p2c.stata.runner import find_stata
from p2c.stata.validation import cases, validate_case


@pytest.fixture(scope="module")
def stata_environment():
    try:
        find_stata()
    except FileNotFoundError:
        pytest.skip("Stata is not installed")
    root=project_root()
    if not (root/"cache/stata/ado/plus/r/reghdfe.ado").exists():
        pytest.skip("Prepare local dependencies with p2c stata setup")
    path=root/"cache/stata/fixtures/truth.json"
    if not path.exists():
        pytest.skip("Prepare known-truth fixtures with p2c stata validate")
    return load_config(),json.loads(path.read_text(encoding="utf-8"))


@pytest.mark.stata
@pytest.mark.parametrize("case",cases(),ids=lambda case:case["case_id"])
def test_registered_template_against_statistical_truth(stata_environment,case):
    config,truth=stata_environment
    result=validate_case(case,config,truth)
    assert result["inputs_unchanged"]
    assert result["validation_status"]=="passed", (result["failures"],result["process"]["errors"])

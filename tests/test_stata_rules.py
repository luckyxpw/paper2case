import csv

import pytest

from p2c.stata.rules import COLUMNS, evaluate_rule, read_result


@pytest.mark.parametrize("rule,values,expected", [
    (None, {}, "na"), ("p >= 0.10", {"p": .2}, "passed"),
    ("p >= 0.10", {"p": .01}, "failed"), ("p >= 0.10", {}, "na"),
    ("p >= 0.10", {"p": float("nan")}, "na"),
    ("p_wild <= 0.10 or n_clusters >= 50", {"n_clusters": 80}, "passed"),
    ("ar_p <= 0.10 and ar_ci_bounded == 1", {"ar_p": .2}, "failed"),
    ("ar_p <= 0.10 and ar_ci_bounded == 1", {"ar_p": .05}, "na"),
    ("-1 < beta < 2", {"beta": 1}, "passed"),
])
def test_numeric_and_three_valued_rules(rule, values, expected):
    assert evaluate_rule(rule, values) == expected


@pytest.mark.parametrize("expression", [
    "__import__('os').system('x')", "x.__class__ == 1", "x[0] > 1",
    "x+1 > 2", "1/0 > 1", "[x for x in y]", "x", "True", "'a' == 'a'",
])
def test_rules_reject_code_and_noncomparison_expressions(expression):
    with pytest.raises((ValueError, SyntaxError)):
        evaluate_rule(expression, {"x": 1})


def test_csv_missing_numeric_values_and_multirow_event_coefficients(tmp_path):
    path = tmp_path / "did_cs.csv"
    rows = [dict.fromkeys(COLUMNS, "") | {"diag_id": "did_cs", "stat": name, "value": value}
            for name,value in [("pretrend_joint_p", ".4"), ("es_coef_by_e", "1"), ("es_coef_by_e", "2")]]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer=csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader(); writer.writerows(rows)
    result=read_result(path,"pretrend_joint_p >= 0.1")
    assert result["status"] == "passed" and result["values"]["es_coef_by_e"] is None
    assert read_result(path,"missing > 0")["status"] == "na"

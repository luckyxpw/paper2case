"""Three-valued comparisons and boolean rules, without eval or code execution."""

import ast
import csv
import math
import operator
from pathlib import Path

COLUMNS = ["diag_id", "stat", "value", "se", "p", "ci_lo", "ci_hi", "n", "note"]
COMPARISONS = {ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt,
               ast.GtE: operator.ge, ast.Eq: operator.eq, ast.NotEq: operator.ne}


def evaluate_rule(expression: str | None, values: dict[str, float | None]) -> str:
    if expression is None:
        return "na"
    tree = ast.parse(expression, mode="eval")
    allowed = (ast.Expression, ast.BoolOp, ast.And, ast.Or, ast.Compare, ast.Name,
               ast.Load, ast.Constant, ast.UnaryOp, ast.USub, *COMPARISONS)
    if any(not isinstance(node, allowed) for node in ast.walk(tree)):
        raise ValueError("Rules allow only numeric comparisons joined by and/or")

    def visit(node):
        if isinstance(node, ast.Expression):
            return visit(node.body)
        if isinstance(node, ast.Constant):
            if type(node.value) not in {int, float} or not math.isfinite(node.value):
                raise ValueError("Rule constants must be finite numbers")
            return node.value
        if isinstance(node, ast.Name):
            value = values.get(node.id)
            return float(value) if isinstance(value, (int, float)) and math.isfinite(value) else None
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            if not isinstance(node.operand, ast.Constant):
                raise ValueError("Only negative numeric literals are permitted")
            return -visit(node.operand)
        if isinstance(node, ast.Compare):
            operands = [visit(node.left), *(visit(item) for item in node.comparators)]
            results = [None if a is None or b is None else COMPARISONS[type(op)](a,b)
                       for a,b,op in zip(operands, operands[1:], node.ops)]
            return False if False in results else None if None in results else True
        if isinstance(node, ast.BoolOp):
            results = [visit(item) for item in node.values]
            if any(result is not None and type(result) is not bool for result in results):
                raise ValueError("and/or operands must be comparisons")
            if isinstance(node.op, ast.And):
                return False if False in results else None if None in results else True
            return True if True in results else None if None in results else False
        raise ValueError("Unsupported rule expression")

    value = visit(tree)
    if value is not None and type(value) is not bool:
        raise ValueError("A rule must evaluate to a comparison")
    return "na" if value is None else "passed" if value else "failed"


def read_result(path: Path, pass_rule: str | None) -> dict:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != COLUMNS:
            raise ValueError(f"Invalid result columns: {path}")
        rows = list(reader)
    if len({row["diag_id"] for row in rows}) > 1:
        raise ValueError("A result CSV must contain a single diagnostic")
    values = {}
    for row in rows:
        try:
            number = float(row["value"])
            number = number if math.isfinite(number) else None
        except (ValueError, TypeError):
            number = None
        if row["stat"] in values:
            values[row["stat"]] = None
        else:
            values[row["stat"]] = number
    return {"path": str(path), "status": evaluate_rule(pass_rule, values), "values": values, "rows": rows}

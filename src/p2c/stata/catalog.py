"""Read-only diagnostics registry; human specifications remain authoritative."""

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from p2c.config import project_root


class Diagnostic(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    design: Literal["DID", "IV", "SSIV"]
    priority: Literal["core", "optional"]
    kind: Literal["main", "diagnostic"]
    motifs: list[str]
    rule_tests: list[str] | None = None
    handled_by_estimator: list[str] = Field(default_factory=list)
    roles: list[str]
    packages: list[str]
    method: str
    outputs: list[str]
    pass_rule: str | None
    params_required: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def default_rule_targets(self):
        if self.rule_tests is None:
            self.rule_tests = list(self.motifs)
        return self

    @property
    def covered_motifs(self) -> set[str]:
        return set(self.motifs) | set(self.rule_tests) | set(self.handled_by_estimator)


def load_diagnostics(path: Path | None = None) -> dict[str, Diagnostic]:
    path = path or project_root() / "specs/diagnostics_v1.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    items = [Diagnostic.model_validate(item) for item in data["diagnostics"]]
    if len({item.id for item in items}) != len(items):
        raise ValueError("Duplicate diagnostic ids")
    return {item.id: item for item in items}

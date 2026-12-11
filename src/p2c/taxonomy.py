"""Human-maintained threat taxonomy and design facets."""

from pathlib import Path
from typing import Literal, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from p2c.config import project_root

Design = Literal["DID", "IV", "SSIV"]
TaxonomyDesign = Literal["DID", "IV", "SSIV", "ANY"]
Layer = Literal["estimation", "inference", "identification", "unknown"]


class Motif(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(pattern=r"^[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+$")
    design: TaxonomyDesign
    layer: Layer
    name_zh: str = Field(min_length=1)
    name_en: str = Field(min_length=1)
    mechanism: str = Field(min_length=1)
    diagnostics: list[str]
    responses: list[str]
    refs: list[str]

    @model_validator(mode="after")
    def valid_layer(self) -> Self:
        if (self.id == "GEN-OTHER") != (self.layer == "unknown"):
            raise ValueError("GEN-OTHER must have layer=unknown; other motifs must have a known layer")
        return self


class Taxonomy(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    version: int = Field(ge=1)
    motifs: list[Motif] = Field(min_length=1)

    @model_validator(mode="after")
    def unique_ids(self) -> Self:
        ids = [motif.id for motif in self.motifs]
        if len(ids) != len(set(ids)):
            raise ValueError("Taxonomy motif ids must be unique")
        return self

    def motifs_for(self, design: Design) -> list[Motif]:
        if design not in {"DID", "IV", "SSIV"}:
            raise ValueError(f"Unsupported design: {design}")
        allowed = {design, "ANY"}
        if design == "SSIV":
            allowed.add("IV")
        return [motif for motif in self.motifs if motif.design in allowed]

    def layer_of(self, motif_id: str) -> Layer:
        for motif in self.motifs:
            if motif.id == motif_id:
                return motif.layer
        raise KeyError(f"Unknown motif: {motif_id}")


def load_taxonomy(path: Path | None = None) -> Taxonomy:
    path = path if path is not None else project_root() / "specs/threat_taxonomy_v1.yaml"
    return Taxonomy.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def motifs_for(design: Design, *, path: Path | None = None) -> list[Motif]:
    return load_taxonomy(path).motifs_for(design)


def layer_of(motif_id: str, *, path: Path | None = None) -> Layer:
    return load_taxonomy(path).layer_of(motif_id)

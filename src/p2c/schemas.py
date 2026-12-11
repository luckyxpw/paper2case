"""The single source of truth for stored cards and LLM response models."""

from __future__ import annotations

import json
from datetime import datetime
from enum import Enum
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, create_model, model_validator

from p2c.jel import validate_jel_pair
from p2c.taxonomy import Design, Layer, load_taxonomy

NonEmpty = Annotated[str, Field(min_length=1)]
PaperId = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9_-]*$")]

# This enumeration is generated only from the validated human-maintained YAML.
_taxonomy = load_taxonomy()
MotifId = Enum(
    "MotifId",
    {motif.id.replace("-", "_"): motif.id for motif in _taxonomy.motifs},
    type=str,
    module=__name__,
)


SUBTYPES = frozenset({
    "canonical_2x2", "staggered", "event_study", "triple_diff",
    "continuous_treatment", "judge_iv", "geographic_iv", "weather_iv",
    "historical_iv", "bartik", "immigrant_enclave", "other",
    "first_difference", "on_off_treatment", "non_binary_treatment",
})


def validate_self_design(content) -> None:
    validate_jel_pair(content.x_jel, content.y_jel)
    if content.jel_source == "ccie":
        raise ValueError("Self extraction requires paper or inferred JEL provenance")
    tokens = content.design_subtype.split("; ")
    if len(set(tokens)) != len(tokens) or any(token not in SUBTYPES for token in tokens):
        raise ValueError("design_subtype requires distinct controlled tokens separated by '; '")


def validate_quote_policy(evidence: list[Evidence]) -> None:
    if any("..." in e.quote or "\u2026" in e.quote for e in evidence):
        raise ValueError("Evidence must be a contiguous passage without ellipsis stitching")


class SchemaModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Evidence(SchemaModel):
    quote: NonEmpty
    page: int | None = Field(default=None, ge=1)
    verified: bool = False
    origin: Literal["paper_text", "ccie_snippet"] = "paper_text"

    @model_validator(mode="after")
    def validate_origin(self) -> Self:
        if self.origin == "paper_text" and self.page is None:
            raise ValueError("paper_text evidence requires a page")
        if self.origin == "ccie_snippet" and (self.verified or self.page is not None):
            raise ValueError("ccie_snippet requires page=None and verified=False")
        return self


class ExtractionMeta(SchemaModel):
    model: NonEmpty
    run_id: NonEmpty
    created_at: datetime
    manifest_year: int | None = Field(default=None, ge=1)


class DesignContent(SchemaModel):
    """Shared content; each source validates its own evidence requirements."""

    title: NonEmpty
    authors: list[NonEmpty]
    year: int = Field(ge=1)
    venue: str
    doi: str | None = None
    research_question: str
    x_concept: str
    y_concept: str
    x_variable: str
    y_variable: str
    jel_source: Literal["paper", "inferred", "ccie"] = "inferred"
    x_jel: list[str] = Field(default_factory=list)
    y_jel: list[str] = Field(default_factory=list)
    unit_of_analysis: str
    sample_scope: str
    design: Design
    design_subtype: str
    variation_source: str
    main_spec: str
    key_result: str
    evidence: list[Evidence]


class DesignExtraction(DesignContent):
    """Paper extraction always requires paper-text evidence."""

    x_jel: list[str] = Field(min_length=1, max_length=3)
    y_jel: list[str] = Field(min_length=1, max_length=3)
    evidence: list[Evidence] = Field(min_length=1)

    @model_validator(mode="after")
    def paper_evidence_only(self) -> Self:
        if any(e.origin != "paper_text" for e in self.evidence):
            raise ValueError("DesignExtraction requires paper_text evidence")
        validate_self_design(self)
        validate_quote_policy(self.evidence)
        return self


class DesignCard(DesignContent):
    card_id: NonEmpty
    paper_id: PaperId
    source: Literal["self", "ccie_light"]
    ccie_paper_id: str | None = None
    extraction_meta: ExtractionMeta

    @model_validator(mode="after")
    def valid_card_id(self) -> Self:
        if self.card_id != f"D:{self.paper_id}":
            raise ValueError("Design card_id must be D:<paper_id>")
        if self.source == "self":
            if not self.evidence or any(e.origin != "paper_text" for e in self.evidence):
                raise ValueError("self DesignCard requires paper_text evidence")
            validate_self_design(self)
        elif self.jel_source != "ccie":
            raise ValueError("ccie_light requires jel_source=ccie")
        elif any(e.origin != "ccie_snippet" for e in self.evidence):
            raise ValueError("ccie_light DesignCard allows only ccie_snippet evidence")
        return self


class ThreatContent(SchemaModel):
    motif_id: MotifId
    motif_other_label: str | None = None
    threat_statement: NonEmpty
    mechanism: NonEmpty
    bias_direction: Literal["upward", "downward", "ambiguous", "inference_only", "unknown"]
    response_type: Literal[
        "diagnostic_test", "robustness_check", "alternative_estimator",
        "alternative_design", "sensitivity_bound", "argument_only",
        "acknowledged_not_addressed", "not_addressed",
    ]
    response_detail: str
    response_outcome: Literal["passed", "mixed", "failed", "na"]
    severity: Literal["high", "medium", "low"]
    severity_rationale: NonEmpty
    data_requirements: str
    evidence: list[Evidence] = Field(min_length=1)

    @model_validator(mode="after")
    def other_label_required(self) -> Self:
        if any(e.origin != "paper_text" for e in self.evidence):
            raise ValueError("Threat evidence must originate from paper_text")
        validate_quote_policy(self.evidence)
        if self.motif_id.value == "GEN-OTHER" and not (
            self.motif_other_label and self.motif_other_label.strip()
        ):
            raise ValueError("GEN-OTHER requires a nonempty motif_other_label")
        return self


class ExtractedThreat(ThreatContent):
    """One run's threat; aggregation computes card_id and agreement later."""

    design: Design
    card_kind: Literal["generic", "instance"]
    raised_by: Literal["authors", "comment", "method_paper"]

    @model_validator(mode="after")
    def motif_matches_design(self) -> Self:
        allowed = {m.id for m in _taxonomy.motifs_for(self.design)}
        if self.motif_id.value not in allowed:
            raise ValueError(f"Motif {self.motif_id.value} is not valid for {self.design}")
        return self


class ThreatExtraction(SchemaModel):
    # An empty list is valid: do not force an LLM to invent a threat.
    threats: list[ExtractedThreat]


@lru_cache(maxsize=12)
def threat_response_model(design: Design, role: str) -> type[ThreatExtraction]:
    """Constrain the response schema to the source document's design and role."""
    if role not in {"method", "applied", "original", "comment"}:
        raise ValueError("Unsupported threats source role")
    allowed = _taxonomy.motifs_for(design)
    motif_enum = Enum(
        f"MotifId_{design}", {m.id.replace("-", "_"): m.id for m in allowed}, type=str,
    )
    kind = "generic" if role == "method" else "instance"
    raised = "method_paper" if role == "method" else "comment" if role == "comment" else "authors"
    item = create_model(
        f"ExtractedThreat_{design}_{role}", __base__=ExtractedThreat,
        motif_id=(motif_enum, ...), design=(Literal[design], ...),
        card_kind=(Literal[kind], ...), raised_by=(Literal[raised], ...),
    )
    return create_model(
        f"ThreatExtraction_{design}_{role}", __base__=ThreatExtraction,
        threats=(list[item], ...),
    )


class ThreatCard(ExtractedThreat):
    card_id: NonEmpty
    paper_id: PaperId
    agreement: float = Field(ge=0, le=1)
    layer: Layer

    @model_validator(mode="after")
    def layer_matches_taxonomy(self) -> Self:
        if self.layer != _taxonomy.layer_of(self.motif_id.value):
            raise ValueError("ThreatCard layer must match the motif's taxonomy layer")
        return self

    @model_validator(mode="after")
    def valid_card_id(self) -> Self:
        prefix = f"T:{self.paper_id}:{self.motif_id.value}"
        suffix = self.card_id.removeprefix(prefix)
        if self.card_id != prefix and not (
            self.card_id.startswith(prefix + ":")
            and suffix[1:].isascii()
            and suffix[1:].isdigit()
            and int(suffix[1:]) >= 1
        ):
            raise ValueError("Threat card_id must be T:<paper_id>:<motif_id>[:n]")
        return self


class CritiqueExtraction(SchemaModel):
    critique_type: Literal["comment", "reply", "rejoinder"]
    venue: str
    year: int = Field(ge=1)
    authors: list[NonEmpty]
    motif_ids: list[MotifId]
    critique_summary: NonEmpty
    verdict: Literal["overturned", "weakened", "survives", "disputed"]
    evidence: list[Evidence] = Field(min_length=1)

    @model_validator(mode="after")
    def paper_evidence_only(self) -> Self:
        if any(e.origin != "paper_text" for e in self.evidence):
            raise ValueError("Critique evidence must originate from paper_text")
        return self


class CritiqueEvidence(Evidence):
    source_paper_id: PaperId


class CritiquePairExtraction(CritiqueExtraction):
    evidence: list[CritiqueEvidence] = Field(min_length=1)


@lru_cache(maxsize=32)
def critique_response_model(source_ids: tuple[str, ...], design: Design) -> type[CritiquePairExtraction]:
    if not source_ids or len(set(source_ids)) != len(source_ids):
        raise ValueError("Unique source documents required")
    allowed = _taxonomy.motifs_for(design)
    motif_enum = Enum(f"CritiqueMotifId_{design}",
                      {m.id.replace("-", "_"):m.id for m in allowed}, type=str)
    evidence_model = create_model("CritiqueEvidenceForPair", __base__=CritiqueEvidence,
                                  source_paper_id=(Literal[source_ids], ...))

    @model_validator(mode="after")
    def all_documents_have_evidence(self):
        if {e.source_paper_id for e in self.evidence} != set(source_ids):
            raise ValueError("At least one evidence passage from each supplied source is required")
        validate_quote_policy(self.evidence)
        return self

    return create_model(
        f"CritiqueExtraction_{design}", __base__=CritiquePairExtraction,
        critique_type=(Literal["comment"], ...),
        motif_ids=(list[motif_enum], ...),
        evidence=(list[evidence_model], Field(min_length=len(source_ids))),
        __validators__={"all_documents_have_evidence":all_documents_have_evidence},
    )


class CritiqueCard(CritiqueExtraction):
    card_id: NonEmpty
    target_paper_id: PaperId
    critique_paper_id: PaperId
    reply_paper_id: PaperId | None = None

    @model_validator(mode="after")
    def valid_card_id(self) -> Self:
        if self.card_id != f"C:{self.critique_paper_id}":
            raise ValueError("Critique card_id must be C:<critique_paper_id>")
        return self


class QuerySpec(SchemaModel):
    x_concept: NonEmpty
    y_concept: NonEmpty
    x_query_en: NonEmpty | None = None
    y_query_en: NonEmpty | None = None
    x_jel_guess: list[str] = Field(default_factory=list)
    y_jel_guess: list[str] = Field(default_factory=list)
    design: Design
    design_subtype: str
    variation_source: str
    unit: str
    sample: str
    suspected_motifs: list[MotifId] = Field(default_factory=list)
    expansion_terms: list[str] = Field(default_factory=list)
    as_of_year: int | None = Field(default=None, ge=1)
    exclude_paper_ids: list[PaperId] = Field(default_factory=list)


Variable = Annotated[str, Field(pattern=r"^[A-Za-z_][A-Za-z0-9_]{0,31}$")]


class AnalysisRoles(SchemaModel):
    unit: Variable | None = None
    time: Variable | None = None
    outcome: list[Variable] = Field(min_length=1)
    treat: Variable | None = None
    first_treat: Variable | None = None
    dose: Variable | None = None
    instrument: list[Variable] = Field(default_factory=list)
    endog: Variable | None = None
    controls: list[Variable] = Field(default_factory=list)
    cluster: Variable | None = None
    weight: Variable | None = None
    shares_file: str | None = None
    shocks_file: str | None = None
    share_vars: list[Variable] = Field(default_factory=list)
    shock_var: Variable | None = None


class MainAnalysis(SchemaModel):
    template_id: NonEmpty
    params: dict = Field(default_factory=dict)


class PlannedDiagnostic(SchemaModel):
    diag_id: NonEmpty
    motif_ids: list[MotifId] = Field(min_length=1)
    params: dict = Field(default_factory=dict)
    why: NonEmpty


class DataRequirement(SchemaModel):
    role: NonEmpty
    description: NonEmpty
    level: NonEmpty
    required: bool


class AnalysisPlan(SchemaModel):
    slug: Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,63}$")]
    design: Design
    design_subtype: NonEmpty
    estimand: NonEmpty
    roles: AnalysisRoles
    main: MainAnalysis
    diagnostics: list[PlannedDiagnostic] = Field(default_factory=list)
    data_requirements: list[DataRequirement]

    @model_validator(mode="after")
    def matches_templates_and_ledger(self, info: ValidationInfo) -> Self:
        from p2c.stata.catalog import load_diagnostics
        from p2c.config import project_root

        catalog = load_diagnostics()
        if len({d.diag_id for d in self.diagnostics}) != len(self.diagnostics):
            raise ValueError("Duplicate diagnostics are not permitted")
        if self.main.template_id in {d.diag_id for d in self.diagnostics}:
            raise ValueError("The main template must not be repeated as a diagnostic")
        ledger = (info.context or {}).get("ledger_motifs")
        if self.diagnostics and ledger is None:
            raise ValueError("AnalysisPlan validation requires ledger_motifs context")
        roles = self.roles.model_dump()
        from p2c.stata.render import names, PLAN_PARAMS, COMMON_PARAMS, horizon_values
        if len(set(self.roles.outcome)) != len(self.roles.outcome):
            raise ValueError("Duplicate outcomes are not permitted")
        for key, value in roles.items():
            if value and not key.endswith("_file"):
                names(value)
        if self.roles.weight:
            raise ValueError("Weighted templates are not implemented; do not silently ignore weight")
        for template_id, params, motifs, is_main in [
            (self.main.template_id, self.main.params, [], True),
            *((d.diag_id, d.params, [m.value for m in d.motif_ids], False) for d in self.diagnostics),
        ]:
            if template_id not in catalog:
                raise ValueError(f"Unknown template: {template_id}")
            template = catalog[template_id]
            if template.design != self.design or (is_main and template.kind != "main"):
                raise ValueError(f"Template {template_id} does not match plan design/main kind")
            if not (project_root()/"templates/stata"/(template_id+".do")).is_file():
                raise ValueError(f"Template {template_id} is registered but not implemented")
            unknown = set(params) - PLAN_PARAMS.get(template_id, set()) - COMMON_PARAMS
            if unknown:
                raise ValueError(f"Unsupported parameters for {template_id}: {', '.join(sorted(unknown))}")
            if params.get("horizons") is not None:
                horizon_values(params["horizons"])
            if params.get("controls") and params["controls"] != self.roles.controls:
                raise ValueError("Put controls in roles.controls; conflicting params.controls is not applied")
            missing = [r for r in template.roles if not roles.get(r)]
            if missing:
                raise ValueError(f"Missing roles for {template_id}: {', '.join(missing)}")
            missing_params = [p for p in template.params_required
                              if (roles.get(p) if p == "cluster" else params.get(p)) in (None, "", [], {})]
            if missing_params:
                raise ValueError(f"Missing required parameters for {template_id}: {', '.join(missing_params)}")
            if set(motifs) - set(ledger or []):
                raise ValueError(f"Diagnostic {template_id} motifs must appear in the ledger")
            if set(motifs) - template.covered_motifs:
                raise ValueError(f"Diagnostic {template_id} does not cover the requested motifs")
        return self


EXPORT_MODELS: tuple[type[BaseModel], ...] = (
    Evidence, ExtractionMeta, DesignCard, ThreatCard, CritiqueCard, QuerySpec,
    DesignExtraction, ExtractedThreat, ThreatExtraction, CritiqueExtraction,
    CritiqueEvidence, CritiquePairExtraction, AnalysisPlan,
)


def export_schemas(
    output_dir: Path, *, limit: int | None = None, dry_run: bool = False
) -> list[Path]:
    """Export deterministically; skip identical existing artifacts on reruns."""
    if limit is not None and limit < 0:
        raise ValueError("limit must be nonnegative")
    models = EXPORT_MODELS if limit is None else EXPORT_MODELS[:limit]
    paths = []
    for model in models:
        target = output_dir / f"{model.__name__}.json"
        paths.append(target)
        if dry_run:
            continue
        contents = json.dumps(model.model_json_schema(), ensure_ascii=False, indent=2) + "\n"
        output_dir.mkdir(parents=True, exist_ok=True)
        if not target.exists() or target.read_text(encoding="utf-8") != contents:
            target.write_text(contents, encoding="utf-8")
    return paths

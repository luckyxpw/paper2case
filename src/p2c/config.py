"""Validated YAML configuration; paths are relative to the project, not cwd."""

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field


class SettingsModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


Stage = Literal["design", "threats", "critique"]


class StageSampling(SettingsModel):
    max_chars: int = Field(default=300000, gt=0)
    temperature: float | None = Field(default=0.0, ge=0, le=1)
    max_tokens: int = Field(default=8192, gt=0)


class ThreatSampling(StageSampling):
    max_chars: int = Field(default=500000, gt=0)
    temperature: float | None = Field(default=0.7, ge=0, le=1)
    max_tokens: int = Field(default=16000, ge=16000)


class CritiqueSampling(StageSampling):
    max_chars: int = Field(default=500000, gt=0)


class StagesConfig(SettingsModel):
    design: StageSampling = Field(default_factory=StageSampling)
    threats: ThreatSampling = Field(default_factory=ThreatSampling)
    critique: CritiqueSampling = Field(default_factory=CritiqueSampling)


class LLMConfig(SettingsModel):
    provider: Literal["auto", "codex_cli", "claude_cli", "openai", "anthropic", "deepseek"] = "auto"
    model: str = ""
    base_url: str = Field(default="https://api.deepseek.com/beta", min_length=1)
    thinking: bool = False
    codex_bin: Path | None = None
    temperature: float | None = Field(default=0.0, ge=0, le=1)
    max_tokens: int = Field(default=8192, gt=0)
    timeout_seconds: float = Field(default=120, gt=0)
    stages: StagesConfig = Field(default_factory=StagesConfig)
    max_concurrency: int = Field(default=2, ge=1)
    cli_timeout_seconds: float = Field(default=300, gt=0)

    def for_stage(self, stage: Stage) -> "LLMConfig":
        if stage not in {"design", "threats", "critique"}:
            raise ValueError(f"Unknown extraction stage: {stage}")
        sampling = getattr(self.stages, stage)
        return self.model_copy(update=sampling.model_dump(exclude={"max_chars"}))


class ExtractConfig(SettingsModel):
    n_runs: int = Field(default=3, gt=0)


class TextConfig(SettingsModel):
    max_chars: int = Field(default=300000, gt=0)


class EvidenceConfig(SettingsModel):
    min_ratio: float = Field(default=90, ge=0, le=100)


class StataConfig(SettingsModel):
    exe: Path | None = None
    timeout_seconds: float = Field(default=600, gt=0)


class EvalConfig(SettingsModel):
    e2e_timeout_seconds: float = Field(default=1200, gt=0)


class PathsConfig(SettingsModel):
    taxonomy: Path = Path("specs/threat_taxonomy_v1.yaml")
    schemas: Path = Path("specs/schemas")
    manifest: Path = Path("data/manifest")
    raw_pdfs: Path = Path("data/raw/pdfs")
    raw_ccie: Path = Path("data/raw/ccie")
    text: Path = Path("data/text")
    prompts: Path = Path("prompts")
    kb: Path = Path("kb")
    database: Path = Path("kb/kb.duckdb")
    index: Path = Path("kb/index")
    llm_cache: Path = Path("cache/llm")
    outputs: Path = Path("outputs")
    reports: Path = Path("reports")
    eval: Path = Path("eval")


class AppConfig(SettingsModel):
    llm: LLMConfig = Field(default_factory=LLMConfig)
    extract: ExtractConfig = Field(default_factory=ExtractConfig)
    text: TextConfig = Field(default_factory=TextConfig)
    evidence: EvidenceConfig = Field(default_factory=EvidenceConfig)
    stata: StataConfig = Field(default_factory=StataConfig)
    eval: EvalConfig = Field(default_factory=EvalConfig)
    paths: PathsConfig = Field(default_factory=PathsConfig)


def project_root() -> Path:
    """Find the selected checkout from this module, independent of shell startup."""
    for candidate in Path(__file__).resolve().parents:
        if (candidate / "pyproject.toml").is_file() and (
            candidate / "specs/threat_taxonomy_v1.yaml"
        ).is_file():
            return candidate
    raise FileNotFoundError("Project root not found; pass an explicit root to load_config.")


def load_config(path: Path | None = None, *, root: Path | None = None) -> AppConfig:
    """Load config.yaml and resolve every configured path against its project root."""
    if root is None:
        root = path.parent.parent if path is not None and path.is_absolute() else project_root()
    root = root.resolve()
    config_path = path if path is not None else root / "configs/config.yaml"
    if not config_path.is_absolute():
        config_path = root / config_path
    data = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Configuration must be a YAML mapping: {config_path}")
    config = AppConfig.model_validate(data)
    if config.llm.codex_bin is not None:
        binary = config.llm.codex_bin.expanduser()
        config.llm.codex_bin = (binary if binary.is_absolute() else root / binary).resolve()
    if config.stata.exe is not None:
        binary = config.stata.exe.expanduser()
        config.stata.exe = (binary if binary.is_absolute() else root / binary).resolve()
    config.paths = PathsConfig.model_validate(
        {
            name: (value if value.is_absolute() else root / value).resolve()
            for name, value in config.paths
        }
    )
    return config

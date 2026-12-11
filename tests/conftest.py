from pathlib import Path

import httpx
import pytest

from p2c.config import AppConfig, LLMConfig, PathsConfig


@pytest.fixture(autouse=True)
def prohibit_network(monkeypatch):
    """An accidental real SDK call must fail this entire test run immediately."""
    def reject(*args, **kwargs):
        pytest.fail("Tests must not make real HTTP/LLM requests")

    monkeypatch.setattr(httpx.Client, "send", reject)
    monkeypatch.setattr(httpx.AsyncClient, "send", reject)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


@pytest.fixture
def config(tmp_path: Path) -> AppConfig:
    return AppConfig(
        llm=LLMConfig(provider="openai", model="mock-model"),
        paths=PathsConfig(llm_cache=tmp_path / "cache/llm"),
    )


@pytest.fixture
def threat_payload():
    return {
        "design": "DID", "card_kind": "instance", "motif_id": "DID-PT-TREND",
        "threat_statement": "处理组和对照组可能具有不同的潜在趋势。",
        "mechanism": "处理组已有趋势会被错误归因于政策。",
        "bias_direction": "ambiguous", "raised_by": "authors",
        "response_type": "diagnostic_test", "response_detail": "报告事件研究。",
        "response_outcome": "passed", "severity": "low",
        "severity_rationale": "标准诊断已通过。", "data_requirements": "处理前面板数据",
        "evidence": [{"quote": "We examine pre-treatment trends.", "page": 2}],
    }


@pytest.fixture
def design_payload():
    return {
        "title": "示例论文", "authors": ["Example"], "year": 2020, "venue": "Test",
        "research_question": "示例问题", "x_concept": "政策", "y_concept": "就业",
        "x_variable": "treated", "y_variable": "employment", "unit_of_analysis": "county",
        "sample_scope": "2000–2010", "design": "DID", "design_subtype": "canonical_2x2",
        "x_jel": ["J12"], "y_jel": ["J21"], "jel_source": "inferred",
        "variation_source": "policy", "main_spec": "unit and year FE", "key_result": "not stated",
        "evidence": [{"quote": "Exact quote", "page": 1}],
        "paper_id": "example2020", "card_id": "D:example2020", "source": "self",
        "extraction_meta": {"model": "mock", "run_id": "0", "created_at": "2026-11-07T00:00:00Z"},
    }

import pytest

from p2c.extract.aggregate import aggregate_runs, assign_card_ids
from p2c.schemas import ExtractedThreat


def threat(payload, **updates):
    return ExtractedThreat.model_validate(payload | updates)


def supported(payload, **updates):
    return threat(payload, **({"evidence": [{"quote": "A verified passage.", "page": 1, "verified": True}]} | updates))


def test_agreement_counts_distinct_runs_and_selects_most_verified_evidence(threat_payload):
    item = threat(threat_payload)
    better = supported(threat_payload, response_detail="Best-supported extraction", evidence=[
        {"quote": "First exact quote.", "page": 1, "verified": True},
        {"quote": "Second exact quote.", "page": 1, "verified": True},
    ])
    result = aggregate_runs("original2020", [[item, item], [better], []])
    assert len(result) == 1 and result[0]["card"].agreement == 2/3
    assert result[0]["retained"] and result[0]["selected_run"] == 1
    assert result[0]["card"].response_detail == "Best-supported extraction"
    assert result[0]["card"].layer == "identification"
    assert result[0]["motif_support_runs"] == [0, 1]


def test_one_run_is_lowconf_and_distinct_mechanisms_keep_separate_suffixes(threat_payload):
    a = supported(threat_payload, threat_statement="Institutional differences create a persistent confounding pretrend.")
    b = supported(threat_payload, threat_statement="Weather shocks move only treated counties in specific years.")
    result = aggregate_runs("original2020", [[a, b], [], []])
    assert len(result) == 2 and all(e["card"].agreement == 1/3 and not e["retained"] for e in result)
    assert len({e["card"].card_id for e in result}) == 2
    with pytest.raises(ValueError):
        aggregate_runs("original2020", [])


def test_original_comment_cards_cannot_overwrite_each_other(threat_payload):
    base = aggregate_runs("original2020", [[supported(threat_payload)] for _ in range(3)])[0]
    original = base | {"source_paper_id": "original2020"}
    comment = base | {"source_paper_id": "comment2021", "card": base["card"].model_copy(update={"raised_by": "comment"})}
    first = assign_card_ids([original, comment])
    second = assign_card_ids([comment, original])
    assert [e["card"].card_id for e in first] == [e["card"].card_id for e in second]
    assert len({e["card"].card_id for e in first}) == 2
    assert all(e["card"].paper_id == "original2020" for e in first)


def test_case_and_punctuation_do_not_create_distinct_threats(threat_payload):
    a = supported(threat_payload, threat_statement="Different trends before adoption create spurious effects.")
    b = supported(threat_payload, threat_statement="DIFFERENT TRENDS BEFORE ADOPTION CREATE SPURIOUS EFFECTS!")
    result = aggregate_runs("original2020", [[a], [b], []])
    assert len(result) == 1 and result[0]["card"].agreement == 2/3 and result[0]["retained"]
    assert result[0]["statement_support_runs"] == [0, 1]


def test_stable_motif_without_repeated_cluster_keeps_one_best_evidenced_fallback(threat_payload):
    a = supported(threat_payload, threat_statement="Endogenous adoption follows a local economic recession.")
    b = supported(threat_payload, threat_statement="Anticipatory migration changes the composition of measured residents.",
                  evidence=[{"quote": "First passage.", "page": 1, "verified": True},
                            {"quote": "Second passage.", "page": 2, "verified": True}])
    entries = aggregate_runs("original2020", [[a], [b], []])
    kept = [e for e in entries if e["retained"]]
    assert len(entries) == 2 and len(kept) == 1
    assert kept[0]["selected_run"] == 1 and kept[0]["card"].agreement == 2/3
    assert kept[0]["statement_support_runs"] == [1]
    assert kept[0]["selection_reason"] == "best_evidenced_singleton_fallback"
    assert all(e["motif_support_runs"] == [0, 1] for e in entries)


def test_repeated_clusters_each_keep_card_but_singleton_does_not(threat_payload):
    a = supported(threat_payload, threat_statement="Economic recession drives endogenous adoption.")
    b = supported(threat_payload, threat_statement="Migration changes which residents are measured.")
    c = supported(threat_payload, threat_statement="Weather shocks contaminate comparisons.")
    entries = aggregate_runs("original2020", [[a, b, c], [a, b], []])
    assert len(entries) == 3
    assert sum(e["retained"] for e in entries) == 2
    assert all(e["card"].agreement == 2/3 for e in entries)
    assert [e["selection_reason"] for e in entries if not e["retained"]] == ["singleton_beside_repeated_cluster"]


def test_unverified_repeated_cluster_cannot_borrow_evidence_from_singleton(threat_payload):
    a = threat(threat_payload, threat_statement="Economic recession drives endogenous adoption.")
    b = supported(threat_payload, threat_statement="Migration changes which residents are measured.")
    entries = aggregate_runs("original2020", [[a, b], [a], []])
    assert not any(e["retained"] for e in entries)
    assert {e["selection_reason"] for e in entries} == {"no_verified_evidence", "singleton_beside_repeated_cluster"}

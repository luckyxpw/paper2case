from p2c.evaluation.diagnostics import attribute_misses,find_threat_cards
from test_retrieval import store,threat


def case():
    return {"gold_query_spec":{"design":"IV"},"as_of_year":2000,"exclude_paper_ids":["heldout"],
            "gold_motifs":["IV-WEAK","IV-EXCLUSION","IV-INDEPENDENCE"],"gold_primary":["IV-WEAK"]}


def test_miss_attribution_distinguishes_temporal_coverage_retrieval_and_judgment():
    s=store(threat=[threat("future",1,motif="IV-WEAK",design="IV",year=2004),
                   threat("heldout",1,motif="IV-WEAK",design="IV",year=1990),
                   threat("eligible",1,motif="IV-EXCLUSION",design="IV",year=1990)])
    rows={r["motif_id"]:r for r in attribute_misses(s,case(),[],retrieved={"T:eligible":"IV-EXCLUSION"})}
    assert rows["IV-WEAK"]["category"]=="extraction_coverage" and rows["IV-WEAK"]["global_card_count"]==2
    assert rows["IV-WEAK"]["eligible_card_count"]==0
    assert rows["IV-EXCLUSION"]["category"]=="judgment_or_reranking"
    assert rows["IV-INDEPENDENCE"]["category"]=="extraction_coverage" and rows["IV-INDEPENDENCE"]["global_card_count"]==0
    assert next(r for r in attribute_misses(s,case(),[]) if r["motif_id"]=="IV-EXCLUSION")["category"]=="retrieval_miss"
    assert all(r["category"]=="runtime_failure" for r in attribute_misses(s,case(),[],runtime_status="failed"))


def test_nested_native_mcp_json_is_decoded_without_using_query_arguments_as_evidence():
    data={"content":[{"type":"text","text":'{"results":[{"card_id":"T:example:IV-WEAK","motif_id":"IV-WEAK"}]}'}]}
    assert find_threat_cards(data)=={"T:example:IV-WEAK":"IV-WEAK"}


def test_e2e_availability_includes_applicable_cross_design_grep_fallback():
    s=store(threat=[threat("cross",1,motif="ANY-DATA-ERROR",design="IV",year=1990)])
    c={"gold_query_spec":{"design":"DID"},"as_of_year":2000,"exclude_paper_ids":[],
       "gold_motifs":["ANY-DATA-ERROR"],"gold_primary":["ANY-DATA-ERROR"]}
    assert attribute_misses(s,c,[])[0]["category"]=="extraction_coverage"
    assert attribute_misses(s,c,[],scope="all_tools")[0]["category"]=="retrieval_miss"

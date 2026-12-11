from copy import deepcopy

from p2c.retrieval.demo import distributable


def test_public_report_omits_ccie_payload_without_changing_local_evidence():
    self_card={"card_id":"D:self","source":"self","evidence":[{"quote":"Exact quote.\nSecond line."}]}
    raw={"grep":{"results":[self_card,{"card_id":"D:ccie-1","source":"ccie_light","research_question":"private"}]},
         "D":{"method_usage":[{"source":"ccie","share_of_empirical_papers":.3}],
              "threat_rates":[{"source":"self","n":4}]}}
    original=deepcopy(raw)
    public=distributable(raw)
    assert raw==original
    assert public["grep"]["results"]==[self_card]
    assert public["grep"]["ccie_results_kept_local"]==1
    assert public["D"]["method_usage"]==[]
    assert public["D"]["threat_rates"]==raw["D"]["threat_rates"]
    assert "local report" in public["D"]["method_usage_note"]

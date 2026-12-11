"""Deterministic T05 examples and leak checks; raw CCIE responses stay local."""

import json
from pathlib import Path

from p2c.retrieval.common import load_store,related_ids
from p2c.retrieval.a_same_question import search_same_question
from p2c.retrieval.b_isomorphic import search_isomorphic_threats
from p2c.retrieval.d_base_rate import get_base_rates
from p2c.retrieval.cards import get_card
from p2c.retrieval.grep import grep_kb

EXAMPLES=[
    {"name":"staggered_did","label":"Staggered provincial policy and employment",
     "A":{"x":"staggered provincial policy adoption","y":"employment wages labor supply",
          "x_jel":["J18"],"y_jel":["J21","J31"],"design":"DID",
          "expansion_terms":["difference in differences","event study","staggered treatment"],"k":5},
     "B":{"design":"DID","motif_ids":["DID-TWFE-STAGGERED","DID-PT-TREND","DID-ANTICIPATION"],
          "threat_text":"heterogeneous treatment effects already treated controls differential pretrends",
          "query_fields":["J"],"k":8},
     "D":{"design":"DID","motif_ids":["DID-TWFE-STAGGERED","DID-PT-TREND"],"field":"J"}},
    {"name":"rainfall_iv","label":"Rainfall instrument for agricultural income and conflict",
     "A":{"x":"agricultural income economic growth","y":"civil conflict",
          "x_jel":["O13","Q14"],"y_jel":["D74"],"design":"IV",
          "expansion_terms":["rainfall shocks","weather instrument","rainfall growth levels"],"k":5},
     "B":{"design":"IV","motif_ids":["IV-INSTRUMENT-SPEC","IV-EXCLUSION","ANY-DYNAMICS","IV-WEAK"],
          "threat_text":"rainfall growth mean reversion income conflict persistence instrument construction weak first stage",
          "query_fields":["O"],"k":8},
     "D":{"design":"IV","motif_ids":["IV-INSTRUMENT-SPEC","IV-EXCLUSION"],"field":"O"}},
    {"name":"bartik_ssiv","label":"Import shocks and local labor markets",
     "A":{"x":"Chinese import competition trade exposure","y":"local employment wages labor markets",
          "x_jel":["F14","F16"],"y_jel":["J21","J31"],"design":"SSIV",
          "expansion_terms":["Bartik","shift share","industry shares","China shock"],"k":5},
     "B":{"design":"SSIV","motif_ids":["SSIV-SHOCKS","SSIV-SHARES","SSIV-INFERENCE","IV-WEAK"],
          "threat_text":"correlated industry shocks endogenous exposure shares shock level inference weak instruments",
          "query_fields":["F"],"k":8},
     "D":{"design":"SSIV","motif_ids":["SSIV-SHOCKS","SSIV-SHARES"],"field":"F"}},
]


def distributable(result):
    """Keep CCIE cards and method-frequency rows in local artifacts only."""
    if isinstance(result,list):
        return [distributable(row) for row in result
                if not isinstance(row,dict) or row.get("source") not in {"ccie_light","ccie"}]
    if isinstance(result,dict):
        public={key:distributable(value) for key,value in result.items()}
        if result.get("method_usage"):
            public["method_usage_note"]="CCIE-derived method-frequency rows are available only in the local report."
        if isinstance(result.get("results"),list):
            omitted=len(result["results"])-len(public["results"])
            if omitted:public["ccie_results_kept_local"]=omitted
        return public
    return result


def run_examples(config,*,limit=None,dry_run=False):
    if limit is not None and limit<0:raise ValueError("limit must be nonnegative")
    queries=EXAMPLES if limit is None else EXAMPLES[:limit]
    if dry_run:return {"dry_run":True,"queries":queries}
    store=load_store(config)
    raw=[];portable=[]
    for query in queries:
        result={"name":query["name"],"label":query["label"],"requests":query,
                "A":search_same_question(store,**query["A"]),
                "B":search_isomorphic_threats(store,**query["B"]),
                "D":get_base_rates(store,**query["D"])}
        raw.append(result)
        portable.append(distributable({k:v for k,v in result.items() if k!="A"}) |
                        {"A_summary":{"returned":len(result["A"]["results"]),
                                      "self_results":sum(r["source"]=="self" for r in result["A"]["results"])}})
    excluded=["miguel2004conflict"]
    params={"design":"IV","motif_ids":["IV-INSTRUMENT-SPEC","IV-EXCLUSION","ANY-DYNAMICS"],
            "threat_text":"rainfall growth mean reversion agricultural income conflict persistence",
            "query_fields":["O"],"as_of_year":2004,"exclude_paper_ids":excluded,"k":10}
    result=search_isomorphic_threats(store,**params)
    assert all(r["available_year"]<=2004 and not set(excluded)&related_ids(r) for r in result["results"])
    assert all("C:ciccone2011conflict" not in r["linked_critique_ids"] for r in result["results"])
    hidden=[c["card_id"] for c in store.threat if c["source_paper_id"]=="ciccone2011conflict"]
    hidden+=["C:ciccone2011conflict"]
    blocked={}
    for identifier in hidden:
        cutoff=get_card(store,identifier,as_of_year=2004)
        exclusion=get_card(store,identifier,exclude_paper_ids=excluded)
        assert cutoff["card"] is None and exclusion["card"] is None
        blocked[identifier]={"cutoff_only":cutoff,"exclude_only":exclusion}
    grep=grep_kb(store,"Ciccone|rainfall",as_of_year=2004,exclude_paper_ids=excluded)
    assert all(r.get("source_paper_id")!="ciccone2011conflict" for r in grep["results"])
    proof={"request":params,"B":result,"get_card_rejections":blocked,"grep":grep,
           "checks":{"all_results_available_by_2004":True,"target_and_comment_excluded":True,
                     "future_linked_critiques_absent":True,"cutoff_and_exclusion_independently_enforced":True}}
    examples_path=config.paths.reports/"T05_examples_local.json"
    examples_path.write_text(json.dumps(raw,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    md=["# T05 local examples (CCIE row-level content; do not redistribute)",""]
    for item in raw:md+=["## "+item["label"],"","~~~json",json.dumps(item,ensure_ascii=False,indent=2),"~~~",""]
    (config.paths.reports/"T05_examples_local.md").write_text("\n".join(md),encoding="utf-8")
    (config.paths.reports/"T05_examples.json").write_text(json.dumps(portable,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (config.paths.reports/"T05_leakage_demo_local.json").write_text(json.dumps(proof,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (config.paths.reports/"T05_leakage_demo.json").write_text(json.dumps(distributable(proof),ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    samples={"design":get_card(store,"D:miguel2004conflict"),
             "comment":get_card(store,"T:miguel2004conflict:IV-INSTRUMENT-SPEC:1"),
             "critique":get_card(store,"C:ciccone2011conflict")}
    (config.paths.reports/"T05_get_card.json").write_text(json.dumps(samples,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return {"queries":[{"name":r["name"],"A":len(r["A"]["results"]),"B":len(r["B"]["results"]),
                       "B_quota":r["B"]["quota"],"D":len(r["D"]["threat_rates"])} for r in raw],
            "leakage_checks":proof["checks"]}

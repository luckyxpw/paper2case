import json
from copy import deepcopy

import numpy as np
import pytest

from p2c.retrieval.common import Store,load_store
from p2c.retrieval.a_same_question import search_same_question
from p2c.retrieval.b_isomorphic import search_isomorphic_threats
from p2c.retrieval.d_base_rate import get_base_rates
from p2c.retrieval.cards import get_card,list_taxonomy
from p2c.retrieval.grep import grep_kb
from p2c.taxonomy import load_taxonomy
from p2c.kb.build import build_kb
from test_kb import corpus


class Scores:
    def __init__(self,values):self.values=np.array(values,dtype=float)
    def get_scores(self,tokens):return self.values


def design(pid="original",year=2000,**changes):
    return {"card_id":"D:"+pid,"paper_id":pid,"source":"self","year":year,"available_year":year,
            "title":"Policy and employment","research_question":"Policy changes employment.",
            "x_jel":["J21"],"y_jel":["J31"],"design":"DID","extraction_meta":{},"evidence":[],**changes}


def threat(pid,index,*,kind="instance",field="J",motif="DID-PT-TREND",design="DID",year=2000,**changes):
    return {"card_id":f"T:{pid}:{motif}:{index}","paper_id":pid,"source_paper_id":pid,
            "available_year":year,"design":design,"card_kind":kind,"raised_by":"authors",
            "motif_id":motif,"fields":[field] if field else [],"threat_statement":"Parallel trends and policy adoption.",
            "mechanism":"Trends confound the comparison.","response_type":"not_addressed","severity":"medium",
            "evidence":[{"quote":"A quoted passage.","page":7,"origin":"paper_text","verified":True}],
            "provenance":{},"linked_critique_ids":[],**changes}


def store(**kwargs):
    return Store(design=kwargs.pop("design",[]),threat=kwargs.pop("threat",[]),
                 critique=kwargs.pop("critique",[]),taxonomy=load_taxonomy(),**kwargs)


def test_a_filters_future_before_normalization_and_applies_jel_and_design_bonuses():
    a=design()
    b=design("other",x_jel=["I21"],y_jel=["I31"],design="IV")
    future=design("future",2020)
    s=store(design=[a,b,future],indexes={"a":(Scores([8,8,1000]),[c["card_id"] for c in [a,b,future]])})
    result=search_same_question(s,"policy","employment",x_jel=["J21"],y_jel=["J31"],design="DID",as_of_year=2004)
    assert [c["card_id"] for c in result["results"]]==["D:original","D:other"]
    assert result["results"][0]["score"]==pytest.approx(1.7)
    assert not search_same_question(s,"x","y",as_of_year=1999)["results"]


def test_b_ssiv_inherits_iv_and_motif_boost_outranks_nonmatching_text():
    a=threat("iv",1,motif="IV-WEAK",design="IV")
    b=threat("ssiv",1,motif="SSIV-SHOCKS",design="SSIV")
    bad=threat("did",1)
    s=store(threat=[a,b,bad],indexes={"b":(Scores([.1,.9,100]),[c["card_id"] for c in [a,b,bad]])})
    found=search_isomorphic_threats(s,"SSIV",motif_ids=["IV-WEAK"],threat_text="weak instrument",k=10)
    assert [c["card_id"] for c in found["results"]]==[a["card_id"],b["card_id"]]
    assert found["results"][0]["score_components"]["motif"]==1
    with pytest.raises(ValueError):search_isomorphic_threats(s,"IV",motif_ids=["DID-PT-TREND"])


def test_b_generic_follows_applicable_motif_across_source_designs_and_keeps_filters():
    method=threat("ssivmethod",1,kind="generic",motif="IV-EXCLUSION",design="SSIV")
    unrelated=threat("unrelated",1,kind="generic",motif="IV-WEAK",design="IV")
    instance=threat("ssivinstance",1,motif="IV-EXCLUSION",design="SSIV")
    s=store(threat=[method,unrelated,instance])
    result=search_isomorphic_threats(s,"IV",motif_ids=["IV-EXCLUSION"])
    assert [c["card_id"] for c in result["results"]]==[method["card_id"]]
    assert not search_isomorphic_threats(s,"IV",motif_ids=["IV-EXCLUSION"],as_of_year=1999)["results"]
    assert not search_isomorphic_threats(s,"IV",motif_ids=["IV-EXCLUSION"],exclude_paper_ids=["ssivmethod"])["results"]


def test_b_quota_excludes_generic_and_uses_only_known_instance_fields():
    within=[threat("within"+str(i),1) for i in range(4)]
    outside=[threat("outside"+str(i),1,field="I") for i in range(2)]
    generic=[threat("method"+str(i),1,kind="generic",field="I") for i in range(2)]
    cards=within+outside+generic
    s=store(threat=cards,indexes={"b":(Scores([20,19,18,17,2,1,.1,.1]),[c["card_id"] for c in cards])})
    found=search_isomorphic_threats(s,"DID",motif_ids=["DID-PT-TREND"],query_fields=["J"],
                                  threat_text="trends",cross_field_quota=.5,k=6)
    assert found["quota"]["generic_results"]==2
    assert found["quota"]["instance_results"]==4
    assert found["quota"]["required_cross_field"]==2 and found["quota"]["returned_cross_field"]==2
    assert all(not r["is_cross_field"] for r in found["results"] if r["card_kind"]=="generic")


def test_all_card_routes_exclude_target_comment_and_critique_and_hide_future_links():
    d=design()
    author=threat("original",1)
    comment=threat("original",2,year=2011,source_paper_id="comment2011",raised_by="comment")
    critique={"card_id":"C:comment2011","target_paper_id":"original","critique_paper_id":"comment2011",
              "reply_paper_id":"reply2012","available_year":2012,"year":2006,"critique_summary":"A debate.",
              "motif_ids":["DID-PT-TREND"],"evidence":[]}
    s=store(design=[d],threat=[author,comment],critique=[critique])
    assert get_card(s,"D:original",as_of_year=2010)["linked_critiques"]==[]
    assert not get_card(s,critique["card_id"],as_of_year=2010)["card"]
    assert not grep_kb(s,"debate",as_of_year=2010)["results"]
    for func in (lambda:search_same_question(s,"policy","employment",x_jel=["J21"],exclude_paper_ids=["original"]),
                 lambda:search_isomorphic_threats(s,"DID",exclude_paper_ids=["original"]),
                 lambda:grep_kb(s,".",exclude_paper_ids=["original"])):
        assert not func()["results"]
    assert get_card(s,comment["card_id"],exclude_paper_ids=["original"])["card"] is None
    assert get_card(s,critique["card_id"],exclude_paper_ids=["original"])["card"] is None
    assert get_card(s,comment["card_id"],as_of_year=2004)["card"] is None


def test_get_card_uses_comment_pdf_and_preserves_run_provenance_without_mutation():
    p={"provider":"codex_cli","model_selector":"selected-by-user","selected_run":1,
       "statement_support_runs":[0,1],"motif_support_runs":[0,1,2]}
    c=threat("original",1,source_paper_id="comment2011",raised_by="comment",provenance=p)
    s=store(threat=[c],papers={"original":{"pdf_path":"original.pdf","pdf_exists":True},
                            "comment2011":{"pdf_path":"comment.pdf","pdf_exists":True}})
    before=deepcopy(c)
    full=get_card(s,c["card_id"])
    assert full["card"]["evidence"][0]["pdf_path"]=="comment.pdf"
    assert full["card"]["evidence"][0]["page"]==7
    assert full["provenance"]==p and c==before
    assert search_isomorphic_threats(s,"DID",k=1)["results"][0]["is_comment"]


def test_d_recomputes_excluded_papers_and_returns_clear_warning_and_completed_method_bins():
    a=design(ccie_paper_id="dp1");b=design("second",2001)
    t=threat("original",1)
    s=store(design=[a,b],threat=[t],method_papers=[
        {"paper_id":"dp1","available_year":2000,"empirical":True,"design":"DID","fields":[],"jel_fields":["J"]},
        {"paper_id":"dp2","available_year":2001,"empirical":True,"design":"DID","fields":[],"jel_fields":["J"]},
        {"paper_id":"future","available_year":2011,"empirical":True,"design":"DID","fields":[],"jel_fields":["J"]}])
    result=get_base_rates(s,"DID",motif_ids=["DID-PT-TREND"],as_of_year=2004,exclude_paper_ids=["original"])
    assert result["threat_rates"][0]["n"]==1 and result["threat_rates"][0]["share"]==0
    assert result["method_usage"][0]["n_empirical_papers"]==1
    assert all(r["period_end"]<=2004 for r in result["method_usage"])
    assert result["warnings"] and "n=1" in result["threat_rates"][0]["warning"]
    assert all("future" not in json.dumps(r) for r in result["method_usage"])


def test_loaded_kb_scores_real_index_and_uses_x_jel_for_instance_fields(corpus):
    build_kb(corpus)
    s=load_store(corpus)
    assert len(s.design)==3 and s.threat[0]["fields"]==["J"]
    assert s.threat[1]["fields"]==[]
    assert search_same_question(s,"policy","employment",x_jel=["J12"])["results"]
    assert len(list_taxonomy(s,"SSIV")["motifs"])>len(list_taxonomy(s,"IV")["motifs"])

import json
from types import SimpleNamespace

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from pydantic import ValidationError

from p2c.config import AppConfig,PathsConfig
from p2c.evaluation import cases
from p2c.evaluation.runner import ledger_motifs,run_eval
from test_retrieval import store,threat,Scores


def query(**updates):
    return {"x_concept":"income","y_concept":"conflict","design":"IV","design_subtype":"rainfall",
            "variation_source":"rainfall","unit":"country-year","sample":"rural countries",
            "x_jel_guess":["O13"],"y_jel_guess":["D74"],"suspected_motifs":["IV-EXCLUSION"],
            "expansion_terms":["rainfall"],**updates}


def test_alias_match_catches_working_paper_and_requires_author_confirmation():
    docs=[{"paper_id":"comment","title":"Economic Shocks and Civil Conflict: A Comment", "authors":"Antonio Ciccone"}]
    candidates=[{"paper_id":"DP7081","title":"transitory economic shocks & civil conflict","authors":"antonio ciccone"},
                {"paper_id":"wrong","title":docs[0]["title"],"authors":"Someone Else"}]
    matched=cases.alias_matches(docs,candidates)
    assert [m["ccie_paper_id"] for m in matched]==["ccie-dp7081"]
    assert matched[0]["alias_needs_review"]


def test_opening_sections_omit_damaged_cover_and_stop_before_method_results():
    text,pages=cases.opening_sections([
        {"page":1,"text":"damaged","excluded_from_model":True},
        {"page":2,"text":"Abstract\nPlan and findings\n1 Introduction\ncontext"},
        {"page":3,"text":"More context\n2 Data and Results\nDo not include this"}])
    assert pages==[2,3] and "damaged" not in text and "Do not include" not in text


def test_opening_selector_does_not_treat_long_footnote_or_numbered_premise_as_section():
    footnote="2 We are unaware of any scholarly article that has examined this effect. We have recently"
    premise="2. The colonization strategy was influenced by the feasibility of settlements. In par-"
    text,pages=cases.opening_sections([
        {"page":3,"text":"1 Introduction\n"+footnote+"\nlearned more."},
        {"page":4,"text":premise+"\nticular, conditions differed."},
        {"page":5,"text":"II. Brief Overview of the History\nNot introduction"}])
    assert "learned more" in text and "conditions differed" in text and "Not introduction" not in text


def test_opening_selector_uses_native_columns_and_stops_before_first_data_section():
    text,pages=cases.opening_sections([
        {'page':1,'text':'JSTOR: your use is subject to terms. A cover.'},
        {'page':2,'text':'Spliced layout. I. The Data right-column prose',
         'verification_texts':['Abstract\nA proposed study.\nMore introduction.\nI. The Data\nEmpirical findings must not enter.']}])
    assert pages==[2]
    assert 'More introduction.' in text and 'Empirical findings' not in text
    assert 'JSTOR' not in text and 'Spliced layout' not in text


def test_query_requires_jel_and_design_applicable_motifs():
    assert cases.ReviewQuerySpec.model_validate(query())
    for values in ({"x_jel_guess":[]},{"y_jel_guess":["o1"]},{"suspected_motifs":["DID-PT-TREND"]}):
        with pytest.raises(ValidationError):cases.ReviewQuerySpec.model_validate(query(**values))


def test_make_cases_keeps_gold_out_of_prompt_and_resumes_without_model_calls(tmp_path,monkeypatch):
    config=AppConfig(paths=PathsConfig(eval=tmp_path/"eval",kb=tmp_path/"kb",text=tmp_path/"text",llm_cache=tmp_path/"cache/llm"))
    config.paths.kb.mkdir()
    pq.write_table(pa.Table.from_pylist([{"critique_paper_id":"comment","card_id":"C:comment","motif_ids":["IV-WEAK"]}]),config.paths.kb/"cards_critique.parquet")
    pair={"pair_id":"demo","original_paper_id":"original2001","comment_paper_id":"comment","reply_paper_id":"reply", "design":"IV","expected_motifs":"DO_NOT_SEND"}
    monkeypatch.setattr(cases,"select_pairs",lambda *a,**k:[pair])
    monkeypatch.setattr(cases,"manifest_rows",lambda c:[{"paper_id":pid,"title":pid,"authors":"An Author","year":"2000"} for pid in ["original2001","comment","reply"]])
    monkeypatch.setattr(cases,"read_pages",lambda p:[{"page":3,"text":"1 Introduction\nonly original content"}])
    monkeypatch.setattr(cases,"alias_candidates",lambda c:[])
    calls=[]
    def complete(**kwargs):
        calls.append(kwargs)
        return cases.PlanDraft(idea_text="I plan to study income and conflict using rainfall.",gold_query_spec=cases.ReviewQuerySpec.model_validate(query()))
    client=SimpleNamespace(complete=complete,last_request_hash="hash")
    assert cases.make_cases(config,dry_run=True)["dry_run"] and not calls
    cases.make_cases(config,client=client)
    row=cases.read_jsonl(config.paths.eval/"cases_v1.jsonl")[0]
    assert row["gold_motifs"]==["IV-WEAK"] and row["as_of_year"]==2000
    assert row["gold_primary"]==["IV-WEAK"]
    assert row["needs_review"] and row["alias_needs_review"]
    assert set(row["exclude_paper_ids"])=={"original2001","comment","reply"}
    assert "DO_NOT_SEND" not in calls[0]["user"] and "comment" not in calls[0]["user"]
    assert cases.make_cases(config,client=client)["cases"][0]["status"]=="skipped_existing"
    assert len(calls)==1


def test_ledger_metrics_ignore_prose_low_severity_and_unrelated_columns():
    markdown="""IV-WEAK is mentioned in the introduction, high.
| 母题 | 层(layer) | 严重度 | 状态 |
|---|---|---|---|
| IV-EXCLUSION | identification | **medium** | 待检验 |
| IV-WEAK | inference | low | high IV-INDEPENDENCE |
| IV-INDEPENDENCE | identification | high：核心假设待核实 | 待检验 |
"""
    assert ledger_motifs(markdown)=={"IV-EXCLUSION","IV-INDEPENDENCE"}


def test_terminal_usage_flow_prefix_does_not_change_ledger_scoring():
    from p2c.config import project_root
    import re
    skill=(project_root()/'agent/skills/paper2case/SKILL.md').read_text(encoding='utf-8')
    flow=re.search(r'```text\n(.*?)\n```',skill,re.S).group(1)
    ledger='| 母题 | 层(layer) | 严重度 |\n|---|---|---|\n| IV-WEAK | inference | medium |\n| IV-EXCLUSION | identification | low |'
    wrapped='```text\n'+flow+'\n```\n\n'+ledger
    assert ledger_motifs(wrapped)==ledger_motifs(ledger)=={'IV-WEAK'}
    assert ledger_motifs('```text\n'+flow+'\n```')==set()


def test_mixed_severity_repair_counts_only_ranges_entirely_at_or_above_medium():
    ledger="""| 母题 | 严重度 |
|---|---|
| IV-INDEPENDENCE | high/medium |
| IV-INFERENCE-LEVERAGE | medium/high [推断] |
| IV-WEAK | low/medium [推断] |
| IV-EXCLUSION | **medium**：解释 |
"""
    assert ledger_motifs(ledger,version=1)==set()
    assert ledger_motifs(ledger,version=2)=={"IV-INDEPENDENCE","IV-INFERENCE-LEVERAGE","IV-EXCLUSION"}


def test_formal_eval_gate_before_loading_store_or_calling_model(tmp_path):
    path=tmp_path/"cases.jsonl"
    path.write_text(json.dumps({"case_id":"draft","needs_review":True})+"\n",encoding="utf-8")
    config=AppConfig()
    assert run_eval(config,cases_path=path,dry_run=True)["pending_review"]==["draft"]
    with pytest.raises(ValueError,match="GATE"):run_eval(config,cases_path=path)


def test_retrieval_both_query_modes_enforce_case_filters_and_resume(tmp_path):
    config=AppConfig(paths=PathsConfig(eval=tmp_path,kb=tmp_path/"kb"))
    config.paths.kb.mkdir()
    (config.paths.kb/"build_manifest.json").write_text('{}',encoding="utf-8")
    case={"case_id":"approved","needs_review":False,"alias_needs_review":False,
          "idea_text":"Use rainfall as instrument","as_of_year":2004,"exclude_paper_ids":["excluded"],
          "gold_motifs":["IV-EXCLUSION"],"gold_query_spec":query()}
    path=tmp_path/"cases.jsonl";path.write_text(json.dumps(case)+"\n",encoding="utf-8")
    s=store(threat=[threat("past",1,motif="IV-EXCLUSION",design="IV",year=2000),
                    threat("future",1,motif="IV-WEAK",design="IV",year=2010),
                    threat("excluded",1,motif="IV-WEAK",design="IV",year=2000)])
    calls=[]
    def complete(**kwargs):
        calls.append(kwargs)
        return cases.ReviewQuerySpec.model_validate(query(as_of_year=None,exclude_paper_ids=[]))
    client=SimpleNamespace(complete=complete)
    result=run_eval(config,cases_path=path,store=s,client=client)
    row=result["results"][0]
    assert len(row["retrieval"])==4
    for variant in row["retrieval"].values():
        assert variant["union"]["recall_at_10"]==1
        assert variant["card_ids"]==["T:past:IV-EXCLUSION:1"]
    user=json.loads(calls[0]["user"])
    assert set(user)=={"idea_text","as_of_year","exclude_paper_ids"}
    assert run_eval(config,cases_path=path,store=s,client=client)["results"]==result["results"]
    assert len(calls)==1


def test_t13_retrieval_requires_frozen_queries_and_never_generates(tmp_path):
    config=AppConfig(paths=PathsConfig(eval=tmp_path,kb=tmp_path/'kb'))
    config.paths.kb.mkdir();(config.paths.kb/'build_manifest.json').write_text('{}',encoding='utf-8')
    case={'case_id':'approved','needs_review':False,'alias_needs_review':False,'idea_text':'rainfall',
          'as_of_year':2004,'exclude_paper_ids':[],'gold_motifs':['IV-EXCLUSION'],'gold_query_spec':query()}
    path=tmp_path/'cases.jsonl';path.write_text(json.dumps(case)+'\n',encoding='utf-8')
    def forbidden(**kwargs):raise AssertionError('T13 must not call a model')
    client=SimpleNamespace(complete=forbidden)
    with pytest.raises(ValueError,match='frozen T10b'):
        run_eval(config,phase='method_papers',cases_path=path,client=client)
    frozen=tmp_path/'results_incremental_retrieval.json'
    raw=json.dumps({'results':[{'case_id':'approved','status':'completed','queries':{'automatic':query()}}]})
    frozen.write_text(raw,encoding='utf-8')
    s=store(threat=[threat('past',1,motif='IV-EXCLUSION',design='IV',year=2000)])
    result=run_eval(config,phase='method_papers',cases_path=path,store=s,client=client)
    assert result['results'][0]['automatic_query_source']=='frozen_T10b_incremental'
    assert (tmp_path/'results_method_papers_retrieval.json').exists()
    assert frozen.read_text(encoding='utf-8')==raw
    with pytest.raises(ValueError,match='retrieval-only'):
        run_eval(config,phase='method_papers',mode='e2e',runtime='codex',cases_path=path)


def test_gold_union_uses_only_accepted_comment_cards_and_keeps_primary(tmp_path):
    config=AppConfig(paths=PathsConfig(kb=tmp_path))
    rows=[{"card_id":"comment-card","paper_id":"original","motif_id":"ANY-DYNAMICS","raised_by":"comment"},
          {"card_id":"other-comment","paper_id":"original","motif_id":"IV-WEAK","raised_by":"comment"},
          {"card_id":"author-card","paper_id":"original","motif_id":"IV-EXCLUSION","raised_by":"authors"}]
    pq.write_table(pa.Table.from_pylist(rows),tmp_path/"cards_threat.parquet")
    pq.write_table(pa.Table.from_pylist([rows[1]|{"motif_id":"ANY-DATA-ERROR"}]),tmp_path/"cards_threat_lowconf.parquet")
    (tmp_path/"cards_threat_provenance.json").write_text(json.dumps([
        {"card_id":"comment-card","source_paper_id":"comment","retained":True},
        {"card_id":"other-comment","source_paper_id":"other","retained":True}]),encoding="utf-8")
    result=cases.case_labels(config,{"critique_paper_id":"comment","card_id":"C:comment","motif_ids":["IV-INSTRUMENT-SPEC"]})
    assert result["gold_primary"]==["IV-INSTRUMENT-SPEC"]
    assert result["gold_motifs"]==["ANY-DYNAMICS","IV-INSTRUMENT-SPEC"]
    assert result["gold_label_sources"]["retained_comment_card_ids"]==["comment-card"]


def test_no_motif_ablation_changes_rank_and_reports_primary_separately(tmp_path):
    config=AppConfig(paths=PathsConfig(eval=tmp_path,kb=tmp_path/"kb"))
    config.paths.kb.mkdir();(config.paths.kb/"build_manifest.json").write_text('{}',encoding="utf-8")
    case={"case_id":"ablation","needs_review":False,"alias_needs_review":False,"idea_text":"rainfall idea",
          "as_of_year":2004,"exclude_paper_ids":[],"gold_motifs":["IV-WEAK","IV-EXCLUSION"],
          "gold_primary":["IV-EXCLUSION"],"gold_query_spec":query()}
    path=tmp_path/"cases.jsonl";path.write_text(json.dumps(case)+"\n",encoding="utf-8")
    cards=[threat("excluded_rank",1,motif="IV-EXCLUSION",design="IV")]+[
        threat("weak"+str(i),1,motif="IV-WEAK",design="IV") for i in range(11)]
    s=store(threat=cards,indexes={"b":(Scores([0,*range(100,89,-1)]),[r["card_id"] for r in cards])})
    client=SimpleNamespace(complete=lambda **k:cases.ReviewQuerySpec.model_validate(query()))
    result=run_eval(config,cases_path=path,client=client,store=s)
    for source in ("reviewed","automatic"):
        variants=result["results"][0]["retrieval"]
        assert variants[source+"_as_is"]["primary"]["recall_at_10"]==1
        assert variants[source+"_no_motifs"]["primary"]["recall_at_10"]==0
        assert variants[source+"_no_motifs"]["union"]["recall_at_10"]==.5


def test_e2e_failures_stay_in_denominator_and_resume_only_unfinished(tmp_path,monkeypatch):
    config=AppConfig(paths=PathsConfig(eval=tmp_path,kb=tmp_path/"kb"))
    config.paths.kb.mkdir();(config.paths.kb/"build_manifest.json").write_text('{}',encoding="utf-8")
    base={"needs_review":False,"alias_needs_review":False,"idea_text":"research idea","as_of_year":2000,
          "exclude_paper_ids":[],"gold_motifs":["IV-WEAK","IV-EXCLUSION"],"gold_primary":["IV-WEAK"]}
    path=tmp_path/"cases.jsonl"
    path.write_text("".join(json.dumps(base|{"case_id":case_id})+"\n" for case_id in ["one","two"]),encoding="utf-8")
    calls=[];state={"fail":True}
    def runtime(*args,**kwargs):
        calls.append(kwargs["run_id"])
        if kwargs["run_id"].endswith("two") and state["fail"]:return {"status":"failed"}
        return {"status":"completed","artifact_writer":"runner_structured_output","ledger_created_by_runtime":False,
                "ledger_markdown":"| 母题 | 严重度 |\n|---|---|\n| IV-WEAK | medium |"}
    monkeypatch.setattr("p2c.evaluation.runner.run_skill",runtime)
    result=run_eval(config,mode="e2e",runtime="claude",cases_path=path)
    assert result["phase"]=="repaired" and result["ledger_parser_version"]==2
    assert result["summary"]["e2e"]["union"]["macro_motif_recall_medium_plus"]==.25
    assert result["summary"]["e2e"]["primary"]["macro_motif_recall_medium_plus"]==.5
    assert result["artifact_writes"]=={"native_model":0,"adapter":1,"not_written":1}
    state["fail"]=False
    result=run_eval(config,mode="e2e",runtime="claude",cases_path=path)
    assert calls==["eval:one","eval:two","eval:two"]
    assert result["summary"]["e2e"]["primary"]["macro_motif_recall_medium_plus"]==1


def test_tool_supported_metric_does_not_reward_prior_knowledge():
    from p2c.evaluation.runner import tool_supported_metrics
    case={"gold_motifs":["IV-WEAK","IV-EXCLUSION"],"gold_primary":["IV-WEAK"]}
    result=tool_supported_metrics(case,{"IV-WEAK","IV-EXCLUSION"},{"T:observed":"IV-EXCLUSION"})
    assert result["union"]["tool_evidence_hit_rate"]==.5
    assert result["primary"]["tool_evidence_hit_rate"]==0
    assert result["predicted_without_tool_support"]==["IV-WEAK"]
    # Merely receiving a card without predicting the motif is not a hit either.
    assert tool_supported_metrics(case,set(),{"T:observed":"IV-WEAK"})["union"]["tool_evidence_hit_rate"]==0


def test_expanded_retrieval_preserves_baseline_and_freezes_automatic_query(tmp_path):
    config=AppConfig(paths=PathsConfig(eval=tmp_path,kb=tmp_path/"kb"))
    config.paths.kb.mkdir();(config.paths.kb/"build_manifest.json").write_text('{}',encoding="utf-8")
    case={"case_id":"frozen","needs_review":False,"alias_needs_review":False,"idea_text":"income and conflict",
          "as_of_year":2004,"exclude_paper_ids":[],"gold_motifs":["IV-EXCLUSION"],"gold_query_spec":query()}
    path=tmp_path/"cases.jsonl";path.write_text(json.dumps(case)+"\n",encoding="utf-8")
    baseline=tmp_path/"results_baseline_retrieval.json"
    baseline.write_text(json.dumps({"results":[{"case_id":"frozen","status":"completed","queries":{"automatic":query()}}]}),encoding="utf-8")
    before=baseline.read_bytes()
    def no_call(**kwargs):raise AssertionError("Frozen queries must not invoke any provider")
    result=run_eval(config,phase="expanded",cases_path=path,store=store(threat=[threat("past",1,motif="IV-EXCLUSION",design="IV",year=2000)]),client=SimpleNamespace(complete=no_call))
    assert result["results"][0]["automatic_query_source"]=="frozen_T07_baseline"
    assert result["summary"]["reviewed_as_is"]["tool_supported"]["union"]["macro_tool_evidence_hit_rate"]==1
    assert baseline.read_bytes()==before
    assert (tmp_path/"results_expanded_retrieval.json").exists()


def test_incremental_retrieval_preserves_T10_and_reuses_its_automatic_query(tmp_path):
    config=AppConfig(paths=PathsConfig(eval=tmp_path,kb=tmp_path/'kb'))
    config.paths.kb.mkdir();(config.paths.kb/'build_manifest.json').write_text('{}',encoding='utf-8')
    case={'case_id':'shared','needs_review':False,'alias_needs_review':False,'idea_text':'income and conflict',
          'as_of_year':2004,'exclude_paper_ids':[],'gold_motifs':['IV-EXCLUSION'],'gold_query_spec':query()}
    path=tmp_path/'cases.jsonl';path.write_text(json.dumps(case)+'\n',encoding='utf-8')
    baseline=tmp_path/'results_expanded_retrieval.json'
    baseline.write_text(json.dumps({'results':[{'case_id':'shared','status':'completed','queries':{'automatic':query()}}]}),encoding='utf-8')
    before=baseline.read_bytes()
    def no_call(**kwargs):raise AssertionError('Existing QuerySpec must be frozen')
    result=run_eval(config,phase='incremental',cases_path=path,store=store(threat=[threat('past',1,motif='IV-EXCLUSION',design='IV',year=2000)]),client=SimpleNamespace(complete=no_call))
    assert result['results'][0]['automatic_query_source']=='frozen_T10_expanded'
    assert baseline.read_bytes()==before
    assert (tmp_path/'results_incremental_retrieval.json').exists()


def test_adding_a_reviewed_case_preserves_completed_native_results(tmp_path,monkeypatch):
    config=AppConfig(paths=PathsConfig(eval=tmp_path,kb=tmp_path/'kb',llm_cache=tmp_path/'cache/llm'))
    config.paths.kb.mkdir();(config.paths.kb/'build_manifest.json').write_text('{}',encoding='utf-8')
    base={'needs_review':False,'alias_needs_review':False,'idea_text':'A prospective study','as_of_year':1996,
          'exclude_paper_ids':[],'gold_motifs':['IV-WEAK'],'gold_primary':['IV-WEAK']}
    path=tmp_path/'cases.jsonl'
    path.write_text(json.dumps(base|{'case_id':'existing'})+'\n',encoding='utf-8')
    calls=[]
    def runtime(*a,**k):
        calls.append(k['run_id'])
        return {'status':'completed','elapsed_seconds':123.0,'cached':False,
                'ledger_markdown':'| 母题 | 严重度 |\n|---|---|\n| IV-WEAK | medium |'}
    monkeypatch.setattr('p2c.evaluation.runner.run_skill',runtime)
    first=run_eval(config,mode='e2e',runtime='codex',phase='incremental',cases_path=path)
    path.write_text(''.join(json.dumps(base|{'case_id':pid})+'\n' for pid in ['existing','new']),encoding='utf-8')
    second=run_eval(config,mode='e2e',runtime='codex',phase='incremental',cases_path=path)
    assert calls==['eval:existing','eval:new']
    assert second['results'][0]==first['results'][0]
    assert second['results'][0]['outcome']['elapsed_seconds']==123.0

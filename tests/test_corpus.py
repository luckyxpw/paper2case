import json

from p2c.config import AppConfig, PathsConfig
from p2c.corpus import same_source, quota_since
from p2c.extract.resume import fingerprints


def test_corpus_report_stores_relative_outputs_without_changing_runtime_paths(tmp_path):
    from p2c.corpus import write_corpus_report
    c=AppConfig(paths=PathsConfig(taxonomy=tmp_path/'specs/taxonomy.yaml'))
    result={'import':{'outputs':[str(tmp_path/'kb/cards.parquet'),str(tmp_path/'reports/T01_ccie.md')]}}
    path=tmp_path/'reports/T13_corpus_audit.json'
    write_corpus_report(c,path,result)
    saved=json.loads(path.read_text(encoding='utf-8'))
    assert saved['import']['outputs']==['kb/cards.parquet','reports/T01_ccie.md']
    assert result['import']['outputs'][0]==str(tmp_path/'kb/cards.parquet')
    write_corpus_report(c,path,saved)
    assert json.loads(path.read_text(encoding='utf-8'))==saved


def test_logical_resume_is_provider_neutral_but_not_prompt_neutral():
    payload={"system":"fixed prompt","user":"paper text","llm":{"provider":"auto","model":"","stages":{"design":{"max_chars":300000}}}}
    original, compatible=fingerprints(payload)
    switched,_=fingerprints(payload|{"llm":payload["llm"]|{"provider":"codex_cli"}})
    changed,_=fingerprints(payload|{"user":"a revised PDF"})
    assert original in compatible and switched in compatible
    assert changed not in compatible


def test_resume_requires_source_hash_and_quota_check_uses_this_run_only(tmp_path):
    config=AppConfig(paths=PathsConfig(llm_cache=tmp_path/"cache/llm"))
    state=tmp_path/"cache/threats/paper/run_0.json"
    state.parent.mkdir(parents=True)
    state.write_text(json.dumps({"pdf_sha256":"old"}),encoding="utf-8")
    assert same_source(config,"paper","old")
    assert not same_source(config,"paper","replacement")
    (state.parent/"run_1.json").write_text(json.dumps({"pdf_sha256":"replacement"}),encoding="utf-8")
    assert not same_source(config,"paper","old")
    config.paths.llm_cache.mkdir()
    (config.paths.llm_cache/"usage.jsonl").write_text(
        json.dumps({"error_type":"CLIRateLimit"})+"\n"+json.dumps({"error_type":None})+"\n",encoding="utf-8")
    assert quota_since(config,0)
    assert not quota_since(config,1)


def test_incomplete_three_run_source_is_quarantined_without_losing_checkpoints(tmp_path, monkeypatch):
    from p2c import corpus
    config=AppConfig(paths=PathsConfig(kb=tmp_path/"kb",reports=tmp_path/"reports",llm_cache=tmp_path/"cache/llm"))
    monkeypatch.setattr(corpus,"manifest_rows",lambda c:[{"paper_id":"method","role":"method"}])
    monkeypatch.setattr(corpus,"cards_at",lambda *args:[])
    folder=tmp_path/"cache/threats/method";folder.mkdir(parents=True)
    for i in range(2):
        (folder/f"run_{i}.json").write_text(json.dumps({"pdf_sha256":"same","response":{"threats":[]}}),encoding="utf-8")
    audit={"papers":[{"paper_id":"method","status":"converted","pdf_sha256":"same"}]}
    first=corpus.admission(config,audit)
    assert first["excluded_papers"]=={"method":["threats_incomplete"]}
    assert len(list(folder.glob('*.json')))==2
    (folder/"run_2.json").write_text((folder/"run_0.json").read_text(encoding="utf-8"),encoding="utf-8")
    assert corpus.admission(config,audit)["excluded_papers"]=={}


def test_design_disagreement_is_quarantined_without_rewriting_the_card(tmp_path, monkeypatch, design_payload):
    from p2c import corpus
    from p2c.schemas import DesignCard
    card=DesignCard.model_validate(design_payload)
    before=card.model_dump(mode='json')
    config=AppConfig(paths=PathsConfig(kb=tmp_path/"kb",reports=tmp_path/"reports",llm_cache=tmp_path/"cache/llm",text=tmp_path/"text"))
    monkeypatch.setattr(corpus,"manifest_rows",lambda c:[{"paper_id":card.paper_id,"role":"applied","design":"IV"}])
    monkeypatch.setattr(corpus,"cards_at",lambda c,name,model:[card] if name=='cards_design_self.parquet' else [])
    monkeypatch.setattr(corpus,"read_pages",lambda p:[{"page":1,"text":card.evidence[0].quote}])
    result=corpus.admission(config,{"papers":[{"paper_id":card.paper_id,"status":"converted","pdf_sha256":"source"}]})
    assert 'design_conflicts_with_manifest' in result['excluded_papers'][card.paper_id]
    assert card.model_dump(mode='json')==before


def test_same_pdf_with_a_changed_facet_or_comment_target_is_not_reused(threat_payload):
    from p2c.corpus import reusable_threats
    row={'paper_id':'paper','target_paper_id':'paper','design':'DID','role':'applied'}
    state={'pdf_sha256':'same','target_paper_id':'paper','response':{'threats':[threat_payload]}}
    states=[state,state,state]
    assert reusable_threats(row,states,'same',3)
    assert not reusable_threats(row|{'design':'IV'},states,'same',3)
    assert not reusable_threats(row|{'target_paper_id':'another'},states,'same',3)
    assert not reusable_threats(row|{'role':'method'},states,'same',3)


def test_requested_reextraction_runs_the_stage_and_keeps_other_cards_reused(tmp_path, monkeypatch, design_payload):
    from p2c import corpus
    from p2c.schemas import DesignCard
    card=DesignCard.model_validate(design_payload)
    c=AppConfig(paths=PathsConfig(kb=tmp_path/'kb',reports=tmp_path/'reports',llm_cache=tmp_path/'cache/llm'))
    row={'paper_id':card.paper_id,'role':'applied','design':card.design}
    monkeypatch.setattr(corpus,'run_import',lambda c,**k:{})
    monkeypatch.setattr(corpus,'run_pairs',lambda c,**k:{})
    monkeypatch.setattr(corpus,'run_text',lambda c,**k:{'papers':[{'paper_id':card.paper_id,'status':'skipped','pdf_sha256':'same'}]})
    monkeypatch.setattr(corpus,'manifest_rows',lambda c:[row])
    monkeypatch.setattr(corpus,'cards_at',lambda c,name,model:[card] if name=='cards_design_self.parquet' else [])
    monkeypatch.setattr(corpus,'same_source',lambda *a:True)
    monkeypatch.setattr(corpus,'select_pairs',lambda c:[])
    monkeypatch.setattr(corpus,'run_threats',lambda *a,**k:{})
    monkeypatch.setattr(corpus,'admission',lambda *a,**k:{})
    monkeypatch.setattr(corpus,'build_kb',lambda c:{})
    monkeypatch.setattr(corpus,'kb_stats',lambda c:{})
    calls=[]
    monkeypatch.setattr(corpus,'run_design',lambda c,**k:calls.append(k['paper_ids']) or {})
    first=corpus.run_corpus(c,report_prefix='T10b')
    assert not calls and first['design_reused']==[card.paper_id]
    second=corpus.run_corpus(c,report_prefix='T10b',reextract_paper_ids=[card.paper_id])
    assert calls==[[card.paper_id]] and second['design_reused']==[]
    assert (c.paths.reports/'T10b_corpus_audit.json').exists()
    assert not (c.paths.reports/'T10_corpus_audit.json').exists()
    assert c.llm.provider=='auto'


def test_report_prefix_cannot_escape_reports_directory(tmp_path):
    import pytest
    from p2c.corpus import run_corpus
    with pytest.raises(ValueError,match='safe filename'):
        run_corpus(AppConfig(),report_prefix='../other',dry_run=True)


def test_provider_failure_stops_before_admission_and_publication(tmp_path,monkeypatch):
    from p2c import corpus
    c=AppConfig(paths=PathsConfig(kb=tmp_path/'kb',reports=tmp_path/'reports',llm_cache=tmp_path/'cache/llm'))
    row={'paper_id':'method','role':'method','design':'IV'}
    monkeypatch.setattr(corpus,'run_import',lambda *a,**k:{})
    monkeypatch.setattr(corpus,'run_pairs',lambda *a,**k:{})
    monkeypatch.setattr(corpus,'run_text',lambda *a,**k:{'papers':[{'paper_id':'method','status':'converted','pdf_sha256':'same'}]})
    monkeypatch.setattr(corpus,'manifest_rows',lambda c:[row])
    monkeypatch.setattr(corpus,'cards_at',lambda *a:[])
    monkeypatch.setattr(corpus,'select_pairs',lambda c:[])
    calls=[]
    def fail(runtime,**kwargs):
        calls.append((runtime.llm.provider,kwargs))
        return {'failed':1,'cancelled':2}
    monkeypatch.setattr(corpus,'run_threats',fail)
    monkeypatch.setattr(corpus,'admission',lambda *a,**k: (_ for _ in ()).throw(AssertionError('must not admit')))
    monkeypatch.setattr(corpus,'build_kb',lambda *a,**k: (_ for _ in ()).throw(AssertionError('must not publish')))
    result=corpus.run_corpus(c,provider='codex_cli',report_prefix='T13',stop_on_provider_failure=True)
    assert result['status']=='stopped_after_provider_failure' and result['kb_rebuilt'] is False
    assert calls==[('codex_cli',{'paper_ids':['method'],'full_corpus':True,'provider_stopped':False,'stop_on_provider_failure':True})]
    assert c.llm.provider=='auto'
    assert (c.paths.reports/'T13_corpus_audit.json').is_file()

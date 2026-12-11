import copy
import json
from types import SimpleNamespace

import pytest

from p2c.config import AppConfig,PathsConfig
from p2c.evaluation.cases import save_cases
from p2c.evaluation.design_runner import idea_retrieval,run_design_eval,rescore_design_eval
from p2c.evaluation.runtime import (SkillResult,audit_calls,materialize_artifacts,
                                   skill_bundle_fingerprint)
from p2c.evaluation.runner import run_eval
from p2c.evaluation.cases import ReviewQuerySpec
from test_evaluation import query
from test_idea_only import case,options,registry


def response(**updates):
    values=dict(query_spec=ReviewQuerySpec.model_validate(query()),conclusion='Draft',
        confirmation_choices=['zero','one','two','three'],ledger_markdown='| 母题 | 严重度 |\n| IV-WEAK | medium |',
        design_options_json=json.dumps(options()))
    return SkillResult(**(values|updates))


def test_new_response_preserves_selection_and_materializes_both_candidate_files(tmp_path):
    result=response()
    saved=materialize_artifacts(tmp_path,result,{})
    directory=tmp_path/'paper2case_outputs/study'
    assert json.loads((directory/'design_options.json').read_text(encoding='utf-8'))==options()
    assert (directory/'design_options.md').is_file()
    assert saved['design_options_matches_response'] and saved['design_suggestion_triggered']
    assert saved['design_options_writer']=='runner_structured_output'
    assert saved['design_options']['selection']['source']=='evaluation_recommended'


def test_legacy_response_creates_no_candidate_artifact(tmp_path):
    result=response(confirmation_choices=['one','two','three'],design_options_json=None)
    saved=materialize_artifacts(tmp_path,result,{})
    assert not saved['design_suggestion_triggered']
    assert not (tmp_path/'paper2case_outputs/study/design_options.json').exists()


def test_native_candidate_file_is_preserved_and_mismatch_is_visible(tmp_path):
    directory=tmp_path/'paper2case_outputs/study';directory.mkdir(parents=True)
    native=options(('IV','IV'))
    (directory/'design_options.json').write_text(json.dumps(native),encoding='utf-8')
    saved=materialize_artifacts(tmp_path,response(),{})
    assert saved['design_options_writer']=='runtime' and not saved['design_options_matches_response']
    assert saved['design_options']==native


@pytest.mark.parametrize('value',('not json','[]'))
def test_invalid_inner_json_is_reported_without_fabricating_a_candidate(tmp_path,value):
    saved=materialize_artifacts(tmp_path,response(design_options_json=value),{})
    assert saved['design_options_error']=='invalid_design_options_json'
    assert saved['design_options'] is None


def test_malformed_nested_candidate_data_cannot_crash_transport(tmp_path):
    malformed={'candidates':[{'option_id':'A','basis':'not an object','data_requirements':None,'threats':None}],
               'selection':None,'coverage':None}
    saved=materialize_artifacts(tmp_path,response(design_options_json=json.dumps(malformed)),{})
    assert saved['design_options']==malformed


def test_compatibility_markdown_renders_supplied_options_instead_of_an_empty_file(tmp_path):
    from p2c.evaluation.runtime import render_design_options
    data={'options':[{'option_id':'O1','design':'SSIV','subtype':'enclave',
        'variation_source':'[推断] Historical settlement', 'evidence_card_ids':['D:prior'],
        'data':{'variables':['wages'],'years':'1980-2000'},'main_motifs':['IV-WEAK'],
        'threat_evidence':[{'card_id':'T:prior:IV-WEAK','layer':'inference'}]}],
        'recommended_option_id':'O1'}
    markdown=render_design_options(data)
    assert 'O1 · SSIV' in markdown and 'D:prior' in markdown and '1980-2000' in markdown
    assert 'T:prior:IV-WEAK' in markdown


def test_markdown_keeps_evidence_gaps_and_limitations_from_the_raw_model_data():
    from p2c.evaluation.runtime import render_design_options
    data={'options':[{'option_id':'O1','design':'SSIV','evidence_gaps':'No direct shock evidence',
        'limitations':['Unknown measurement comparability'],'inference_labels':['Sample extension'],
        'independence_and_selection_risk':'Selection requires evidence','required_arguments':'Timing needs verification'}]}
    markdown=render_design_options(data)
    assert all(value in markdown for value in ('No direct shock evidence','Unknown measurement comparability',
        'Sample extension','Selection requires evidence','Timing needs verification'))


def test_markdown_keeps_research_filters_and_precedent_groups():
    from p2c.evaluation.runtime import render_design_options
    data={'research':{'x':'school supply','y':'earnings'},'as_of_year':2001,'exclude_paper_ids':['original'],
        'precedent_groups':[{'design':'IV','card_count':1,'representative_card_ids':['D:prior'],
                             'verification_note':'unverified clue'}],
        'out_of_scope_alternatives':[{'design':'RDD','note':'[推断] Outside v1'}]}
    markdown=render_design_options(data)
    assert all(value in markdown for value in ('school supply','earnings','2001','original','D:prior','unverified clue','Outside v1'))


def test_reference_changes_invalidate_the_skill_bundle_fingerprint(tmp_path):
    source=tmp_path/'SKILL.md';source.write_text('same entry',encoding='utf-8')
    references=tmp_path/'references';references.mkdir()
    ref=references/'design-options.md';ref.write_text('one',encoding='utf-8')
    before=skill_bundle_fingerprint(source)
    ref.write_text('two',encoding='utf-8')
    assert skill_bundle_fingerprint(source)!=before


def test_installer_backups_do_not_change_the_source_reference_manifest(tmp_path):
    source=tmp_path/'source/SKILL.md';source.parent.mkdir()
    installed=tmp_path/'installed/SKILL.md';installed.parent.mkdir()
    for path in (source,installed):
        path.write_text('entry',encoding='utf-8')
        (path.parent/'references').mkdir()
        (path.parent/'references/options.md').write_text('current',encoding='utf-8')
    (installed.parent/'references/options.md.p2c-backup-1').write_text('old',encoding='utf-8')
    assert skill_bundle_fingerprint(installed,reference_files=['references/options.md'])==skill_bundle_fingerprint(source)


def test_initial_jel_guess_is_validated_without_forcing_post_selection_codes():
    q=ReviewQuerySpec.model_validate(query(as_of_year=2001,exclude_paper_ids=['excluded'])).model_dump(mode='json')
    initial={'x_jel':['I25'],'y_jel':['J31'],'as_of_year':2001,'exclude_paper_ids':['excluded']}
    calls=[{'tool':'search_same_question','status':'completed','arguments':initial}]
    assert not audit_calls(calls,q,allow_design_suggestion=True)['jel_violations']
    assert audit_calls(calls,q)['jel_violations']
    initial['x_jel']=[]
    assert audit_calls(calls,q,allow_design_suggestion=True)['jel_violations']
    initial['x_jel']=['I25'];initial['exclude_paper_ids']=[]
    assert audit_calls(calls,q,allow_design_suggestion=True)['filter_violations']


def approved_rows():
    rows=[]
    for index in range(2):
        c=case()
        c.update(case_id='idea-'+str(index),type='idea_only',idea_text='A question with no design '+str(index),
                 needs_review=False,alias_needs_review=False,
                 review_only={'gold_secret':'MUST NOT ENTER MODEL'},retrieval_query={'x':'x','y':'y'})
        rows.append(c)
    return rows


def setup_eval(tmp_path,monkeypatch,rows=None):
    config=AppConfig(paths=PathsConfig(eval=tmp_path/'eval',llm_cache=tmp_path/'cache/llm'))
    save_cases(config.paths.eval/'cases_v1.jsonl',rows or approved_rows())
    monkeypatch.setattr('p2c.evaluation.design_runner.publication_fingerprint',lambda config:'kb')
    monkeypatch.setattr('p2c.evaluation.design_runner.skill_bundle_fingerprint',lambda source:'skill')
    monkeypatch.setattr('p2c.evaluation.design_runner.load_trace',lambda *a:{'path':'synthetic','cards':registry(),'calls':[]})
    monkeypatch.setattr('p2c.evaluation.design_runner.frozen_coverage',lambda config,cases,**kwargs:
        ({'by_case':{}},{'kb_fingerprint':'kb','snapshot_sha256':'snapshot','snapshot_file':'synthetic'}))
    return config


def completed_outcome():
    return {'status':'completed','ledger_markdown':'| 母题 | 严重度 |\n| IV-WEAK | medium |',
        'result':{'confirmation_choices':['zero','one','two','three']},
        'design_options':options(),'design_options_matches_response':True,'design_suggestion_triggered':True}


def test_run_once_resume_and_gold_input_separation(tmp_path,monkeypatch):
    config=setup_eval(tmp_path,monkeypatch)
    calls=[]
    def run(config,**kwargs):
        calls.append(kwargs)
        assert kwargs['runtime']=='codex' and 'review_only' not in kwargs and 'gold_design' not in kwargs
        assert 'MUST NOT ENTER MODEL' not in json.dumps(kwargs)
        return completed_outcome()
    first=run_design_eval(config,runtime='codex',runtime_runner=run)
    second=run_design_eval(config,runtime='codex',runtime_runner=run)
    assert len(calls)==2 and first['status']==second['status']=='attempted_all'
    assert second['summary']['idea_only']['design_hit']=={'passed':2,'total':2}


def test_failed_attempt_is_not_retried_and_resume_continues_unattempted_cases(tmp_path,monkeypatch):
    config=setup_eval(tmp_path,monkeypatch)
    calls=[]
    def run(config,**kwargs):
        calls.append(kwargs['idea_text'])
        return {'status':'failed','error':'CLIRateLimit'} if len(calls)==1 else completed_outcome()
    first=run_design_eval(config,runtime='codex',runtime_runner=run)
    assert first['status']=='stopped_after_runtime_failure' and len(calls)==1
    second=run_design_eval(config,runtime='codex',runtime_runner=run)
    assert second['status']=='attempted_all' and len(calls)==2 and len(set(calls))==2


def test_changed_generation_context_and_input_cannot_repeat_paid_cases(tmp_path,monkeypatch):
    config=setup_eval(tmp_path,monkeypatch)
    calls=[]
    def run(config,**kwargs):calls.append(kwargs);return completed_outcome()
    run_design_eval(config,runtime='codex',runtime_runner=run)
    config.eval.e2e_timeout_seconds+=1
    with pytest.raises(ValueError,match='generation context changed'):
        run_design_eval(config,runtime='codex',runtime_runner=run)
    config.eval.e2e_timeout_seconds-=1
    rows=approved_rows();rows[0]['idea_text']='Changed input'
    save_cases(config.paths.eval/'cases_v1.jsonl',rows)
    with pytest.raises(ValueError,match='model input changed'):
        run_design_eval(config,runtime='codex',runtime_runner=run)
    assert len(calls)==2


@pytest.mark.parametrize('old_version',(None,'before_negation_fix'))
def test_rescoring_reads_journals_and_never_calls_a_model_even_after_context_changes(tmp_path,monkeypatch,old_version):
    config=setup_eval(tmp_path,monkeypatch)
    calls=[]
    def run(config,**kwargs):calls.append(kwargs);return completed_outcome()
    run_design_eval(config,runtime='codex',runtime_runner=run)
    target=config.paths.eval/'results_design_suggestion_e2e_codex.json'
    previous=json.loads(target.read_text(encoding='utf-8'))
    previous['scoring_version']=old_version
    target.write_text(json.dumps(previous),encoding='utf-8')
    config.eval.e2e_timeout_seconds+=1
    monkeypatch.setattr('p2c.evaluation.design_runner.run_skill',lambda *a,**k:pytest.fail('Must not invoke a model'))
    result=rescore_design_eval(config)
    assert result['rescore_llm_calls']==0 and len(calls)==2
    assert result['summary']['idea_only']['design_hit']=={'passed':2,'total':2}
    assert result['scoring_history'][0]['summary']==previous['summary']
    assert rescore_design_eval(config)['scoring_history']==result['scoring_history']


def test_review_gate_dry_run_limit_zero_and_wrong_runtime_precede_calls(tmp_path,monkeypatch):
    rows=approved_rows();rows[0]['needs_review']=True
    config=setup_eval(tmp_path,monkeypatch,rows)
    assert run_design_eval(config,runtime='codex',dry_run=True)['pending_review']==['idea-0']
    assert run_design_eval(config,runtime='codex',limit=0)['cases']==[]
    with pytest.raises(ValueError,match='GATE'):run_design_eval(config,runtime='codex')
    with pytest.raises(ValueError,match='only runtime codex'):run_design_eval(config,runtime='claude')


def test_legacy_phases_keep_the_retro_population(tmp_path,monkeypatch):
    rows=approved_rows()+[{'case_id':'retro-one','type':'retro','needs_review':False,'alias_needs_review':False}]
    config=setup_eval(tmp_path,monkeypatch,rows)
    assert run_eval(config,dry_run=True)['cases']==['retro-one']
    assert len(run_eval(config,phase='design_suggestion',runtime='codex',mode='e2e',dry_run=True)['cases'])==3
    assert len(run_eval(config,phase='design_suggestion',runtime='codex',mode='retrieval',dry_run=True)['cases'])==2


def test_topical_retrieval_omits_design_and_reports_both_sources(monkeypatch):
    def search(store,**kwargs):
        assert 'design' not in kwargs and kwargs['k']==30
        assert kwargs['as_of_year']==2009 and kwargs['exclude_paper_ids']==['excluded','ccie-w8710']
        return {'eligible_cards':10,'results':[
            {'card_id':'D:one','design':'DID','source':'self','available_year':1990},
            {'card_id':'D:two','design':'DID','source':'ccie_light','available_year':1991},
            {'card_id':'D:three','design':'IV','source':'ccie_light','available_year':1992}]}
    monkeypatch.setattr('p2c.evaluation.design_runner.search_same_question',search)
    c=case();c['retrieval_query']={'x':'x','y':'y'}
    result=idea_retrieval(object(),c)
    assert result['design_shares']['DID']=={'count':2,'fraction':2/3,'self':1,'ccie_light':1}
    assert result['returned_card_ids']==['D:one','D:two','D:three']
    assert len(result['self_cards'])==1 and all(c['source']=='self' for c in result['self_cards'])


def test_validation_runs_only_two_ideas_in_a_separate_namespace(tmp_path,monkeypatch):
    rows=approved_rows()+[{'case_id':'retro-one','type':'retro','needs_review':False,'alias_needs_review':False}]
    config=setup_eval(tmp_path,monkeypatch,rows)
    calls=[]
    def run(config,**kwargs):calls.append(kwargs['run_id']);return completed_outcome()
    validation=run_design_eval(config,runtime='codex',phase='design_suggestion_validation',runtime_runner=run)
    assert len(validation['results'])==2 and all(name.startswith('T12_validation:') for name in calls)
    assert not (config.paths.eval/'results_design_suggestion_e2e_codex.json').exists()
    assert (config.paths.eval/'results_design_suggestion_validation_e2e_codex.json').exists()

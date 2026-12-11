import copy
import json

import pytest

from p2c.config import AppConfig,PathsConfig
from p2c.evaluation.cases import save_cases
from p2c.evaluation.rescore import score_saved_result,rescore_saved
from p2c.evaluation.runner import CONDITIONS,paired_metrics,tool_supported_metrics


GOLD=['ANY-DATA-ERROR','IV-INFERENCE-LEVERAGE','IV-WEAK']
PRIMARY=['ANY-DATA-ERROR','IV-WEAK']
LEDGER='| 母题 | 严重度 |\n|---|---|\n'+''.join(f'| {m} | medium |\n' for m in GOLD)


def saved_result(mode):
    case={'case_id':'retro-police','gold_motifs':GOLD,'gold_primary':GOLD}
    returned={'T:a':'ANY-DATA-ERROR','T:b':'IV-WEAK'}
    if mode=='e2e':
        row={'case_id':'retro-police','status':'completed','e2e':paired_metrics(case,GOLD,e2e=True),
             'tool_supported':tool_supported_metrics(case,GOLD,returned),
             'outcome':{'elapsed_seconds':245.734,'request_hash':'unchanged','cached':False}}
    else:
        value={'query_spec':{'preserve':'filters'},'card_ids':['T:b','T:a'],
               **paired_metrics(case,list(returned.values())),
               'tool_supported':tool_supported_metrics(case,list(returned.values()),returned)}
        row={'case_id':'retro-police','status':'completed','retrieval':{k:copy.deepcopy(value) for k in CONDITIONS}}
    return {'mode':mode,'context_fingerprint':'same-runtime-context','fingerprint':'old','case_fingerprints':{},
            'ledger_parser_version':2,'summary':{},'results':[row]}


@pytest.mark.parametrize('mode',['retrieval','e2e'])
def test_gold_only_replay_keeps_union_evidence_predictions_and_runtime(mode):
    original=saved_result(mode);before=copy.deepcopy(original)
    case={'case_id':'retro-police','gold_motifs':GOLD,'gold_primary':PRIMARY}
    result=score_saved_result(original,[case],ledgers={'retro-police':LEDGER})
    assert original==before
    row=result['results'][0];key='e2e' if mode=='e2e' else 'automatic_as_is'
    metric=result['summary'][key]['tool_supported']
    assert metric['primary']['macro_tool_evidence_hit_rate']==1
    assert metric['union']['macro_tool_evidence_hit_rate']==pytest.approx(2/3)
    if mode=='e2e':
        assert row['outcome']==before['results'][0]['outcome']
        assert row['e2e']['union']==before['results'][0]['e2e']['union']
    else:
        assert row['retrieval'][key]['card_ids']==['T:b','T:a']
        assert row['retrieval'][key]['query_spec']=={'preserve':'filters'}


def test_saved_ledger_replay_never_calls_models_or_runtime(tmp_path,monkeypatch):
    from p2c.llm import LLMClient
    def forbidden(*a,**k):raise AssertionError('Offline replay must not invoke a provider/runtime')
    monkeypatch.setattr(LLMClient,'complete',forbidden)
    monkeypatch.setattr('p2c.evaluation.runner.run_skill',forbidden)
    c=AppConfig(paths=PathsConfig(eval=tmp_path,llm_cache=tmp_path/'llm'))
    cases=[{'case_id':'retro-police','gold_motifs':GOLD,'gold_primary':PRIMARY}]
    save_cases(tmp_path/'cases_v1.jsonl',cases)
    ledger=tmp_path/'ledger.md';ledger.write_text(LEDGER,encoding='utf-8')
    for mode in ['retrieval','e2e']:
        result=saved_result(mode)
        if mode=='e2e':result['results'][0]['outcome']['ledger_path']=str(ledger)
        suffix='_codex' if mode=='e2e' else ''
        (tmp_path/f'results_incremental_{mode}{suffix}.json').write_text(json.dumps(result),encoding='utf-8')
    result=rescore_saved(c)
    assert result['model_calls']==result['runtime_calls']==0 and len(result['files'])==2
    assert result['files'][1]['ledgers']['retro-police']['sha256']


def test_offline_replay_dry_run_does_not_read_or_write_results(tmp_path):
    c=AppConfig(paths=PathsConfig(eval=tmp_path))
    assert len(rescore_saved(c,dry_run=True,limit=1)['result_files'])==1
    assert not list(tmp_path.iterdir())

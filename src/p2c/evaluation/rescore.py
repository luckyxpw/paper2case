"""Offline metric replay. This module never invokes a model or query runtime."""

import copy
import hashlib
import json
from pathlib import Path

from p2c.evaluation.cases import read_jsonl,write_json
from p2c.evaluation.fingerprint import case_fingerprints,result_fingerprint
from p2c.evaluation.runner import (
    CONDITIONS,ledger_motifs,paired_metrics,summarize,tool_supported_metrics,
)


def score_saved_result(saved, cases, *, ledgers=None):
    """Rebuild labels/summaries while keeping predictions, ranks and outcomes."""
    result=copy.deepcopy(saved)
    by_id={case['case_id']:case for case in cases}
    mode=result['mode']
    if mode not in {'retrieval','e2e'}:raise ValueError('Unsupported saved mode')
    if not result.get('context_fingerprint'):raise ValueError('Saved result lacks case-aware fingerprint')
    selected=[]
    for row in result['results']:
        case=by_id[row['case_id']];selected.append(case)
        if mode=='retrieval':
            for value in row['retrieval'].values():
                returned=value['tool_supported']['retrieved_threat_cards']
                if set(value['card_ids'])!=set(returned):raise ValueError('Saved card IDs and tool evidence disagree')
                found=[returned[key] for key in value['card_ids']]
                value.update(paired_metrics(case,found),tool_supported=tool_supported_metrics(case,found,returned))
        else:
            if ledgers is None or row['case_id'] not in ledgers:raise ValueError('Saved ledger required for e2e replay')
            found=ledger_motifs(ledgers[row['case_id']],version=result['ledger_parser_version'])
            if found!=set(row['e2e']['union']['found_motifs']):
                raise ValueError('Saved ledger predictions differ from original scored predictions')
            returned=row['tool_supported']['retrieved_threat_cards']
            row.update(e2e=paired_metrics(case,found,e2e=True),tool_supported=tool_supported_metrics(case,found,returned))
    summary={}
    for condition in CONDITIONS if mode=='retrieval' else ('e2e',):
        key='recall_at_10' if mode=='retrieval' else 'motif_recall_medium_plus'
        nodes=[dict(row['retrieval'][condition] if mode=='retrieval' else row['e2e'],_status=row['status']) for row in result['results']]
        evidence=[dict(row['retrieval'][condition]['tool_supported'] if mode=='retrieval' else row['tool_supported'],_status=row['status']) for row in result['results']]
        summary[condition]={label:summarize(nodes,label,key,len(selected)) for label in ('union','primary')}
        summary[condition]['tool_supported']={label:summarize(evidence,label,'tool_evidence_hit_rate',len(selected)) for label in ('union','primary')}
    result['summary']=summary
    result['case_fingerprints']=case_fingerprints(result['context_fingerprint'],selected)
    result['fingerprint']=result_fingerprint(result['context_fingerprint'],result['case_fingerprints'])
    return result


def read_saved_ledgers(config, result):
    ledgers={};audit={}
    for row in result['results']:
        outcome=row['outcome'];path=Path(outcome.get('ledger_path',''))
        if path.is_file():
            text=path.read_text(encoding='utf-8');source=str(path)
        else:
            cached=config.paths.llm_cache/(outcome['request_hash']+'.json')
            record=json.loads(cached.read_text(encoding='utf-8'))
            text=record['response']['ledger_markdown'];source=str(cached)
        ledgers[row['case_id']]=text
        audit[row['case_id']]={'source':source,'sha256':hashlib.sha256(text.encode('utf-8')).hexdigest(),
                               'request_hash':outcome['request_hash']}
    return ledgers,audit


def rescore_saved(config, *, phase='incremental',runtime='codex',cases_path=None,limit=None,dry_run=False):
    """Limit counts saved result files (retrieval, then e2e); no inference."""
    if phase not in {'expanded','incremental'} or runtime not in {'codex','claude'}:
        raise ValueError('Choose expanded/incremental and codex/claude')
    if limit is not None and limit<0:raise ValueError('limit must be nonnegative')
    paths=[config.paths.eval/f'results_{phase}_retrieval.json',
           config.paths.eval/f'results_{phase}_e2e_{runtime}.json']
    if limit is not None:paths=paths[:limit]
    if dry_run:return {'dry_run':True,'result_files':[str(path) for path in paths],'model_calls':0,'runtime_calls':0}
    cases=read_jsonl(cases_path or config.paths.eval/'cases_v1.jsonl')
    outputs=[]
    for path in paths:
        saved=json.loads(path.read_text(encoding='utf-8'))
        ledgers,audit=read_saved_ledgers(config,saved) if saved['mode']=='e2e' else (None,{})
        updated=score_saved_result(saved,cases,ledgers=ledgers)
        write_json(path,updated)
        outputs.append({'path':str(path),'summary_before':saved['summary'],'summary_after':updated['summary'],
                        'ledgers':audit})
    return {'dry_run':False,'model_calls':0,'runtime_calls':0,'files':outputs}

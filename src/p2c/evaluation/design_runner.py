"""T12: two idea-only cases plus unchanged retro cases, one invocation per case."""

import hashlib
import json
from pathlib import Path

from p2c.config import project_root
from p2c.evaluation.cases import read_jsonl, write_json
from p2c.evaluation.diagnostics import attribute_misses, trace_retrieved
from p2c.evaluation.fingerprint import retrieval_fingerprint
from p2c.evaluation.idea_only import CARD_ID, SCORING_VERSION, leakage_audit, load_trace, score_idea_case
from p2c.evaluation.runtime import run_skill, skill_bundle_fingerprint
from p2c.evaluation.gap_coverage import frozen_coverage,attach_gap_counts
from p2c.kb.build import publication_fingerprint
from p2c.retrieval.a_same_question import search_same_question
from p2c.retrieval.common import load_store
from p2c.taxonomy import load_taxonomy


PHASE = 'design_suggestion'
VALIDATION_PHASE = 'design_suggestion_validation'


def attempt_directory(config,phase):
    return config.paths.llm_cache.parent/('eval_T12_validation_attempts' if phase==VALIDATION_PHASE else 'eval_T12_attempts')


def idea_retrieval(store, case):
    """The frozen topical query is review data, never an e2e model input."""
    query = dict(case['retrieval_query'])
    if 'design' in query:
        raise ValueError('Idea-only retrieval must omit design')
    query.update(k=30, as_of_year=case['as_of_year'], exclude_paper_ids=case['exclude_paper_ids'])
    result = search_same_question(store, **query)
    rows = result['results']
    counts = {}
    for design in ('DID', 'IV', 'SSIV'):
        matched = [row for row in rows if row['design'] == design]
        counts[design] = {'count': len(matched), 'fraction': len(matched)/len(rows) if rows else None,
                         'self': sum(r['source'] == 'self' for r in matched),
                         'ccie_light': sum(r['source'] == 'ccie_light' for r in matched)}
    return {'case_id': case['case_id'], 'type': 'idea_only', 'status': 'completed',
            'query': query, 'query_source': 'approved_draft_topical_query',
            'returned': len(rows), 'eligible_cards': result['eligible_cards'], 'design_shares': counts,
            'returned_card_ids':[row['card_id'] for row in rows],
            'self_cards': [{k: row[k] for k in ('card_id', 'design', 'source', 'available_year')}
                           for row in rows if row['source']=='self']}


def _public_outcome(outcome):
    allowed = ('status', 'runtime', 'elapsed_seconds', 'cached', 'request_hash', 'actual_model',
               'default_model_selector', 'usage', 'filter_match', 'required_mcp_calls_observed',
               'filter_violations', 'jel_violations', 'tool_names', 'e2e_timeout_seconds',
               'ledger_created_by_runtime', 'artifact_writer', 'design_suggestion_triggered',
               'design_options_writer', 'design_options_matches_response', 'design_options_error', 'error')
    return {key: outcome[key] for key in allowed if key in outcome}


def _score_outcome(config, case, outcome, taxonomy,*,gap_snapshot=None):
    from p2c.evaluation.runner import ledger_entries, ledger_motifs, paired_metrics, tool_supported_metrics
    trace = load_trace(outcome, config)
    cards = trace['cards']
    ledger = outcome.get('ledger_markdown', '')
    choices = outcome.get('result', {}).get('confirmation_choices', [])
    row = {'case_id': case['case_id'], 'type': case.get('type', 'retro'),
           'status': outcome['status'], 'outcome': _public_outcome(outcome),
           'ledger_parseable': bool(list(ledger_entries(ledger))),
           'confirmation_choices': choices, 'trace_card_count': len(cards)}
    if case.get('type') == 'idea_only':
        row['idea_metrics'] = score_idea_case(case, outcome.get('design_options'), ledger, cards, taxonomy,
            trace_available=bool(trace['path']), confirmation_choices=choices)
        if gap_snapshot is not None:attach_gap_counts(row['idea_metrics'],case,gap_snapshot)
        if (outcome['status'] == 'completed' and (not isinstance(outcome.get('design_options'), dict)
                or not outcome.get('design_options_matches_response'))):
            row['status'] = 'incomplete'
    else:
        found = ledger_motifs(ledger)
        # Preserve the T10b-fix evidence-support method for the paired regression.
        retrieved = trace_retrieved(outcome, config)
        row.update(e2e=paired_metrics(case, found, e2e=True), tool_supported=tool_supported_metrics(case, found, retrieved))
        row['no_confirmation_zero'] = outcome['status']=='completed' and not outcome.get('design_suggestion_triggered', False)
        row['ledger_unknown_card_ids'] = sorted(set(CARD_ID.findall(ledger)) - set(cards))
        row['leakage'] = leakage_audit(case, cards, outcome.get('design_options'), ledger, trace_available=bool(trace['path']))
    return row


def _summary(results, total):
    from p2c.evaluation.runner import summarize
    idea = [row for row in results if row['type'] == 'idea_only']
    retro = [row for row in results if row['type'] != 'idea_only']
    summary = {'attempted_cases': len(results), 'total_cases': total,
               'idea_only': {'attempted': len(idea), 'completed': sum(row['status'] == 'completed' for row in idea)},
               'retro': {'attempted': len(retro), 'no_confirmation_zero': sum(row['no_confirmation_zero'] for row in retro)}}
    for metric in ('design_hit', 'primary_hit', 'recommended_hit', 'recommended_primary', 'citation_compliance', 'citation_compliance_strict'):
        summary['idea_only'][metric] = {'passed': sum(row['idea_metrics'][metric] for row in idea), 'total': len(idea)}
    values = [dict(row['tool_supported'], _status=row['status']) for row in retro]
    summary['retro']['tool_supported'] = {label: summarize(values, label, 'tool_evidence_hit_rate', len(retro))
                                         for label in ('union', 'primary')}
    summary['retro']['baseline_tool_support'] = {'union': .75, 'primary': .8875, 'source': 'eval/results_incremental_e2e_codex.json (T10b-fix)'}
    summary['retro']['drop_over_5pp'] = {label: (summary['retro']['tool_supported'][label]['macro_tool_evidence_hit_rate'] is not None
        and summary['retro']['tool_supported'][label]['macro_tool_evidence_hit_rate'] < baseline-.05)
        for label, baseline in (('union', .75), ('primary', .8875))}
    return summary


def run_design_eval(config, *, mode='e2e', runtime=None, cases_path=None, limit=None,
                    dry_run=False, store=None, runtime_runner=None,phase=PHASE):
    if phase not in {PHASE,VALIDATION_PHASE}:raise ValueError('Unknown T12 phase')
    if mode not in {'retrieval', 'e2e'}:
        raise ValueError('mode must be retrieval or e2e')
    if runtime not in {None, 'codex'} or (mode == 'e2e' and runtime != 'codex'):
        raise ValueError('T12 formal evaluation supports only runtime codex')
    if limit is not None and limit < 0:
        raise ValueError('limit must be nonnegative')
    cases = read_jsonl(cases_path or config.paths.eval/'cases_v1.jsonl')
    cases = [c for c in cases if c.get('type') == 'idea_only'] + [c for c in cases if c.get('type', 'retro') == 'retro']
    if mode == 'retrieval' or phase==VALIDATION_PHASE:
        cases = [c for c in cases if c.get('type') == 'idea_only']
    if limit is not None:
        cases = cases[:limit]
    pending = [c['case_id'] for c in cases if c.get('needs_review', True) or c.get('alias_needs_review', True)]
    if dry_run or limit == 0:
        return {'dry_run': True, 'mode': mode, 'runtime': runtime, 'phase': phase,
                'cases': [c['case_id'] for c in cases], 'pending_review': pending}
    if pending:
        raise ValueError('GATE: cases and CCIE aliases require human review before formal evaluation')
    if not cases:
        raise ValueError('No reviewed T12 cases')
    if len({c['case_id'] for c in cases}) != len(cases):
        raise ValueError('Duplicate case_id')
    runtime_runner = runtime_runner or run_skill
    root = project_root()
    context = {'version': 1, 'mode': mode, 'skill_bundle': skill_bundle_fingerprint(root/'agent/skills/paper2case/SKILL.md'),
               'runtime_sha256': hashlib.sha256((root/'src/p2c/evaluation/runtime.py').read_bytes()).hexdigest(),
               'retrieval': retrieval_fingerprint(), 'kb': publication_fingerprint(config),
               'eval': config.eval.model_dump(mode='json'), 'llm': config.llm.model_dump(mode='json')}
    if phase!=PHASE:context['phase']=phase
    generation_context = hashlib.sha256(json.dumps(context, sort_keys=True).encode()).hexdigest()
    private = attempt_directory(config,phase)
    gap_snapshot=gap_context=None
    if phase==VALIDATION_PHASE and mode=='e2e':
        gap_snapshot,gap_context=frozen_coverage(config,cases,phase=phase,store=store)
    run_manifest_path=private/'run_manifest.json'
    run_manifest=None
    if mode=='e2e':
        run_manifest=json.loads(run_manifest_path.read_text(encoding='utf-8')) if run_manifest_path.is_file() else {
            'generation_context':generation_context,'attempts':{}}
        if run_manifest['generation_context']!=generation_context:
            raise ValueError('T12 generation context changed; existing paid attempts will not be repeated automatically')
    target = config.paths.eval/('results_'+phase+'_'+mode+('_codex' if mode == 'e2e' else '')+'.json')
    results = []
    taxonomy = load_taxonomy(config.paths.taxonomy)
    if mode == 'retrieval':
        store = store or load_store(config)
    for case in cases:
        if mode == 'retrieval':
            results.append(idea_retrieval(store, case))
        else:
            # Gold and review-only metadata never enter this generation identity or prompt.
            model_input = {k: case[k] for k in ('idea_text', 'as_of_year', 'exclude_paper_ids')}
            identity = hashlib.sha256(json.dumps({'context': generation_context, 'input': model_input}, sort_keys=True).encode()).hexdigest()
            prior_identity=run_manifest['attempts'].get(case['case_id'])
            if prior_identity is not None and prior_identity!=identity:
                raise ValueError('T12 model input changed; this case will not be repeated automatically')
            journal = private/(identity+'.json')
            prior = json.loads(journal.read_text(encoding='utf-8')) if journal.exists() else None
            new_attempt = prior is None
            if prior:
                outcome = prior.get('outcome') or {'status': 'interrupted', 'error': 'An invocation was started earlier; no automatic repeat.'}
            else:
                run_manifest['attempts'][case['case_id']]=identity
                write_json(run_manifest_path,run_manifest)
                write_json(journal, {'case_id': case['case_id'], 'state': 'running', 'generation_context': generation_context})
                prefix='T12_validation:' if phase==VALIDATION_PHASE else 'T12:'
                outcome = runtime_runner(config, runtime='codex', **model_input, run_id=prefix+case['case_id'])
                write_json(journal, {'case_id': case['case_id'], 'state': 'attempted',
                                     'generation_context':generation_context,'outcome': outcome})
            results.append(_score_outcome(config, case, outcome, taxonomy,gap_snapshot=gap_snapshot))
        write_json(target, {'phase': phase, 'mode': mode, 'runtime': runtime,
                            'generation_context': generation_context, 'results': results, 'status': 'running'})
        if mode == 'e2e' and new_attempt and outcome['status'] == 'failed':
            # The gateway also disables provider retries for this runtime. Resume
            # skips this attempted case and can continue the untouched cases.
            break
    summary = _summary(results, len(cases)) if mode == 'e2e' else None
    if mode == 'e2e' and any(summary['retro']['drop_over_5pp'].values()):
        store = store or load_store(config)
        lookup = {c['case_id']: c for c in cases}
        for row in results:
            if row['type'] != 'idea_only':
                row['failure_attribution'] = attribute_misses(store, lookup[row['case_id']],
                    row['e2e']['union']['found_motifs'], retrieved=row['tool_supported']['retrieved_threat_cards'],
                    runtime_status=row['status'], scope='all_tools')
    result = {'phase': phase, 'mode': mode, 'runtime': runtime, 'generation_context': generation_context,
              'results': results, 'summary': summary, 'planned_case_ids': [c['case_id'] for c in cases],
              'status': 'attempted_all' if len(results) == len(cases) else 'stopped_after_runtime_failure'}
    if gap_context:result['gap_attribution_context']=gap_context
    write_json(target, result)
    return result


def rescore_design_eval(config, *, runtime='codex', cases_path=None, limit=None, dry_run=False, store=None,phase=PHASE):
    """Regrade immutable journals and full traces, without invoking any model."""
    if runtime!='codex':raise ValueError('T12 supports only runtime codex')
    if limit is not None and limit<0:raise ValueError('limit must be nonnegative')
    if phase not in {PHASE,VALIDATION_PHASE}:raise ValueError('Unknown T12 phase')
    target=config.paths.eval/('results_'+phase+'_e2e_codex.json')
    if not target.is_file():raise ValueError('No T12 e2e results to rescore')
    previous=json.loads(target.read_text(encoding='utf-8'))
    if previous.get('status')=='running':raise ValueError('Wait for active T12 invocations before rescoring')
    ids=[row['case_id'] for row in previous['results']]
    if limit is not None:ids=ids[:limit]
    if dry_run or limit==0:return {'dry_run':True,'cases':ids,'llm_calls':0}
    cases={c['case_id']:c for c in read_jsonl(cases_path or config.paths.eval/'cases_v1.jsonl')}
    if any(cases[cid].get('needs_review',True) or cases[cid].get('alias_needs_review',True) for cid in ids):
        raise ValueError('GATE: approved cases required for rescoring')
    private=attempt_directory(config,phase)
    manifest=json.loads((private/'run_manifest.json').read_text(encoding='utf-8'))
    taxonomy=load_taxonomy(config.paths.taxonomy)
    gap_snapshot,gap_context=frozen_coverage(config,[cases[cid] for cid in ids],phase=phase,store=store,
        required_context=previous.get('gap_attribution_context'))
    rows=[]
    for cid in ids:
        journal=json.loads((private/(manifest['attempts'][cid]+'.json')).read_text(encoding='utf-8'))
        outcome=journal.get('outcome') or {'status':'interrupted','error':'No completed outcome in journal'}
        rows.append(_score_outcome(config,cases[cid],outcome,taxonomy,gap_snapshot=gap_snapshot))
    summary=_summary(rows,len(previous['planned_case_ids']))
    if any(summary['retro']['drop_over_5pp'].values()):
        store=store or load_store(config)
        for row in rows:
            if row['type']!='idea_only':
                row['failure_attribution']=attribute_misses(store,cases[row['case_id']],
                    row['e2e']['union']['found_motifs'],retrieved=row['tool_supported']['retrieved_threat_cards'],
                    runtime_status=row['status'],scope='all_tools')
    history=list(previous.get('scoring_history',[]))
    if previous.get('scoring_version')!=SCORING_VERSION:
        history.append({'scoring_version':previous.get('scoring_version'),
            'scoring_sha256':previous.get('scoring_sha256'),'summary':previous['summary'],
            'idea_only':[{'case_id':row['case_id'],
                **{key:row['idea_metrics'][key] for key in ('citation_compliance','citation_compliance_strict')},
                'candidate_details':[{key:candidate[key] for key in ('option_id','compliant','compliant_strict',
                    'errors','errors_strict','forbidden_exclusion_assertions')} for candidate in row['idea_metrics']['candidate_details']]}
                for row in previous['results'] if row['type']=='idea_only']})
    result={**previous,'results':rows,'summary':summary,'rescore_only':True,'rescore_llm_calls':0,
            'scoring_history':history,
            'gap_attribution_context':gap_context,
            'scoring_version':SCORING_VERSION,
            'scoring_sha256':hashlib.sha256((project_root()/'src/p2c/evaluation/idea_only.py').read_bytes()).hexdigest()}
    write_json(target,result)
    return result

"""Freeze year/exclusion/design-specific gap coverage before later KB rebuilds."""

import hashlib
import json

from p2c.evaluation.cases import write_json
from p2c.kb.build import publication_fingerprint
from p2c.retrieval.common import alias_exclusions,visible,load_store


def coverage_counts(store,case):
    exclude=alias_exclusions(store,case['exclude_paper_ids'])
    result={}
    unknown=[]
    for design in ('DID','IV','SSIV'):
        allowed={m.id for m in store.taxonomy.motifs_for(design)}
        by_motif={motif:[] for motif in allowed}
        all_years={motif:[] for motif in allowed}
        for card in store.threat:
            if card['motif_id'] not in allowed or not visible(card,None,exclude):continue
            # Applicability belongs to the motif taxonomy, not the design of
            # the source paper. Reusing B's current source-design filter here
            # would hide precisely the cross-design recall gaps being audited.
            source=card.get('source_paper_id') or card.get('paper_id')
            paper=store.papers.get(source,{})
            try:year=int(paper['year'])
            except (KeyError,TypeError,ValueError):
                unknown.append(card['card_id']);continue
            all_years[card['motif_id']].append(year)
            if case['as_of_year'] is not None and year>case['as_of_year']:continue
            by_motif[card['motif_id']].append((card['card_id'],year))
        result[design]={motif:{'kind':'recall_gap' if rows else 'kb_gap','eligible_card_count':len(rows),
            'sample_card_ids':[cid for cid,_ in sorted(rows)[:3]],
            'earliest_paper_year':min(all_years[motif],default=None),
            'earliest_eligible_paper_year':min((year for _,year in rows),default=None)} for motif,rows in sorted(by_motif.items())}
    return {'designs':result,'unknown_paper_year_ids':sorted(set(unknown))}


def frozen_coverage(config,cases,*,phase,store=None,required_context=None):
    path=config.paths.llm_cache.parent/'eval_gap_snapshots'/(phase+'.json')
    selected=[case for case in cases if case.get('type')=='idea_only']
    filters={c['case_id']:{k:c[k] for k in ('as_of_year','exclude_paper_ids')} for c in selected}
    if path.is_file():
        snapshot=json.loads(path.read_text(encoding='utf-8'))
        if any(snapshot['case_filters'].get(cid)!=value for cid,value in filters.items()):
            raise ValueError('Gap snapshot filters changed; do not silently reuse a different evaluation scope')
    else:
        if required_context is not None:
            raise ValueError('Frozen T12 gap snapshot is missing; cannot substitute the rebuilt knowledge base')
        store=store or load_store(config)
        snapshot={'version':2,'year_basis':'papers.year (source paper), not available_year',
            'design_basis':'taxonomy.motifs_for(candidate_design); no additional source-paper-design restriction',
            'kb_fingerprint':publication_fingerprint(config),'case_filters':filters,
            'by_case':{case['case_id']:coverage_counts(store,case) for case in selected}}
        write_json(path,snapshot)
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    if required_context is not None and required_context['snapshot_sha256']!=digest:
        raise ValueError('Frozen T12 gap snapshot changed')
    return snapshot,{'kb_fingerprint':snapshot['kb_fingerprint'],'year_basis':snapshot['year_basis'],
        'design_basis':snapshot.get('design_basis'),
        'snapshot_sha256':digest,'snapshot_file':'cache/eval_gap_snapshots/'+path.name}


def attach_gap_counts(metrics,case,snapshot):
    case_data=snapshot['by_case'].get(case['case_id'],{})
    for candidate in metrics['candidate_details']:
        by_motif=case_data.get('designs',{}).get(candidate['design'],{})
        for threat in candidate['threat_checks']:
            if not threat['trace_motif_and_layer_match']:
                threat['gap_attribution']=by_motif.get(threat['motif_id'],{
                    'kind':'invalid_or_inapplicable_motif','eligible_card_count':None,'sample_card_ids':[]})

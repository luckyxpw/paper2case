"""Build a review-only China candidate draft from cached public metadata."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path

import pyarrow.parquet as pq
from rapidfuzz.fuzz import ratio

from p2c.ingest.china_candidates import (
    COLUMNS,TOPICS,MetadataClient,RequestLimit,from_ccie,from_openalex,from_crossref,
    normalized_title,normalize_doi,published_match,screen,topic_matches,merge_candidates,
    priority,output_row,write_csv,
)
from p2c.ingest.china_candidate_sources import JOURNALS,JOURNAL_ALIASES,OFFICIAL_JOURNALS,SUFE_ISSUES
from p2c.ingest.china_journal_html import issue_links,parse_sufe_article

OPENALEX='https://api.openalex.org'
FILTER='from_publication_date:2005-01-01,to_publication_date:2026-11-22,type:article'


def parallel(function,items):
    with ThreadPoolExecutor(max_workers=3) as pool:return list(pool.map(function,items))


def resolve_source(client,journal):
    name,issn,language=journal
    results=[]
    if issn:results=client.get(OPENALEX+'/sources',{'filter':'issn:'+issn,'per-page':5}).get('results',[])
    if not results:
        results=client.get(OPENALEX+'/sources',{'search':name,'per-page':5}).get('results',[])
    if not results and name in JOURNAL_ALIASES:
        results=client.get(OPENALEX+'/sources',{'search':JOURNAL_ALIASES[name],'per-page':5}).get('results',[])
    allowed=[name,JOURNAL_ALIASES.get(name,name)]
    matches=[row for row in results if issn in (row.get('issn') or []) or
        max(ratio(normalized_title(row['display_name']),normalized_title(title)) for title in allowed)>=90]
    best=matches[0] if matches else None
    return {'requested_journal':name,'language':language,'issn':issn,'source_id':best['id'] if best else '',
        'returned_name':best['display_name'] if best else '', 'raw_records':0,'abstract_available':0}


def find_publication(client,card):
    response=client.get(OPENALEX+'/works',{'search':card['title'],'per-page':5,'filter':'type:article'})
    possibilities=[from_openalex(work) for work in response.get('results',[])]
    matches=[work for work in possibilities if work['published_version_found']=='yes' and published_match(card,work)]
    if not matches:
        fallback=client.get('https://api.crossref.org/works',{'query.title':card['title'],'rows':3,'filter':'type:journal-article'})
        published=[from_crossref(work) for work in fallback.get('message',{}).get('items',[])]
        matches=[work for work in published if published_match(card,work)]
        if not matches:return card|{'published_version_found':'no' if response or fallback else 'unknown'}
        work=max(matches,key=lambda row:ratio(normalized_title(row['title']),normalized_title(card['title'])))
        return card|work|{'ccie_paper_id':card['ccie_paper_id'],'ccie_design':card['ccie_design'],
            'source':'both','_sources':['ccie','crossref'],'citation_provider':'Crossref'}
    work=max(matches,key=lambda row:ratio(normalized_title(row['title']),normalized_title(card['title'])))
    providers=['ccie','openalex']
    if work['doi']:
        metadata=client.get('https://api.crossref.org/works/'+work['doi']).get('message',{})
        if metadata.get('type')=='journal-article':
            formal=from_crossref(metadata)
            if published_match(card,formal):
                providers.append('crossref')
                for key in ['title','authors','year','venue','doi']:
                    if formal.get(key):work[key]=formal[key]
                if formal['abstract']:work['abstract']=formal['abstract']
    return card|work|{'ccie_paper_id':card['ccie_paper_id'],'ccie_design':card['ccie_design'],
        'source':'both','_sources':providers,'citation_provider':'OpenAlex'}


def choose(records,language,domain,cap):
    pool=[r for r in records if r['language']==language and r['domain']==domain]
    chosen=[];used=Counter()
    while pool and len(chosen)<cap:
        best=max(pool,key=lambda r:(int(r['design_guess']!='unknown'),
            priority(r)-3*sum(used[t] for t in r['topics'] if t!='primary_agri_focus'),
            r.get('cited_by_count',0),r.get('year') or 0,normalized_title(r['title'])))
        pool.remove(best);chosen.append(best);used.update(t for t in best['topics'] if t!='primary_agri_focus')
    return chosen


def collect(config,client):
    task=config.paths.llm_cache.parent/'T16'
    cards=pq.read_table(config.paths.kb/'cards_design_ccie.parquet').to_pylist()
    ccie=[];exclusions=[];initial=Counter()
    for card in cards:
        record=from_ccie(card)
        # Only log plausible geographical/topic hits, not thousands of unrelated cards.
        geo=' '.join(record.get(k,'') for k in ['title','research_question','sample_scope']).casefold()
        if not ('china' in geo or 'chinese' in geo):continue
        initial['ccie_china_mentions']+=1
        if not any(topic_matches({k:record.get(k,'') for k in ['title','x_concept','y_concept']}).values()):continue
        initial['ccie_geo_topic_hits']+=1
        screened,reason=screen(record)
        if reason:exclusions.append(record|{'notes':reason});continue
        ccie.append(record)
    print('CCIE screening:',dict(initial),'eligible',len(ccie),flush=True)
    ccie=parallel(lambda card:find_publication(client,card),ccie)
    print('CCIE publication checks completed',len(ccie),flush=True)
    sources=parallel(lambda journal:resolve_source(client,journal),JOURNALS)
    jobs=[]
    for source in sources:
        if not source['source_id']:continue
        terms=['China','China environment industry','China rural agriculture'] if source['language']=='en' else ['', '环境','农村','土地']
        for term in terms:jobs.append((source,term))
    def get_works(job):
        source,term=job
        params={'filter':FILTER+',primary_location.source.id:'+source['source_id'],
            'per-page':100,'sort':'cited_by_count:desc'}
        if term:params['search']=term
        response=client.get(OPENALEX+'/works',params)
        records=[]
        for work in response.get('results',[]):
            record=from_openalex(work)
            if source['language']=='zh':record['language']='zh'
            records.append(record)
        return source['requested_journal'],records
    batches=parallel(get_works,jobs)
    coverage={r['requested_journal']:r for r in sources}
    records=list(ccie)
    for name,items in batches:
        coverage[name]['raw_records']+=len(items)
        coverage[name]['abstract_available']+=sum(bool(item['abstract']) for item in items)
        records+=items
    print('OpenAlex journal records:',len(records)-len(ccie),flush=True)
    def crossref_journal(journal):
        name,issn,language=journal
        if language!='en' or not issn:return name,[]
        data=client.get('https://api.crossref.org/journals/'+issn+'/works',{'query':'China',
            'filter':'from-pub-date:2005-01-01,until-pub-date:2026-11-22,type:journal-article','rows':25,
            'select':'DOI,title,author,published,container-title,abstract,URL,is-referenced-by-count'})
        items=data.get('message',{}).get('items',[])
        if name=='Journal of Environmental Economics and Management':
            narrow=client.get('https://api.crossref.org/journals/'+issn+'/works',
                {'query':'China pollution','filter':'from-pub-date:2005-01-01','rows':2})
            items+=narrow.get('message',{}).get('items',[])
        return name,[from_crossref(work)|{'citation_provider':'Crossref'} for work in items]
    crossref_batches=parallel(crossref_journal,JOURNALS)
    for name,items in crossref_batches:
        coverage[name]['openalex_raw_records']=coverage[name]['raw_records']
        coverage[name]['crossref_raw_records']=len(items)
        coverage[name]['raw_records']+=len(items)
        coverage[name]['abstract_available']+=sum(bool(item['abstract']) for item in items)
        records+=items
    print('Crossref supplementary records:',sum(len(items) for _,items in crossref_batches),flush=True)
    # Explicit checks of the three requested publishers' public landing pages.
    official=parallel(lambda item:(item[0],bool(client.get_text(item[1]))),list(OFFICIAL_JOURNALS.items()))
    for name,available in official:coverage[name]['official_landing_accessible']=available
    pages=parallel(lambda url:(url,client.get_text(url)),SUFE_ISSUES)
    links={}
    for url,text in pages:
        for link,title in issue_links(text,url):
            if any(topic_matches({'title':title}).values()):links[link]=title
    print('Public SUFE issue matches:',len(links),flush=True)
    details=parallel(lambda url:parse_sufe_article(client.get_text(url),url),sorted(links))
    official_records=[row for row in details if row]
    records+=official_records
    coverage['财经研究']['official_article_records']=len(official_records)
    hits=[]
    for record in records:
        row,reason=screen(record)
        if row:hits.append(row)
        else:exclusions.append(record|{'notes':reason})
    with (config.paths.manifest/'papers_v1.csv').open(encoding='utf-8-sig',newline='') as handle:
        existing=list(csv.DictReader(handle))
    merged,already=merge_candidates(hits,existing)
    exclusions+=already
    # Re-evaluate domain and method after combining richer metadata with CCIE fields.
    final=[]
    for record in merged:
        screened,reason=screen(record)
        if screened:final.append(screened)
        else:exclusions.append(record|{'notes':reason})
    selected=[]
    for language,cap in [('en',50),('zh',25)]:
        for domain in TOPICS:selected+=choose(final,language,domain,cap)
    rows=[output_row(record) for record in selected]
    assert len({r['candidate_id'] for r in rows})==len(rows)
    statistics={'ccie_scanned':len(cards),**initial,'ccie_eligible':len(ccie),
        'ccie_publications_found':sum(row['published_version_found']=='yes' for row in ccie),
        'api_raw_records':sum(len(items) for _,items in batches+crossref_batches),'official_raw_records':len(official_records),
        'pre_dedup_eligible':len(hits),'merged_unique':len(merged),'existing_corpus_duplicates':len(already),
        'deduplicated_rows':len(hits)-len(already)-len(merged),
        'exclusion_reasons':dict(Counter(row['notes'] for row in exclusions)),
        'final_counts':{},'journal_coverage':list(coverage.values()),'http_requests':client.requests,'cache_hits':client.hits,
        'http_errors':client.errors,'model_calls':0,'source_counts':dict(Counter(row['source'] for row in rows)),
        'topics':TOPICS}
    for language in ['en','zh']:
        for domain in TOPICS:
            group=[r for r in rows if r['language']==language and r['domain']==domain]
            statistics['final_counts'][language+'_'+domain]={'total':len(group),'designs':dict(Counter(r['design_guess'] for r in group))}
    task.mkdir(parents=True,exist_ok=True)
    (task/'selected_metadata.json').write_text(json.dumps(selected,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (task/'all_screened_metadata.json').write_text(json.dumps(final,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (task/'statistics.json').write_text(json.dumps(statistics,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (task/'exclusions.json').write_text(json.dumps(exclusions,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return rows,statistics,exclusions


def run(config,*,limit=None,dry_run=False):
    if limit is not None and limit<0:raise ValueError('limit must be nonnegative')
    target=config.paths.manifest/'s4_china_domain_candidates_draft.csv'
    if dry_run or limit==0:
        return {'dry_run':True,'journals':len(JOURNALS),'domains':list(TOPICS),'target':target.name,
            'limit_http_requests':limit,'user_agent':'Paper2Case-Metadata/1.0','pdf_downloads':0}
    if target.exists():return {'status':'skipped_existing','target':target.name,'reason':'Preserve user review edits'}
    client=MetadataClient(config.paths.llm_cache.parent/'T16/metadata',limit=limit)
    try:rows,stats,_=collect(config,client)
    except RequestLimit:
        return {'status':'limited_checkpoint','http_requests':client.requests,'cache_hits':client.hits,
            'target_written':False,'reason':'Cached metadata retained; rerun without --limit to resume'}
    if limit is not None:
        return {'status':'limited_preview','http_requests':client.requests,'cache_hits':client.hits,
            'target_written':False,'final_counts':stats['final_counts']}
    if any(stats['final_counts']['en_'+domain]['total']<40 for domain in TOPICS):
        return {'status':'needs_more_metadata','target_written':False,'final_counts':stats['final_counts']}
    write_csv(target,rows)
    return {'status':'draft_ready','rows':len(rows),'final_counts':stats['final_counts'],'target':target.name,'gate':True}

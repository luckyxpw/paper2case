import io
import json
from http.client import IncompleteRead
from urllib.error import HTTPError

import pytest

from p2c.config import AppConfig,PathsConfig
from p2c.ingest.china_candidates import (
    MetadataClient,RequestLimit,USER_AGENT,guess_design,screen,same_paper,published_match,
    merge_candidates,from_crossref,from_openalex,output_row,
)
from p2c.ingest.china_candidate_pipeline import run,choose
from p2c.ingest.china_journal_html import parse_sufe_article


def paper(**changes):
    return {'title':'Environmental regulation and manufacturing firms in China','authors':'Jane Wang',
        'year':2020,'abstract':'We use difference-in-differences with Chinese firm-level data.',
        'source':'openalex','doi':'10.example/paper','ccie_paper_id':'','language':'en',
        'published_version_found':'yes','cited_by_count':10,**changes}


@pytest.mark.parametrize('title,abstract,domain,design',[
    ('Environmental regulation in China','We use difference-in-differences.','env_industry','DID'),
    ('Rural land titling in China','An instrumental variables approach.','agri_rural','IV'),
    ('中国土地确权与农户收入','基于双重差分法。','agri_rural','DID'),
    ('China carbon policies','A shift-share instrument.','env_industry','SSIV'),
])
def test_country_topics_and_design_from_metadata_only(title,abstract,domain,design):
    found,reason=screen(paper(title=title,abstract=abstract))
    assert reason is None and found['domain']==domain and found['design_guess']==design


def test_unknown_and_ambiguous_design_are_not_guessed():
    assert guess_design('Policy instruments for environmental regulation in China')=='unknown'
    assert guess_design('instrumental variables and difference in differences')=='unknown'
    assert guess_design('quasi-natural experiment in China')=='unknown'
    assert screen(paper(abstract='A randomized field experiment among Chinese firms.'))[1]=='explicit_design_outside_v1'
    assert screen(paper(title='Corrigendum to environmental regulation in China'))[1]=='editorial_or_correction'


def test_priority_draft_keeps_in_scope_designs_ahead_of_unknown_methods():
    known=paper(domain='env_industry',language='en',design_guess='DID',topics=['environment'],cited_by_count=0)
    unknown=paper(domain='env_industry',language='en',design_guess='unknown',topics=['environment'],cited_by_count=10000)
    assert choose([unknown,known],'en','env_industry',1)==[known]


def test_china_shock_and_foreign_samples_are_excluded_with_reasons():
    found,reason=screen(paper(title='The China shock and American manufacturing workers',
        abstract='Imports from China affect U.S. commuting zones.',sample_scope='United States'))
    assert found is None and reason=='non_china_sample'
    assert screen(paper(title='Chinese imports and US employment',abstract='U.S. commuting zones'))[1]=='non_china_china_shock'
    assert screen(paper(title='Environmental regulations in India',abstract='Indian firms'))[1]=='no_china_sample_evidence'


def test_doi_title_author_matching_and_existing_corpus_deduplication():
    a=paper(doi='https://doi.org/10.EXAMPLE/PAPER')
    b=paper(doi='10.example/paper',source='ccie',ccie_paper_id='w123',ccie_design='DID')
    merged,excluded=merge_candidates([a,b],[])
    assert len(merged)==1 and merged[0]['source']=='both' and merged[0]['ccie_paper_id']=='w123'
    assert merge_candidates([a,b],[paper()])[0]==[]
    assert same_paper(paper(doi=''),paper(doi='',title='Environmental Regulation and Manufacturing Firms in China!'))
    assert published_match(a,paper()) and not published_match(a,paper(authors='John Doe'))
    assert not same_paper(paper(doi=''),paper(doi='',authors='John Doe'))


def test_missing_api_fields_remain_blank_and_oa_link_comes_from_api():
    record=from_crossref({'title':['Environmental regulation in China']})
    assert record['year'] is None and record['doi']==record['venue']==record['authors']==''
    oa=from_openalex({'display_name':'Rural pensions in China','best_oa_location':{'landing_page_url':'https://example.org/oa'},
        'abstract_inverted_index':{'China':[0],'rural':[1]}})
    assert oa['oa_url']=='https://example.org/oa' and oa['abstract']=='China rural'
    assert oa['title_en']==''
    row=output_row(paper(domain='env_industry',design_guess='unknown',language='zh',title_en=''))
    assert row['title_en']=='' and '不要 CAJ' in row['pdf_note']
    assert 'citation count unavailable' in row['notes']
    mixed=from_openalex({'display_name':'Working paper','doi':'https://doi.org/10.2139/ssrn.123',
        'primary_location':{'source':{'type':'journal','display_name':'Journal metadata'}}})
    assert mixed['published_version_found']=='unknown' and mixed['version_note']
    dated=from_crossref({'title':['Printed article'],'published':{'date-parts':[[2020]]},
        'published-print':{'date-parts':[[2021]]}})
    assert dated['year']==2021


def test_anonymous_cache_and_limit_do_not_repeat_network_requests(tmp_path,monkeypatch):
    calls=[]
    def urlopen(request,timeout):
        calls.append(request)
        assert request.get_header('User-agent')==USER_AGENT and 'mailto' not in request.full_url
        return io.BytesIO(json.dumps({'results':[]}).encode())
    monkeypatch.setattr('p2c.ingest.china_candidates.urlopen',urlopen)
    client=MetadataClient(tmp_path/'cache',limit=1,interval=0)
    assert client.get('https://api.openalex.org/works',{'search':'China rural'})=={'results':[]}
    assert client.get('https://api.openalex.org/works',{'search':'China rural'})=={'results':[]}
    assert len(calls)==1 and client.hits==1
    with pytest.raises(RequestLimit):client.get('https://api.openalex.org/works',{'search':'another query'})
    with pytest.raises(ValueError):client.get('https://api.openalex.org/works',{'mailto':'not-sent'})
    for url in ['https://cnki.net/paper','https://wanfangdata.com.cn/paper','https://example.org/paper.pdf',
        'https://qks.sufe.edu.cn/J/PDFFull/id.pdf','https://qks.sufe.edu.cn/mv_html/full.htm']:
        with pytest.raises(ValueError):client.get_text(url)
    assert len(calls)==1


def test_incomplete_response_retries_once_without_caching_partial_json(tmp_path,monkeypatch):
    attempts=[]
    def request(*args,**kwargs):
        attempts.append(1)
        if len(attempts)==1:raise IncompleteRead(b'partial JSON')
        return io.BytesIO(b'{"results": []}')
    monkeypatch.setattr('p2c.ingest.china_candidates.urlopen',request)
    monkeypatch.setattr('p2c.ingest.china_candidates.time.sleep',lambda seconds:None)
    client=MetadataClient(tmp_path,interval=0)
    assert client.get('https://api.openalex.org/works')=={'results':[]}
    assert client.requests==2 and client.errors[0]['error_type']=='IncompleteRead'
    assert client.get('https://api.openalex.org/works')=={'results':[]} and len(attempts)==2


def test_rate_limit_pauses_host_but_cached_metadata_remains_available(tmp_path,monkeypatch):
    calls=[]
    def request(*args,**kwargs):
        calls.append(1);raise HTTPError('https://api.openalex.org/works',429,'limited',{},None)
    monkeypatch.setattr('p2c.ingest.china_candidates.urlopen',request)
    client=MetadataClient(tmp_path,interval=0)
    assert client.get('https://api.openalex.org/works',{'search':'one'})=={}
    assert client.get('https://api.openalex.org/works',{'search':'two'})=={} and len(calls)==1
    assert client.errors[-1]['error_type']=='SkippedRateLimitedHost'


def test_dry_run_is_offline_and_preserves_user_draft(tmp_path,monkeypatch):
    config=AppConfig(paths=PathsConfig(manifest=tmp_path/'manifest'))
    monkeypatch.setattr('p2c.ingest.china_candidates.urlopen',lambda *a,**k:pytest.fail('No network in dry-run'))
    assert run(config,dry_run=True)['dry_run'] and not list(tmp_path.iterdir())
    target=config.paths.manifest/'s4_china_domain_candidates_draft.csv'
    target.parent.mkdir();target.write_text('human review edits',encoding='utf-8')
    assert run(config)['status']=='skipped_existing' and target.read_text(encoding='utf-8')=='human review edits'


def test_official_journal_parser_uses_declared_metadata_and_abstract_only():
    source='''<article><h1 class="article-detail-title">中国环境规制与企业创新</h1>
    <p class="article-detail-title-en">Environmental Policy and Innovation in China</p>
    <p class="article-detail-authors">张三，李四</p><p class="article-detail-meta">2021 第47卷</p>
    <p class="article-detail-doi">DOI: 10.example/test</p>
    <section class="article-abstract"><p>基于中国企业的<b>双重</b>差分模型。</p></section>
    <section>Reference: instrumental variables paper.</section></article>'''
    record=parse_sufe_article(source,'https://qks.sufe.edu.cn/J/CJYJ/Article/Details/test/CN')
    assert record['year']==2021 and record['title_en'].startswith('Environmental')
    assert 'Reference' not in record['abstract'] and guess_design(record['abstract'])=='DID'

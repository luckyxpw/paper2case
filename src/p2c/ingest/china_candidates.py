"""Metadata-only China domain screening; no extraction or knowledge-base writes."""

import csv
import hashlib
import html
import json
import math
import re
import time
import threading
from http.client import HTTPException
import unicodedata
from pathlib import Path
from urllib.parse import urlencode,urlsplit
from urllib.request import Request,urlopen,build_opener,HTTPRedirectHandler
from urllib.error import HTTPError,URLError

from rapidfuzz.fuzz import ratio

USER_AGENT='Paper2Case-Metadata/1.0'
COLUMNS=['candidate_id','domain','design_guess','title','authors','year','venue','doi','source','ccie_paper_id',
    'published_version_found','oa_url','where_to_find','relevance_note','notes','language','title_en','pdf_note']
TOPICS={
    'env_industry':{
        'environment':r'environment|pollut|emission|clean air|air quality|water quality|环保|环境规制|排污|污染|环境保护|生态',
        'energy_carbon':r'carbon|energy|coal|electricity|renewable|climate|碳|能源|煤炭|电力|节能',
        'industrial_policy':r'industrial polic|industrial zone|development zone|special economic zone|industrial park|产业政策|产业园|开发区|经济特区',
        'firm_policy':r'(?:productivity|manufactur|firm|investment|innovation|industrial).{0,70}(?:regulat|polic|subsid|reform|tax|tariff)|(?:regulat|polic|subsid|reform|tax|tariff).{0,70}(?:productivity|manufactur|firm|investment|innovation|industrial)|生产率|企业投资|制造业|绿色创新|企业创新',
    },
    'agri_rural':{
        'land':r'land tenure|land titl|land reform|farmland|land rental|land right|land expropriat|collective land|土地|确权|宅基地|农地|耕地',
        'agriculture_food':r'agricultur|farmer|irrigat|fertiliz|grain|crop|food secur|农业|农户|粮食|化肥|灌溉|农技',
        'rural_public':r'rural|village|农村|乡村|村庄|农民|三农',
        'migration_hukou':r'hukou|household registration|rural.urban|migrant worker|rural migra|户籍|户口|农民工|农村劳动力',
    },
}


def clean(value):
    return ' '.join(html.unescape(re.sub(r'<[^>]*>',' ',str(value or ''))).split())


def normalized_title(value):
    return re.sub(r'[^\w]+',' ',unicodedata.normalize('NFKC',clean(value)).casefold()).strip()


def normalize_doi(value):
    return re.sub(r'^https?://(?:dx\.)?doi\.org/','',clean(value),flags=re.I).casefold().strip()


def guess_design(text):
    text=unicodedata.normalize('NFKC',text).casefold().translate(str.maketrans({c:'-' for c in '‐‑‒–—−'}))
    if re.search(r'shift[ -]?share|\bbartik\b|移位份额|份额转移',text):return 'SSIV'
    did=bool(re.search(r'difference[s]?[ -]in[ -]difference|双重差分|双重差分法|倍差法',text))
    iv=bool(re.search(r'instrumental[ -]variable|two[ -]stage least squares|\b2sls\b|工具变量',text))
    if did and iv:return 'unknown'
    return 'DID' if did else 'IV' if iv else 'unknown'


def china_sample_reason(record):
    """A China trade shock is not evidence that the observations are Chinese."""
    title=record.get('title','');abstract=record.get('abstract','')
    scope=record.get('sample_scope','');rq=record.get('research_question','')
    geo=' '.join([title,abstract,scope,rq])
    if not re.search(r'\bchina\b|\bchinese\b|中国|我国|中央环保督察|新环保法|退耕还林|新农合|新农保|营改增|农村土地确权|A股|地级市',geo,re.I):
        return 'no_china_sample_evidence'
    foreign=r'united states|\bu\.?s\.?\b|american|commuting zones|u\.s\. workers|美国|越南|印度|非洲'
    if scope and re.search(foreign,scope,re.I) and not re.search(r'china|chinese|中国',scope,re.I):
        return 'non_china_sample'
    strong=r'(?:chinese|china.?s|in china).{0,45}(?:firms|cities|counties|provinces|households|villages|farm|plants)|(?:firms|cities|households|villages|farm).{0,25}in china|我国|中国.{0,15}(?:企业|农户|农村|城市|省|制造业)'
    if re.search(r'china (?:shock|syndrome)|chinese import|imports from china',geo,re.I):
        if re.search(foreign,geo,re.I) and not re.search(strong,geo,re.I):return 'non_china_china_shock'
        if not re.search(strong,geo,re.I):return 'china_shock_sample_unclear'
    return None


def topic_matches(record):
    text=' '.join(str(record.get(key,'') or '') for key in ['title','abstract','x_concept','y_concept','research_question','sample_scope'])
    return {domain:[topic for topic,pattern in patterns.items() if re.search(pattern,text,re.I)] for domain,patterns in TOPICS.items()}


def screen(record):
    if not record.get('title'):return None,'missing_title'
    if re.search(r'^\s*(?:corrigendum|erratum|retraction|retracted|correction to|book review)\b',record['title'],re.I):
        return None,'editorial_or_correction'
    reason=china_sample_reason(record)
    if reason:return None,reason
    if record.get('year') and int(record['year'])<2005:return None,'before_2005'
    topics=topic_matches(record)
    primary=' '.join(str(record.get(k,'') or '') for k in ['title','x_concept','y_concept'])
    primary_topics=topic_matches({'title':primary})
    # A rural subgroup in an education/urban-finance abstract is insufficient.
    agri_explicit=re.search(r'farmland|agricultur|farmer|rural|village|hukou|migration|migrant|land (?:tenure|titl|reform|right|rental)|农业|农村|乡村|农户|农民|粮食|确权|宅基地|农地|耕地|户籍',primary,re.I)
    rural_program=re.search(r'rural pension|rural health|village investment|新农保|新农合|农村土地确权',record.get('abstract',''),re.I)
    if not agri_explicit and not rural_program:topics['agri_rural']=[]
    if re.search(r'industrial land|工业用地|产业用地',primary,re.I):
        topics['env_industry']=list(dict.fromkeys(topics['env_industry']+['industrial_policy']))
        if not re.search(r'farmland|农地|农村|agricultur',primary,re.I):topics['agri_rural']=[]
    if agri_explicit and primary_topics['agri_rural']:topics['agri_rural']+=['primary_agri_focus']
    domain=max(topics,key=lambda key:len(topics[key]))
    if not topics[domain]:return None,'outside_domain'
    text=record.get('title','')+' '+record.get('abstract','')
    design=record.get('ccie_design') or guess_design(text)
    if design=='unknown' and re.search(r'reconstruction|estimation of total factor productivity|numerical simulation|statistical data|统计数据|功能界定|指标构建',record['title'],re.I):
        return None,'measurement_or_simulation_title'
    if design=='unknown' and re.search(r'regression discontinuity|randomi[sz]ed (?:controlled )?(?:field )?(?:trial|experiment)|随机对照试验|随机实验|断点回归',text,re.I):
        return None,'explicit_design_outside_v1'
    result=record|{'domain':domain,'design_guess':design,'topics':topics[domain]}
    return result,None


def same_paper(a,b):
    da,db=normalize_doi(a.get('doi')),normalize_doi(b.get('doi'))
    if da and db and da==db:return True
    ta,tb=normalized_title(a['title']),normalized_title(b['title'])
    title_match=bool(ta and tb and (ta==tb or (min(len(ta),len(tb))>=24 and ratio(ta,tb)>=94)))
    if title_match and a.get('authors') and b.get('authors'):
        return author_match(a['authors'],b['authors'])
    return title_match


def author_match(a,b):
    tokenize=lambda value:set(re.findall(r'[a-z]{2,}|[\u3400-\u9fff]{2,}',clean(value).casefold()))
    return bool(tokenize(a)&tokenize(b))


def published_match(card,work):
    return ratio(normalized_title(card['title']),normalized_title(work['title']))>=90 and author_match(card.get('authors',''),work.get('authors',''))


def merge_candidates(records,existing):
    merged=[];excluded=[]
    for record in records:
        if any(same_paper(record,old) for old in existing):
            excluded.append(record|{'notes':'already_in_papers_v1'});continue
        old=next((row for row in merged if same_paper(row,record)),None)
        if old is None:merged.append(record.copy());continue
        old_ids=set(filter(None,old.get('ccie_paper_id','').split(';')))
        old_ids.update(filter(None,record.get('ccie_paper_id','').split(';')))
        old['ccie_paper_id']=';'.join(sorted(old_ids))
        sources=set(old.get('_sources',[old['source']]))|set(record.get('_sources',[record['source']]))
        old['_sources']=sorted(sources);old['source']='both' if len(sources)>1 else next(iter(sources))
        if record.get('published_version_found')=='yes' and old.get('published_version_found')!='yes':
            for key in ['title','authors','year','venue','doi','published_version_found','language','title_en','url']:
                if record.get(key):old[key]=record[key]
        if record.get('source')=='crossref' and record.get('published_version_found')=='yes':
            for key in ['title','authors','year','venue','doi']:
                if record.get(key):old[key]=record[key]
        if old.get('design_guess')=='unknown' and record.get('design_guess')!='unknown':old['design_guess']=record['design_guess']
        for key in ['oa_url','abstract','ccie_design','title_en']:
            if not old.get(key) and record.get(key):old[key]=record[key]
        if record.get('source')=='journal':
            for key in ['title','title_en','authors','year','venue','doi','language','abstract','url']:
                if record.get(key):old[key]=record[key]
        if record.get('cited_by_count',0)>old.get('cited_by_count',0) or not old.get('citation_provider'):
            old['citation_provider']=record.get('citation_provider')
        old['cited_by_count']=max(old.get('cited_by_count',0),record.get('cited_by_count',0))
        if record.get('version_note') and not old.get('version_note'):old['version_note']=record['version_note']
        if record.get('published_version_found')=='yes' and record.get('doi') and not record.get('version_note'):
            old.pop('version_note',None)
    return merged,excluded


class RequestLimit(Exception):pass


class MetadataRedirect(HTTPRedirectHandler):
    def redirect_request(self,request,fp,code,message,headers,new_url):
        if re.search(r'cnki|wanfang|/Admin/|/login',new_url,re.I):
            raise HTTPError(new_url,403,'Restricted metadata redirect',headers,fp)
        return super().redirect_request(request,fp,code,message,headers,new_url)


class MetadataClient:
    """Anonymous public metadata requests, cached before reuse and rate-limited."""
    def __init__(self,cache,limit=None,interval=.35):
        self.cache=Path(cache);self.limit=limit;self.interval=interval;self.requests=0;self.hits=0;self.errors=[];self.last=0.
        self.lock=threading.Lock();self.key_locks={}
        marker=self.cache/'blocked_hosts.json'
        self.blocked=json.loads(marker.read_text(encoding='utf-8')) if marker.exists() else {}

    def get(self,url,params=None):
        if params:url+='?'+urlencode(params)
        if any(word in url.casefold() for word in ['mailto=','api_key=']):raise ValueError('Personal/auth query parameters are not allowed')
        key=hashlib.sha256(url.encode('utf-8')).hexdigest();path=self.cache/(key+'.json')
        with self.lock:key_lock=self.key_locks.setdefault(key,threading.Lock())
        with key_lock:
            if path.exists():
                with self.lock:self.hits+=1
                return json.loads(path.read_text(encoding='utf-8'))
            host=urlsplit(url).netloc
            if self.blocked.get(host,0)>time.time():
                self.errors.append({'url':url,'error_type':'SkippedRateLimitedHost','status':429});return {}
            for attempt in (1,2):
                with self.lock:
                    if self.limit is not None and self.requests>=self.limit:raise RequestLimit
                    time.sleep(max(0,self.interval-(time.monotonic()-self.last)))
                    self.last=time.monotonic();self.requests+=1
                try:
                    request=Request(url,headers={'User-Agent':USER_AGENT,'Accept':'application/json'})
                    with urlopen(request,timeout=35) as response:data=json.load(response)
                    break
                except (HTTPError,URLError,HTTPException,TimeoutError,ValueError,OSError) as exc:
                    error={'url':url,'error_type':type(exc).__name__,'status':getattr(exc,'code',None),'attempt':attempt}
                    self.errors.append(error)
                    if error['status']==429:
                        with self.lock:
                            self.blocked[host]=time.time()+3600;self.cache.mkdir(parents=True,exist_ok=True)
                            (self.cache/'blocked_hosts.json').write_text(json.dumps(self.blocked),encoding='utf-8')
                        return {}
                    if attempt==2 or error['status'] in {400,401,403,404}:return {}
                    time.sleep(1)
            self.cache.mkdir(parents=True,exist_ok=True)
            pending=path.with_suffix('.part')
            pending.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');pending.replace(path)
            return data

    def get_text(self,url):
        if re.search(r'cnki|wanfang|/PDFFull|/Article/Full|/mv_html/|\.pdf(?:\?|$)',url,re.I):
            raise ValueError('Metadata client does not fetch restricted sites or PDF/full-text endpoints')
        key=hashlib.sha256(url.encode('utf-8')).hexdigest();path=self.cache/(key+'.html')
        with self.lock:key_lock=self.key_locks.setdefault(key,threading.Lock())
        with key_lock:
            if path.exists():
                with self.lock:self.hits+=1
                return path.read_text(encoding='utf-8')
            with self.lock:
                if self.limit is not None and self.requests>=self.limit:raise RequestLimit
                time.sleep(max(0,self.interval-(time.monotonic()-self.last)))
                self.last=time.monotonic();self.requests+=1
            try:
                with build_opener(MetadataRedirect()).open(Request(url,headers={'User-Agent':USER_AGENT}),timeout=30) as response:
                    if re.search(r'cnki|wanfang|/Admin/|/login',response.url,re.I):return ''
                    text=response.read().decode(response.headers.get_content_charset() or 'utf-8',errors='replace')
            except (HTTPError,URLError,HTTPException,TimeoutError,ValueError,OSError) as exc:
                self.errors.append({'url':url,'error_type':type(exc).__name__,'status':getattr(exc,'code',None)});return ''
            self.cache.mkdir(parents=True,exist_ok=True)
            pending=path.with_suffix('.part');pending.write_text(text,encoding='utf-8');pending.replace(path)
            return text


def from_ccie(card):
    return {key:clean(card.get(key,'')) for key in ['title','sample_scope','research_question','x_concept','y_concept','venue']}|{
        'authors':'; '.join(card.get('authors',[])),'year':card.get('year'),'doi':'','source':'ccie',
        'ccie_paper_id':card['ccie_paper_id'],'ccie_design':card['design'],'published_version_found':'unknown',
        'oa_url':'','language':'en','title_en':'','abstract':'','cited_by_count':0,'url':''}


def from_crossref(work):
    title=clean((work.get('title') or [''])[0]);abstract=clean(work.get('abstract',''))
    dates=work.get('published-print',{}).get('date-parts') or work.get('published',{}).get('date-parts') or work.get('published-online',{}).get('date-parts') or [[]]
    return {'title':title,'authors':'; '.join(clean(' '.join(filter(None,[a.get('given'),a.get('family')]))) for a in work.get('author',[])),
        'year':dates[0][0] if dates[0] else None,'venue':clean((work.get('container-title') or [''])[0]),
        'doi':normalize_doi(work.get('DOI')),'source':'crossref','ccie_paper_id':'','published_version_found':'yes',
        'oa_url':'','language':'zh' if work.get('language')=='zh' or re.search(r'[\u3400-\u9fff]',title) else 'en',
        'title_en':'','abstract':abstract,'cited_by_count':work.get('is-referenced-by-count',0),
        'citation_provider':'Crossref' if 'is-referenced-by-count' in work else None,'url':work.get('URL','')}


def from_openalex(work):
    inverted=work.get('abstract_inverted_index') or {};positions={i:word for word,items in inverted.items() for i in items}
    abstract=' '.join(positions[i] for i in sorted(positions))
    location=work.get('primary_location') or {};source=location.get('source') or {}
    best=work.get('best_oa_location') or {}
    oa=best.get('pdf_url') or best.get('landing_page_url') or ''
    if re.search(r'cnki|wanfang',oa,re.I):oa=''
    title=clean(work.get('display_name'))
    doi=normalize_doi(work.get('doi'))
    preprint=doi.startswith(('10.2139/','10.3386/'))
    return {'title':title,'authors':'; '.join(a.get('author',{}).get('display_name','') for a in work.get('authorships',[])),
        'year':work.get('publication_year'),'venue':source.get('display_name',''),'doi':normalize_doi(work.get('doi')),
        'source':'openalex','ccie_paper_id':'','published_version_found':'yes' if source.get('type')=='journal' and not preprint else 'unknown',
        'oa_url':oa,'language':'zh' if work.get('language')=='zh' or re.search(r'[\u3400-\u9fff]',title) else 'en',
        'title_en':'','abstract':abstract,'cited_by_count':work.get('cited_by_count',0),
        'citation_provider':'OpenAlex' if 'cited_by_count' in work else None,
        'version_note':'API journal location is paired with a working-paper DOI; year/venue are API metadata, formal version unconfirmed' if preprint and source.get('type')=='journal' else '',
        'url':location.get('landing_page_url','')}


def priority(record):
    methods=15 if record['design_guess']!='unknown' else 0
    cited=3*min(math.log1p(record.get('cited_by_count',0)),7)
    discussion=sum(bool(re.search(term,record.get('abstract',''),re.I)) for term in ['robust','placebo','identification','endogen','稳健','安慰剂','内生'])
    topics=[t for t in record.get('topics',[]) if t!='primary_agri_focus']
    return methods+cited+3*len(topics)+3*discussion+(3 if record.get('published_version_found')=='yes' else 0)


def output_row(record):
    key=normalize_doi(record.get('doi')) or normalized_title(record['title'])
    suffix=hashlib.sha256(key.encode('utf-8')).hexdigest()[:9]
    short='env' if record['domain']=='env_industry' else 'agri'
    candidate_id=f"s4_{short}_{record.get('year') or 'nd'}_{suffix}"
    note=['metadata-only; full-text design and sample need human confirmation']
    if record.get('ccie_design'):note.append('design from unverified CCIE card fields')
    if not record.get('abstract'):note.append('abstract unavailable')
    if record['design_guess']=='unknown':note.append('design not explicit or ambiguous in title/abstract')
    note.append('cited_by_count='+str(record.get('cited_by_count',0))+' ('+record['citation_provider']+')'
                if record.get('citation_provider') else 'citation count unavailable')
    note.append('topics='+','.join(t for t in record.get('topics',[]) if t!='primary_agri_focus'))
    note.append('metadata_sources='+','.join(record.get('_sources',[record['source']])))
    if record.get('url'):note.append('metadata_url='+record['url'])
    if record.get('version_note'):note.append(record['version_note'])
    if record['language']=='zh' and not re.search(r'[\u3400-\u9fff]',record['title']):
        note.append('中文期刊的API记录仅给出英文题名，原中文题名待核实')
    where='期刊订阅 / 作者主页'
    if record.get('ccie_paper_id','').lower().startswith('w') and record.get('published_version_found')!='yes':where='NBER WP / 作者主页'
    if normalize_doi(record.get('doi')).startswith('10.2139/') and record.get('published_version_found')!='yes':where='SSRN / 作者主页（正式版信息待核实）'
    if record['language']=='zh':where='期刊官网公开目录 / 用户期刊访问权限'
    relevance='题目所述主题：'+record['title']
    evidence=record.get('sample_scope','')+' '+record.get('abstract','')+' '+record['title']
    for pattern,unit in [(r'listed (?:firms|companies)|manufacturing firms|firm.level|上市公司|企业面板','企业'),
        (r'household.level|rural households|农户|家庭调查','家庭/农户'),(r'county.level|county.panel|县域|县级','县'),
        (r'province.level|provincial.panel|省级','省'),(r'city.level|prefecture.level|地级市|地级城市','城市')]:
        if re.search(pattern,evidence,re.I):relevance+='；单位线索：'+unit;break
    relevance+='；识别标记：'+record['design_guess']
    return {key:record.get(key,'') for key in COLUMNS}|{'candidate_id':candidate_id,'year':record.get('year') or '',
        'where_to_find':where,'relevance_note':relevance,'notes':'; '.join(note),
        'pdf_note':'从知网下载 PDF 格式，不要 CAJ 格式' if record['language']=='zh' else ''}


def write_csv(path,rows,columns=COLUMNS):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',encoding='utf-8',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=columns,extrasaction='ignore');writer.writeheader();writer.writerows(rows)

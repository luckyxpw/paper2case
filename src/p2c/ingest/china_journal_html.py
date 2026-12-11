"""Read declared bibliographic/abstract elements on public publisher pages."""

import re
from html.parser import HTMLParser
from urllib.parse import urljoin

from p2c.ingest.china_candidates import clean,normalize_doi


class JournalHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth=0;self.active=[];self.fields={};self.links={};self.anchor=None

    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag in {'meta','link','br','hr','img','input','source','wbr'}:return
        self.depth+=1
        names={'article-detail-title':'title','article-detail-title-en':'title_en',
            'article-detail-authors':'authors','article-detail-meta':'publication',
            'article-detail-doi':'doi','article-abstract':'abstract'}
        for cls in attrs.get('class','').split():
            if cls in names:self.active.append([self.depth,names[cls],[]])
        if tag=='a' and re.search(r'/J/(?:CJYJ|j00001)/Article/Details/[^/?]+(?:/CN)?',attrs.get('href',''),re.I):
            self.anchor=[self.depth,attrs['href'],[]]

    def handle_data(self,data):
        for item in self.active:item[2].append(data)
        if self.anchor:self.anchor[2].append(data)

    def handle_endtag(self,tag):
        if tag in {'meta','link','br','hr','img','input','source','wbr'}:return
        for item in self.active[:]:
            if item[0]==self.depth:
                self.fields.setdefault(item[1],[]).append(clean(''.join(item[2])));self.active.remove(item)
        if self.anchor and self.anchor[0]==self.depth:
            _,href,pieces=self.anchor;title=clean(' '.join(pieces))
            if len(title)>len(self.links.get(href,'')):self.links[href]=title
            self.anchor=None
        self.depth=max(0,self.depth-1)


def issue_links(text,url):
    parser=JournalHTML();parser.feed(text)
    return [(urljoin(url,href),title) for href,title in parser.links.items() if title]


def parse_sufe_article(text,url):
    parser=JournalHTML();parser.feed(text)
    get=lambda key:' '.join(parser.fields.get(key,[]))
    if not get('title'):return None
    year=re.search(r'\b(20\d{2})\b',get('publication'))
    doi=re.search(r'10\.\d{4,9}/[^\s]+',get('doi'))
    return {'title':get('title'),'title_en':get('title_en'),'authors':get('authors').replace('，','; '),
        'year':int(year.group(1)) if year else None,'venue':'财经研究','doi':normalize_doi(doi.group()) if doi else '',
        'source':'journal','ccie_paper_id':'','published_version_found':'yes','oa_url':'','language':'zh',
        'abstract':get('abstract'),'cited_by_count':0,'url':url}

"""Read-only loading, shared visibility, scoring and compact serialization."""

import json
import re
from dataclasses import dataclass,field
from pathlib import Path

import bm25s
import duckdb
import numpy as np

from p2c.kb.build import BUILD_VERSION,build_kb,published_artifacts
from p2c.taxonomy import load_taxonomy

@dataclass
class Store:
    design: list[dict]
    threat: list[dict]
    critique: list[dict]
    method_rates: list[dict]=field(default_factory=list)
    method_papers: list[dict]=field(default_factory=list)
    papers: dict=field(default_factory=dict)
    indexes: dict=field(default_factory=dict)
    taxonomy: object=None


def load_store(config):
    manifest=config.paths.kb/"build_manifest.json"
    publication=json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else {}
    database,index_root=published_artifacts(config,publication)
    if not database.exists() or publication.get("inputs",{}).get("version")!=BUILD_VERSION:
        build_kb(config)
        publication=json.loads(manifest.read_text(encoding="utf-8"))
        database,index_root=published_artifacts(config,publication)
    with duckdb.connect(str(database),read_only=True) as db:
        def rows(name):return db.execute("SELECT * FROM "+name).to_arrow_table().to_pylist()
        design,threat,critique=rows("design_cards"),rows("threat_cards"),rows("critique_cards")
        methods,method_papers=rows("base_rates_method"),rows("method_papers")
        papers={p["paper_id"]:p for p in rows("papers")}
    for card in design+threat+critique:
        card["provenance"]=json.loads(card.get("provenance") or "{}")
    root=config.paths.taxonomy.parent.parent
    for pid,p in papers.items():
        pdf=Path(p["pdf_path"]) if p.get("pdf_path") else config.paths.raw_pdfs/(pid+".pdf")
        pdf=pdf if pdf.is_absolute() else root/pdf
        p.update(pdf_path=str(pdf.resolve()),pdf_exists=pdf.is_file())
    indexes={}
    for kind in ("a","b"):
        directory=index_root/kind
        meta=json.loads((directory/"metadata.json").read_text(encoding="utf-8"))
        if not meta["empty"]:
            indexes[kind]=(bm25s.BM25.load(str(directory),mmap=True,show_progress=False,verbosity=0),meta["card_ids"])
    return Store(design,threat,critique,methods,method_papers,papers,indexes,load_taxonomy(config.paths.taxonomy))


def validate(*,design=None,k=None,as_of_year=None):
    if design is not None and design not in {"DID","IV","SSIV"}:raise ValueError("design must be DID, IV or SSIV")
    if k is not None and not 0<=k<=100:raise ValueError("k must be between 0 and 100")
    if as_of_year is not None and as_of_year<1:raise ValueError("as_of_year must be positive")


def related_ids(card):
    ids={card[k] for k in ("paper_id","source_paper_id","target_paper_id","critique_paper_id","reply_paper_id","ccie_paper_id")
         if card.get(k)}
    for pid in list(ids):
        if pid.startswith("ccie-"):ids.add(pid[5:])
    return ids


def alias_exclusions(store,exclude_paper_ids):
    ids=set(exclude_paper_ids or [])
    changed=True
    while changed:
        before=len(ids)
        for c in store.design:
            aliases={c.get("paper_id"),c.get("ccie_paper_id")}
            aliases.discard(None)
            if ids&aliases:ids|=aliases
        changed=len(ids)!=before
    return ids


def visible(card,as_of_year=None,exclude_paper_ids=None):
    return ((as_of_year is None or card["available_year"]<=as_of_year)
            and not related_ids(card)&set(exclude_paper_ids or []))


def filtered(rows,as_of_year=None,exclude_paper_ids=None):
    return [c for c in rows if visible(c,as_of_year,exclude_paper_ids)]


def critiques_for(store,target,as_of_year=None,exclude_paper_ids=None):
    return [c for c in store.critique if c["target_paper_id"]==target and visible(c,as_of_year,exclude_paper_ids)]


def normalized_scores(store,kind,text,candidates):
    """Normalize only the eligible pool, never against filtered future cards."""
    if not candidates:return {}
    if not text.strip() or kind not in store.indexes:return {c["card_id"]:0. for c in candidates}
    index,ids=store.indexes[kind]
    tokens=bm25s.tokenize([text],return_ids=False,show_progress=False)[0]
    values=index.get_scores(tokens) if tokens else np.zeros(len(ids))
    mapping=dict(zip(ids,map(float,values)))
    high=max((mapping.get(c["card_id"],0.) for c in candidates),default=0.)
    return {c["card_id"]:mapping.get(c["card_id"],0.)/high if high else 0. for c in candidates}


def compact(store,card,*,score=None,as_of_year=None,exclude_paper_ids=None):
    keys=("card_id","paper_id","target_paper_id","source_paper_id","critique_paper_id","design","source","available_year",
          "card_kind","raised_by","motif_id","motif_other_label","layer","agreement","response_type","response_outcome","severity",
          "x_jel","y_jel","fields","critique_type","verdict","motif_ids","year")
    result={k:card[k] for k in keys if k in card}
    for key,size in (("title",240),("research_question",360),("x_concept",220),("y_concept",220),
                     ("variation_source",300),("threat_statement",400),("mechanism",400),("response_detail",400),("critique_summary",480)):
        if key in card:result[key]=card[key][:size]
    target=card.get("target_paper_id") or card.get("paper_id")
    result["linked_critique_ids"]=[c["card_id"] for c in critiques_for(store,target,as_of_year,exclude_paper_ids)]
    if card.get("raised_by")=="comment":
        result["is_comment"]=True
        result["raised_by_label"]="\u8bc4\u8bba\u8005\u63d0\u51fa\u7684\u5a01\u80c1"
    if score is not None:result["score"]=round(score,6)
    return result


def result_filters(as_of_year,exclude):
    return {"as_of_year":as_of_year,"exclude_paper_ids":sorted(exclude or [])}


def query_warnings(result,text):
    """Attach diagnostics after selection; never change scores or ordering."""
    warnings=[]
    if re.search(r'[\u3400-\u9fff\u3040-\u30ff\uac00-\ud7af]',text):
        warnings.append('query contains CJK text; keyword matching (BM25) uses English card fields; translate the query to English')
    if result['results'] and all(row['score_components']['bm25']==0 for row in result['results']):
        warnings.append('all returned BM25 components are 0; ranking uses non-keyword signals or tie-breaking')
    return result|({'warnings':warnings} if warnings else {})

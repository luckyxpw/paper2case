"""Local-only metadata and paper-level method counts; no downloads."""

from p2c.ingest.ccie import (
    metadata_indexes,match_metadata,jel_codes,collect_papers,EMPIRICAL_METHODS,preferred_design,
)


def metadata_lookup(config):
    path=config.paths.raw_ccie/"stage1_paper_metadata.parquet"
    return metadata_indexes(path) if path.exists() else ({},{})


def metadata_for(card,lookup):
    paper={"paper_id":card.get("ccie_paper_id") or card["paper_id"],
           "title":card["title"],"year":card["year"]}
    return match_metadata(paper,*lookup)[0] if lookup[0] or lookup[1] else None


def method_papers(config,lookup):
    paths=sorted(config.paths.raw_ccie.glob("claim_graph_edge_metadata_part*.parquet"))
    if not paths:return []
    papers,_=collect_papers(paths,retain_edges=False)
    rows=[]
    for pid,paper in sorted(papers.items()):
        meta=match_metadata(paper,*lookup)[0] if lookup[0] or lookup[1] else None
        codes=jel_codes(meta.get("jel_codes") or "") if meta else []
        rows.append({"paper_id":pid,"available_year":paper["year"],"fields":sorted(paper["fields"]) or ["unclassified"],
                     "jel_fields":sorted({c[0] for c in codes if c}),
                     "empirical":bool(paper["methods"] & EMPIRICAL_METHODS),
                     "design":preferred_design(paper["all_designs"]) if paper["all_designs"] else None})
    return rows

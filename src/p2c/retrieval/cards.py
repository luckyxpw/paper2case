"""Full cards, physical PDF evidence and the static taxonomy."""

from copy import deepcopy

from p2c.retrieval.common import validate,alias_exclusions,visible,critiques_for,result_filters


def list_taxonomy(store,design=None,*,as_of_year=None,exclude_paper_ids=None):
    validate(design=design,as_of_year=as_of_year)
    motifs=store.taxonomy.motifs_for(design) if design else store.taxonomy.motifs
    return {"version":store.taxonomy.version,"motifs":[m.model_dump(mode="json") for m in motifs],
            "scope":"Static taxonomy; temporal and paper exclusion filters apply to evidence cards.",
            "filters":result_filters(as_of_year,exclude_paper_ids)}


def get_card(store,card_id,*,as_of_year=None,exclude_paper_ids=None):
    validate(as_of_year=as_of_year)
    exclude=alias_exclusions(store,exclude_paper_ids)
    card=next((c for c in store.design+store.threat+store.critique if c["card_id"]==card_id),None)
    if card is None or not visible(card,as_of_year,exclude):return {"card":None,"reason":"not_found_or_filtered"}
    def full(c):
        result=deepcopy(c)
        provenance=result.pop("provenance",{})
        sources=result.pop("evidence_sources",None)
        source=c.get("source_paper_id") or c.get("critique_paper_id") or c.get("paper_id")
        for index,e in enumerate(result["evidence"]):
            pid=sources[index] if sources else source
            paper=store.papers.get(pid,{})
            e.update(source_paper_id=pid,pdf_path=paper.get("pdf_path"),pdf_exists=paper.get("pdf_exists",False))
        target=c.get("target_paper_id") or c.get("paper_id")
        result["linked_critique_ids"]=[x["card_id"] for x in critiques_for(store,target,as_of_year,exclude)]
        return {"card":result,"provenance":deepcopy(provenance)}
    target=card.get("target_paper_id") or card.get("paper_id")
    linked=[full(c) for c in critiques_for(store,target,as_of_year,exclude) if c["card_id"]!=card_id]
    return full(card)|{"linked_critiques":linked,"filters":result_filters(as_of_year,exclude)}

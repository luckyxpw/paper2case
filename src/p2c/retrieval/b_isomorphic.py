"""B: design facets, motif boosts, method precedents and instance field quota."""

import math

from p2c.retrieval.common import validate,alias_exclusions,filtered,normalized_scores,compact,result_filters,query_warnings


def search_isomorphic_threats(store,design,*,motif_ids=None,threat_text="",query_fields=None,
                              cross_field_quota=.3,k=30,as_of_year=None,exclude_paper_ids=None):
    validate(design=design,k=k,as_of_year=as_of_year)
    if not 0<=cross_field_quota<=1:raise ValueError("cross_field_quota must be between 0 and 1")
    motifs=set(motif_ids or [])
    allowed={m.id for m in store.taxonomy.motifs_for(design)}
    if motifs-allowed:raise ValueError("motif_ids must belong to the selected design facet")
    exclude=alias_exclusions(store,exclude_paper_ids)
    facets={"SSIV","IV"} if design=="SSIV" else {design}
    pool=[c for c in filtered(store.threat,as_of_year,exclude)
          if (c["card_kind"]=="generic" and c["motif_id"] in motifs & allowed)
          or (c["card_kind"]=="instance" and c["design"] in facets)]
    scores=normalized_scores(store,"b",threat_text,pool)
    ranked=sorted(pool,key=lambda c:(-(scores[c["card_id"]]+int(c["motif_id"] in motifs)),
                                    -int(c["motif_id"] in motifs),c["card_id"]))
    # Reserve standard method precedents, then use instances for the remaining
    # slots. Other generic cards fill only when too few instances are available.
    matching=[c for c in ranked if c["card_kind"]=="generic" and c["motif_id"] in motifs]
    forced=matching[:min(2,k)]
    instances=[c for c in ranked if c["card_kind"]=="instance"]
    if motifs:
        selected=forced+instances[:max(0,k-len(forced))]
        ids={c["card_id"] for c in selected}
        selected += [c for c in ranked if c["card_id"] not in ids][:max(0,k-len(selected))]
    else:selected=ranked[:k]
    fields={f.upper() for f in (query_fields or [])}
    if any(len(f)!=1 or not f.isalpha() for f in fields):raise ValueError("query_fields must be JEL initials")
    def cross(c):
        return c["card_kind"]=="instance" and bool(c.get("fields")) and bool(fields) and not fields&set(c["fields"])
    instance_count=sum(c["card_kind"]=="instance" for c in selected)
    required=math.ceil(instance_count*cross_field_quota) if fields else 0
    cross_available=[c for c in instances if cross(c)]
    target=min(required,len(cross_available))
    for replacement in cross_available:
        if sum(cross(c) for c in selected)>=target:break
        if any(c["card_id"]==replacement["card_id"] for c in selected):continue
        replaceable=[i for i,c in enumerate(selected) if c["card_kind"]=="instance" and not cross(c)]
        if not replaceable:break
        selected[replaceable[-1]]=replacement
    selected.sort(key=lambda c:(-(scores[c["card_id"]]+int(c["motif_id"] in motifs)),
                                -int(c["motif_id"] in motifs),c["card_id"]))
    results=[]
    for c in selected:
        item=compact(store,c,score=scores[c["card_id"]]+int(c["motif_id"] in motifs),
                     as_of_year=as_of_year,exclude_paper_ids=exclude)
        item.update(motif_match=c["motif_id"] in motifs,is_cross_field=cross(c),
                    score_components={"bm25":scores[c["card_id"]],"motif":int(c["motif_id"] in motifs)})
        results.append(item)
    return query_warnings({"results":results,"filters":result_filters(as_of_year,exclude),
            "quota":{"instance_results":instance_count,"generic_results":len(selected)-instance_count,
                     "required_cross_field":required,"available_cross_field":len(cross_available),
                     "returned_cross_field":sum(cross(c) for c in selected),
                     "satisfied_to_available_capacity":sum(cross(c) for c in selected)>=target}},threat_text)

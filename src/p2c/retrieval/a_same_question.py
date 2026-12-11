"""A: BM25 same-question retrieval with JEL and design bonuses."""

from p2c.retrieval.common import validate,alias_exclusions,filtered,normalized_scores,compact,result_filters,query_warnings


def jel_match(query,candidate):
    pairs=[(a.upper(),b.upper()) for a in query for b in candidate]
    return max((1. if len(a)>=3 and len(b)>=3 and a[:3]==b[:3] else
                .5 if len(a)>=2 and len(b)>=2 and a[:2]==b[:2] else 0. for a,b in pairs),default=0.)


def search_same_question(store,x,y,*,x_jel=None,y_jel=None,design=None,expansion_terms=None,k=30,
                         as_of_year=None,exclude_paper_ids=None):
    validate(design=design,k=k,as_of_year=as_of_year)
    exclude=alias_exclusions(store,exclude_paper_ids)
    pool=filtered(store.design,as_of_year,exclude)
    scores=normalized_scores(store,"a"," ".join([x,y,*(expansion_terms or [])]),pool)
    scored=[]
    for c in pool:
        terms={"bm25":scores[c["card_id"]],"x_jel":.3*jel_match(x_jel or [],c["x_jel"]),
               "y_jel":.3*jel_match(y_jel or [],c["y_jel"]),"design":.1*int(design==c["design"])}
        score=sum(terms.values())
        if score>0:scored.append((score,c["card_id"],c,terms))
    scored.sort(key=lambda r:(-r[0],r[1]))
    results=[compact(store,c,score=s,as_of_year=as_of_year,exclude_paper_ids=exclude)|{"score_components":terms}
             for s,_,c,terms in scored[:k]]
    return query_warnings({"results":results,"filters":result_filters(as_of_year,exclude),"eligible_cards":len(pool)},
                          ' '.join([x,y,*(expansion_terms or [])]))

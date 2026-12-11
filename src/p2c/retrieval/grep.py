"""Regex fallback across visible local card content."""

import re

from p2c.retrieval.common import validate,alias_exclusions,filtered,compact,result_filters


def grep_kb(store,pattern,*,card_types=None,k=20,as_of_year=None,exclude_paper_ids=None):
    validate(k=k,as_of_year=as_of_year)
    if not pattern or len(pattern)>512:raise ValueError("pattern must contain 1-512 characters")
    kinds=card_types if card_types is not None else ["design","threat","critique"]
    if set(kinds)-{"design","threat","critique"}:raise ValueError("Unknown card_types")
    regex=re.compile(pattern,re.I)
    exclude=alias_exclusions(store,exclude_paper_ids)
    matches=[]
    def strings(value):
        if isinstance(value,str):yield value
        elif isinstance(value,list):
            for v in value:yield from strings(v)
        elif isinstance(value,dict):
            for key,v in value.items():
                if key not in {"provenance","linked_critique_ids"}:yield from strings(v)
    for kind in kinds:
        for card in filtered(getattr(store,kind),as_of_year,exclude):
            if any(regex.search(t) for t in strings(card)):matches.append((kind,card))
    matches.sort(key=lambda row:row[1]["card_id"])
    return {"results":[compact(store,c,as_of_year=as_of_year,exclude_paper_ids=exclude)|{"card_type":kind}
                       for kind,c in matches[:k]],"filters":result_filters(as_of_year,exclude)}

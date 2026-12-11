"""D: exact exclusion-aware descriptive rates and explicit small-sample warnings."""

from collections import defaultdict

from p2c.kb.base_rates import threat_rates
from p2c.retrieval.common import validate,alias_exclusions,filtered,result_filters


def get_base_rates(store,design,*,motif_ids=None,field=None,as_of_year=None,exclude_paper_ids=None):
    validate(design=design,as_of_year=as_of_year)
    field=field.upper() if field and len(field)==1 else field
    motifs=set(motif_ids or [])
    allowed={m.id for m in store.taxonomy.motifs_for(design)}
    if motifs-allowed:raise ValueError("Invalid motif_ids for design")
    exclude=alias_exclusions(store,exclude_paper_ids)
    own=[c for c in filtered(store.design,as_of_year,exclude) if c["source"]=="self"]
    threats=[c for c in filtered(store.threat,as_of_year,exclude) if c["card_kind"]=="instance"]
    present={c["paper_id"] for c in own}
    threats=[c for c in threats if c["paper_id"] in present]
    critiques=[c for c in filtered(store.critique,as_of_year,exclude) if c["target_paper_id"] in present]
    rows=threat_rates(own,threats,critiques,taxonomy=store.taxonomy)
    rows=[r for r in rows if r["design"]==design and r["field"]==field and (not motifs or r["motif_id"] in motifs)]
    latest=max((r["as_of_year"] for r in rows),default=None)
    rows=[r for r in rows if r["as_of_year"]==latest]
    method=[]
    warnings=[]
    if store.method_papers:
        groups=defaultdict(list)
        for p in store.method_papers:
            if p["paper_id"] in exclude or "ccie-"+p["paper_id"] in exclude:continue
            end=p["available_year"]//5*5+4
            if as_of_year is not None and end>as_of_year:continue
            # JEL initials and CCIE named fields remain separate namespaces.
            if field is not None:
                labels=p.get("jel_fields",[]) if len(field)==1 else p.get("fields",[])
                if field not in labels:continue
            groups[end].append(p)
        for end,papers in sorted(groups.items()):
            empirical=[p for p in papers if p["empirical"]]
            if not empirical:continue
            n=sum(p["design"]==design for p in empirical)
            method.append({"design":design,"field":field,"period":f"{end-4}-{end}","period_start":end-4,"period_end":end,
                "n_papers":n,"n_empirical_papers":len(empirical),"n_graph_papers":len(papers),
                "share_of_empirical_papers":n/len(empirical),"source":"ccie","n":n,"small_sample":n<10,
                "denominator_definition":"explicit_empirical_methods_only"})
    elif not exclude:
        method=[dict(r) for r in store.method_rates if r["design"]==design and r["field"]==field
                and (as_of_year is None or r.get("period_end",10**9)<=as_of_year)]
    else:
        warnings.append("CCIE paper-level data unavailable: aggregate method usage is omitted to respect exclusions.")
    for r in rows+method:
        r["available_year"]=r.get("as_of_year",r.get("period_end"))
        if r["small_sample"]:
            warning=f"\u5c0f\u6837\u672c\u8b66\u544a\uff1an={r['n']} < 10\uff0c\u8be5\u57fa\u7387\u4ec5\u63cf\u8ff0\u5f53\u524d\u6837\u672c\uff0c\u4e0d\u5b9c\u4f5c\u4e3a\u7a33\u5b9a\u7684\u603b\u4f53\u98ce\u9669\u6982\u7387\u3002"
            r["warning"]=warning
            if warning not in warnings:warnings.append(warning)
    if not rows:warnings.append("No eligible self-paper threat denominator for this design/field/cutoff.")
    return {"threat_rates":rows,"method_usage":method,"warnings":warnings,
            "filters":result_filters(as_of_year,exclude),"snapshot_year":latest,
            "field_namespace":"JEL_initial" if field and len(field)==1 else "CCIE_flag" if field else "overall"}

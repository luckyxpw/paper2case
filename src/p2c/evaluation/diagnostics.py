"""Separate missing corpus support, retrieval misses and ledger decisions."""

import json
from pathlib import Path

from p2c.retrieval.common import alias_exclusions,visible


def eligible_threats(store,case,*,scope="b"):
    design=case["gold_query_spec"]["design"]
    facets={"IV","SSIV"} if design=="SSIV" else {design}
    allowed={m.id for m in store.taxonomy.motifs_for(design)}
    excluded=alias_exclusions(store,case["exclude_paper_ids"])
    return [r for r in store.threat if visible(r,case["as_of_year"],excluded)
            and ((scope=="all_tools" and r["motif_id"] in allowed)
                 or (r["card_kind"]=="generic" and r["motif_id"] in allowed)
                 or (r["card_kind"]=="instance" and r["design"] in facets))]


def find_threat_cards(value):
    found={}
    def visit(node,depth=0):
        if depth>12:return
        if isinstance(node,dict):
            if str(node.get("card_id","")).startswith("T:") and node.get("motif_id"):
                found[node["card_id"]]=node["motif_id"]
            for child in node.values():visit(child,depth+1)
        elif isinstance(node,list):
            for child in node:visit(child,depth+1)
        elif isinstance(node,str) and node.lstrip().startswith(("{","[")):
            try:visit(json.loads(node),depth+1)
            except ValueError:pass
    visit(value)
    return found


def trace_retrieved(outcome,config):
    path=config.paths.llm_cache/(outcome.get("request_hash","")+".json")
    if not path.exists():return {}
    record=json.loads(path.read_text(encoding="utf-8"))
    trace=record.get("cli_metadata",{}).get("trace_path")
    if not trace or not Path(trace).exists():return {}
    tools={};found={}
    for line in Path(trace).read_text(encoding="utf-8").splitlines():
        try:r=json.loads(line)
        except ValueError:continue
        item=r.get("item",{})
        if item.get("type")=="mcp_tool_call" and item.get("status")=="completed" and item.get("tool") in {"search_isomorphic_threats","get_card","grep_kb"}:
            found.update(find_threat_cards(item.get("result")))
        for block in r.get("message",{}).get("content",[]):
            if block.get("type")=="tool_use":tools[block.get("id")]=block.get("name","")
            elif block.get("type")=="tool_result" and any(tools.get(block.get("tool_use_id"),"").endswith(t) for t in ("search_isomorphic_threats","get_card","grep_kb")):
                found.update(find_threat_cards(block.get("content")))
    return found


def attribute_misses(store,case,found,*,retrieved=None,runtime_status="completed",scope="b"):
    eligible=eligible_threats(store,case,scope=scope)
    rows=[]
    for motif in sorted(set(case["gold_motifs"])-set(found)):
        all_cards=[r["card_id"] for r in store.threat if r["motif_id"]==motif]
        available=[r["card_id"] for r in eligible if r["motif_id"]==motif]
        if runtime_status!="completed":category,reason="runtime_failure","Runtime did not finish or violated the protocol; not scored as a completed judgment."
        elif not all_cards:category,reason="extraction_coverage","No accepted card for this motif in the current corpus."
        elif not available:category,reason="extraction_coverage","Cards exist globally, but none survive design/year/exclusion filters; this is corpus coverage, not proof that the extractor missed the paper."
        elif retrieved is not None and motif in set(retrieved.values()):category,reason="judgment_or_reranking","The runtime retrieved this motif but did not put it in a medium/high ledger row."
        else:category,reason="retrieval_miss","Eligible evidence exists but was not returned/selected in the evaluated retrieval."
        rows.append({"motif_id":motif,"primary":motif in case.get("gold_primary",[]),"category":category,"reason":reason,"availability_scope":scope,
                     "global_card_count":len(all_cards),"eligible_card_count":len(available),"eligible_card_ids":available})
    return rows

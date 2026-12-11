"""Review-gated retrieval/e2e modes, with independent ledger parsing and resume."""

import hashlib
import json
import re

from p2c.evaluation.cases import ReviewQuerySpec,read_jsonl,write_json,query_system
from p2c.evaluation.runtime import run_skill
from p2c.evaluation.fingerprint import retrieval_fingerprint,case_fingerprints as fingerprint_cases,result_fingerprint
from p2c.llm import LLMClient
from p2c.retrieval.b_isomorphic import search_isomorphic_threats
from p2c.retrieval.common import load_store
from p2c.taxonomy import load_taxonomy
from p2c.evaluation.diagnostics import trace_retrieved
from p2c.kb.build import publication_fingerprint


def ledger_entries(markdown):
    """Read only the motif/severity columns of actual ledger tables."""
    columns=None
    for line in markdown.splitlines():
        if not line.strip().startswith("|"):continue
        cells=[x.strip().strip("*` ") for x in re.split(r"(?<!\\)\|",line.strip())[1:-1]]
        if "母题" in cells and "严重度" in cells:
            columns=(cells.index("母题"),cells.index("严重度"));continue
        if columns is None or len(cells)<=max(columns):continue
        motifs=set(re.findall(r"\b(?:DID|IV|SSIV|ANY|GEN)-[A-Z0-9]+(?:-[A-Z0-9]+)*\b",cells[columns[0]]))
        if motifs:yield motifs,cells[columns[1]].casefold()


def ledger_motifs(markdown,*,version=2):
    """Count >= medium; v2 accepts ranges only when every bound qualifies."""
    result=set()
    severity={"high","medium","高","中","高风险","中风险"}
    token=r"(?:high|medium|low|高风险|中风险|低风险|高|中|低)"
    for motifs,level in ledger_entries(markdown):
        if version==1:
            label=re.match(r"^(high|medium|low|高风险|中风险|低风险|高|中|低)(?=$|[\s:：，,（(])",level)
            accepted=bool(label and label.group(1) in severity)
        elif version==2:
            level=re.sub(r"[*`]","",level)
            label=re.match(r"^("+token+r"(?:\s*[/／-]\s*"+token+r")*)(?=$|[\s:：，,（(])",level)
            accepted=bool(label and all(v.strip() in severity for v in re.split(r"[/／-]",label.group(1))))
        else:raise ValueError("Unsupported ledger parser version")
        if accepted:result.update(motifs)
    return result


def retrieve_query(store,query):
    q=ReviewQuerySpec.model_validate(query)
    return search_isomorphic_threats(store,q.design,motif_ids=[m.value for m in q.suspected_motifs],
        threat_text=" ".join([q.variation_source,*q.expansion_terms]),
        query_fields=sorted({j[0] for j in q.x_jel_guess+q.y_jel_guess}),k=10,
        as_of_year=q.as_of_year,exclude_paper_ids=q.exclude_paper_ids)


def recall(gold,found):
    gold=set(gold);found=set(found)
    return {"gold_motifs":sorted(gold),"found_motifs":sorted(found),"hits":sorted(gold&found),
            "recall_at_10":len(gold&found)/len(gold) if gold else None,
            "any_hit":bool(gold&found),"all_hit":bool(gold) and gold<=found}


CONDITIONS=("reviewed_as_is","reviewed_no_motifs","automatic_as_is","automatic_no_motifs")


def paired_metrics(case,found,*,e2e=False):
    result={"union":recall(case["gold_motifs"],found),
            "primary":recall(case.get("gold_primary",case["gold_motifs"]),found)}
    if e2e:
        for value in result.values():value["motif_recall_medium_plus"]=value.pop("recall_at_10")
    return result


def tool_supported_metrics(case, found, retrieved):
    """A predicted label alone is insufficient: a real tool must return it."""
    supported = set(found) & set(retrieved.values())
    result = paired_metrics(case, supported)
    for value in result.values():
        value["tool_evidence_hit_rate"] = value.pop("recall_at_10")
    return result | {"retrieved_threat_cards": retrieved,
                     "predicted_without_tool_support": sorted(set(found) - supported)}


def summarize(rows,metric,key,total):
    labelled=[(r,r[metric][key]) for r in rows if metric in r and r[metric][key] is not None]
    completed=[v for r,v in labelled if r["_status"]=="completed"]
    return {"completed":len(completed),"total_cases":total,
            "macro_"+key:sum(v if r["_status"]=="completed" else 0 for r,v in labelled)/len(labelled) if labelled else None,
            "completed_only_"+key:sum(completed)/len(completed) if completed else None,
            "any_hit_cases":sum(r["_status"]=="completed" and r[metric]["any_hit"] for r,_ in labelled),
            "all_hit_cases":sum(r["_status"]=="completed" and r[metric]["all_hit"] for r,_ in labelled)}


def run_eval(config,*,mode="retrieval",runtime=None,cases_path=None,limit=None,dry_run=False,client=None,store=None,phase="repaired"):
    if phase in {'design_suggestion','design_suggestion_validation'}:
        from p2c.evaluation.design_runner import run_design_eval
        return run_design_eval(config,mode=mode,runtime=runtime,cases_path=cases_path,limit=limit,
                               dry_run=dry_run,store=store,phase=phase)
    if mode not in {"retrieval","e2e"}:raise ValueError("mode must be retrieval or e2e")
    if mode=="e2e" and runtime not in {"claude","codex"}:raise ValueError("e2e requires runtime claude or codex")
    if phase not in {"baseline","repaired","expanded","incremental","method_papers"}:raise ValueError("Unknown evaluation phase")
    if phase=="method_papers" and mode!="retrieval":raise ValueError("T13 is retrieval-only; e2e is not authorized")
    if limit is not None and limit<0:raise ValueError("limit must be nonnegative")
    path=cases_path or config.paths.eval/"cases_v1.jsonl"
    cases=[case for case in read_jsonl(path) if case.get('type','retro')!='idea_only']
    if limit is not None:cases=cases[:limit]
    if dry_run:return {"dry_run":True,"mode":mode,"runtime":runtime,"phase":phase,"cases":[c["case_id"] for c in cases],
                       "pending_review":[c["case_id"] for c in cases if c.get("needs_review",True) or c.get("alias_needs_review",True)]}
    if not cases:raise ValueError("No cases; generate and review cases_v1.jsonl first")
    if any(c.get("needs_review",True) or c.get("alias_needs_review",True) for c in cases):
        raise ValueError("GATE: cases and CCIE aliases require human review before formal evaluation")
    ids=[c["case_id"] for c in cases]
    if len(ids)!=len(set(ids)):raise ValueError("Duplicate case_id")
    frozen_path=config.paths.eval/({"incremental":"results_expanded_retrieval.json","method_papers":"results_incremental_retrieval.json"}.get(phase,"results_baseline_retrieval.json"))
    frozen=json.loads(frozen_path.read_text(encoding="utf-8")) if phase in {"expanded","incremental","method_papers"} and mode=="retrieval" and frozen_path.exists() else {}
    frozen_queries={r["case_id"]:r["queries"]["automatic"] for r in frozen.get("results",[]) if r.get("status")=="completed"}
    if phase=="method_papers" and set(ids)-set(frozen_queries):
        raise ValueError("T13 requires every frozen T10b automatic query; no model calls are allowed")
    context_fingerprint=hashlib.sha256(json.dumps({"version":4,"mode":mode,"runtime":runtime,"phase":phase,
        "frozen_automatic_queries":frozen_queries,
        "retrieval":retrieval_fingerprint(),"eval":config.eval.model_dump(mode="json"),
        "kb":publication_fingerprint(config),
        "llm":config.llm.model_dump(mode="json")},sort_keys=True).encode()).hexdigest()
    case_fingerprints=fingerprint_cases(context_fingerprint,cases)
    fingerprint=result_fingerprint(context_fingerprint,case_fingerprints)
    target=config.paths.eval/("results_"+phase+"_"+mode+("_"+runtime if runtime else "")+".json")
    existing=json.loads(target.read_text(encoding="utf-8")) if target.exists() else {}
    results=[r for r in existing.get('results',[]) if existing.get('context_fingerprint')==context_fingerprint
             and existing.get('case_fingerprints',{}).get(r['case_id'])==case_fingerprints.get(r['case_id'])
             and r['case_id'] in case_fingerprints]
    completed={r["case_id"] for r in results if r["status"]=="completed"}
    results=[r for r in results if r["case_id"] in completed]
    store=store or (load_store(config) if mode=="retrieval" else None)
    client=client or LLMClient(config)
    for case in cases:
        if case["case_id"] in completed:continue
        filters={k:case[k] for k in ("as_of_year","exclude_paper_ids")}
        if mode=="retrieval":
            query=dict(case["gold_query_spec"])|filters  # Legacy storage name; human-reviewed QuerySpec.
            # Only idea text, filters and taxonomy enter automatic QuerySpec.
            auto=(ReviewQuerySpec.model_validate(frozen_queries[case["case_id"]]) if case["case_id"] in frozen_queries else
                  client.complete(system=query_system(store.taxonomy),user=json.dumps({"idea_text":case["idea_text"],**filters},ensure_ascii=False),
                response_model=ReviewQuerySpec,run_id="T06_auto_query_v1:"+case["case_id"],stage="design"))
            auto_query=auto.model_dump(mode="json")|filters
            variants={}
            for source,q in (("reviewed",query),("automatic",auto_query)):
                for variant in ("as_is","no_motifs"):
                    current=dict(q)
                    if variant=="no_motifs":current["suspected_motifs"]=[]
                    found=retrieve_query(store,current)
                    variants[source+"_"+variant]={"query_spec":current,
                        **paired_metrics(case,[c["motif_id"] for c in found["results"]]),
                        "tool_supported":tool_supported_metrics(case,[c["motif_id"] for c in found["results"]],
                            {c["card_id"]:c["motif_id"] for c in found["results"]}),
                        "card_ids":[c["card_id"] for c in found["results"]]}
            row={"case_id":case["case_id"],"status":"completed","queries":{"reviewed":query,"automatic":auto_query},
                 "automatic_query_source":({"incremental":"frozen_T10_expanded","method_papers":"frozen_T10b_incremental"}.get(phase,"frozen_T07_baseline")) if case["case_id"] in frozen_queries else "gateway",
                 "retrieval":variants}
        else:
            outcome=run_skill(config,runtime=runtime,idea_text=case["idea_text"],**filters,run_id="eval:"+case["case_id"])
            found=ledger_motifs(outcome.get("ledger_markdown",""),version=1 if phase=="baseline" else 2)
            row={"case_id":case["case_id"],"status":outcome["status"],"e2e":paired_metrics(case,found,e2e=True),
                 "tool_supported":tool_supported_metrics(case,found,trace_retrieved(outcome,config)),
                 "outcome":{k:v for k,v in outcome.items() if k not in {"ledger_markdown","result"}}}
        results.append(row)
        write_json(target,{"mode":mode,"runtime":runtime,"phase":phase,"fingerprint":fingerprint,
                           "context_fingerprint":context_fingerprint,"case_fingerprints":case_fingerprints,"results":results})
    metrics=CONDITIONS if mode=="retrieval" else ("e2e",)
    summary={}
    for name in metrics:
        key="recall_at_10" if mode=="retrieval" else "motif_recall_medium_plus"
        values=[dict((r["retrieval"][name] if mode=="retrieval" else r["e2e"]),_status=r["status"]) for r in results]
        summary[name]={label:summarize(values,label,key,len(cases)) for label in ("union","primary")}
        evidence_values=[dict((r["retrieval"][name]["tool_supported"] if mode=="retrieval" else r["tool_supported"]),_status=r["status"]) for r in results]
        summary[name]["tool_supported"]={label:summarize(evidence_values,label,"tool_evidence_hit_rate",len(cases)) for label in ("union","primary")}
    writes={"native_model":0,"adapter":0,"not_written":0}
    if mode=="e2e":
        for row in results:
            outcome=row.get("outcome",{})
            if outcome.get("ledger_created_by_runtime"):writes["native_model"]+=1
            elif outcome.get("artifact_writer"):writes["adapter"]+=1
            else:writes["not_written"]+=1
    result={"mode":mode,"runtime":runtime,"phase":phase,"fingerprint":fingerprint,"results":results,"summary":summary,
            "context_fingerprint":context_fingerprint,"case_fingerprints":case_fingerprints,
            "primary_metric":"tool_evidence_hit_rate", "auxiliary_metric":"raw_label_coverage",
            "ledger_parser_version":(1 if phase=="baseline" else 2) if mode=="e2e" else None,
            "artifact_writes":writes if mode=="e2e" else None}
    write_json(target,result)
    return result

"""Paired critique extraction with source-specific, resumable evidence audit."""

import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from p2c.extract.design import build_user_text
from p2c.extract.evidence import verify_with_relocation, visible_pages, EVIDENCE_VERIFIER_VERSION
from p2c.extract.threats import write_json
from p2c.ingest.candidates import backup_file, read_csv
from p2c.ingest.ccie import card_arrow_schema
from p2c.ingest.pdf2text import manifest_rows, read_pages
from p2c.llm import LLMClient, LLMError
from p2c.schemas import CritiqueCard, critique_response_model
from p2c.taxonomy import load_taxonomy

RUN_ID = "T04_critique_v1"


def select_pairs(config, *, limit=None):
    if limit is not None and limit < 0:
        raise ValueError("limit must be nonnegative")
    _, pairs = read_csv(config.paths.manifest/"comment_pairs_v1.csv", require_paper_id=False)
    pairs = [p for p in pairs if p["verified_by_user"].strip().lower()=="true"]
    return pairs if limit is None else pairs[:limit]


def prepare_pair(config, pair):
    rows = {r["paper_id"]:r for r in manifest_rows(config)}
    target = rows[pair["original_paper_id"]]
    source_ids = [pair["comment_paper_id"]]
    if pair.get("reply_paper_id"):
        source_ids.append(pair["reply_paper_id"])
    documents = []
    for pid in source_ids:
        row = rows[pid]
        if not row.get("year"):
            raise ValueError(f"Verified source version year required: {pid}")
        pages = read_pages(config.paths.text/(pid+".jsonl"))
        _, stats = build_user_text(row,pages,10**9)
        documents.append({"row":row,"pages":pages,"available":stats["available_characters"]})
    cap = config.llm.stages.critique.max_chars
    budgets = [min(d["available"], cap//len(documents)) for d in documents]
    remaining = cap-sum(budgets)
    for index, d in enumerate(documents):
        extra = min(remaining,d["available"]-budgets[index])
        budgets[index] += extra
        remaining -= extra
    visible, stats, bodies = {}, {}, []
    for d, budget in zip(documents,budgets):
        pid=d["row"]["paper_id"]
        body, item_stats = build_user_text(d["row"],d["pages"],max(budget,1))
        visible[pid]=visible_pages(d["pages"],max(budget,1))
        stats[pid]=item_stats
        bodies.append(f"\n[Document source_paper_id={pid}]\n"+body)
    context = {"target_paper_id":target["paper_id"],"design":target["design"],
               "documents":[{k:d["row"].get(k,"") for k in ("paper_id","role","title","year","venue","authors")} for d in documents]}
    user = "Trusted context:\n"+json.dumps(context,ensure_ascii=False,sort_keys=True)+"\n\n"+"\n".join(bodies)
    taxonomy = load_taxonomy(config.paths.taxonomy)
    facet = [{k:getattr(m,k) for k in ("id","name_en","name_zh","mechanism")} for m in taxonomy.motifs_for(target["design"])]
    system = (config.paths.prompts/"critique_system.md").read_text(encoding="utf-8")
    system += "\nApplicable taxonomy:\n"+json.dumps(facet,ensure_ascii=False)
    model = critique_response_model(tuple(source_ids),target["design"])
    fingerprint = hashlib.sha256(json.dumps({"system":system,"user":user,"schema":model.model_json_schema(),
        "llm":config.llm.model_dump(mode="json"),"run_id":RUN_ID},sort_keys=True).encode("utf-8")).hexdigest()
    return {"pair":pair,"sources":source_ids,"rows":rows,"system":system,"user":user,"model":model,
            "visible":visible,"input_stats":stats,"fingerprint":fingerprint,
            "available_year":max(int(rows[pid]["year"]) for pid in source_ids)}


def extract_pair(config, runtime_config, document):
    pair=document["pair"]; pid=pair["pair_id"]
    path=config.paths.llm_cache.parent/"critique"/(pid+".json")
    policy={"version":EVIDENCE_VERIFIER_VERSION,"min_ratio":config.evidence.min_ratio}
    if path.exists():
        state=json.loads(path.read_text(encoding="utf-8"))
        if state["fingerprint"]==document["fingerprint"] and state.get("evidence_policy")==policy:
            CritiqueCard.model_validate(state["card"])
            return state | {"status":"skipped"}
        backup_file(path,config.paths.llm_cache.parent/"critique_backups")
    started=time.perf_counter()
    client=LLMClient(runtime_config)
    response=client.complete(system=document["system"],user=document["user"],
        response_model=document["model"],stage="critique",run_id=RUN_ID+":"+pid)
    record=json.loads((config.paths.llm_cache/(client.last_request_hash+".json")).read_text(encoding="utf-8"))
    data=response.model_dump(mode="json")
    evidence,checks,sources=[],[],[]
    for item in response.evidence:
        source=item.source_paper_id
        quote=item.model_dump(exclude={"source_paper_id"})
        from p2c.schemas import Evidence
        verified,audit=verify_with_relocation(Evidence.model_validate(quote),document["visible"][source],
                                              min_ratio=config.evidence.min_ratio)
        evidence.append(verified.model_dump(mode="json"));sources.append(source)
        checks.append(audit | {"source_paper_id":source})
    data["evidence"]=evidence
    comment=document["rows"][pair["comment_paper_id"]]
    original_metadata={k:data[k] for k in ("year","venue","authors")}
    data["year"]=int(comment["year"])
    if comment.get("venue"):data["venue"]=comment["venue"]
    if comment.get("authors"):data["authors"]=[a.strip() for a in comment["authors"].split(";") if a.strip()]
    card=CritiqueCard(**data,card_id="C:"+pair["comment_paper_id"],target_paper_id=pair["original_paper_id"],
        critique_paper_id=pair["comment_paper_id"],reply_paper_id=pair.get("reply_paper_id") or None)
    passed=sum(e.verified for e in card.evidence)
    state={"pair_id":pid,"status":"extracted","fingerprint":document["fingerprint"],"evidence_policy":policy,
        "card":card.model_dump(mode="json"),"raw_response":response.model_dump(mode="json"),
        "evidence_sources":sources,"evidence_checks":checks,"evidence_passed":passed,"evidence_total":len(evidence),
        "quality_passed":passed/len(evidence)>=.9,"available_year":document["available_year"],
        "source_years":{p:int(document["rows"][p]["year"]) for p in document["sources"]},
        "input_stats":document["input_stats"],"model_metadata_before_manifest":original_metadata,
        "request_hash":client.last_request_hash,"provider":record["provider"],"model":record["model"],
        "usage":record["usage"],"cli_metadata":record.get("cli_metadata"),"cache_hit":client.last_cache_hit,
        "elapsed_seconds":round(time.perf_counter()-started,3),"completed_at":datetime.now(timezone.utc).isoformat()}
    write_json(path,state)
    return state


def run_critique(config, *, limit=None, dry_run=False, pair_ids=None):
    pairs=select_pairs(config,limit=limit)
    if pair_ids is not None:
        wanted=set(pair_ids)
        if wanted-{p['pair_id'] for p in pairs}:raise ValueError('Unknown verified pair')
        pairs=[p for p in pairs if p['pair_id'] in wanted]
    if dry_run:
        return {"dry_run":True,"pairs":[p["pair_id"] for p in pairs],"requests":len(pairs)}
    documents=[prepare_pair(config,p) for p in pairs]
    runtime=config
    resolution={"requested_provider":config.llm.provider,"runtime_provider":config.llm.provider}
    previous=config.paths.reports/"T03_threats_audit.json"
    if config.llm.provider=="auto" and not config.llm.model.strip() and previous.exists():
        audit=json.loads(previous.read_text(encoding="utf-8"))
        backend=(audit.get("first_complete_provider_resolution") or {}).get("runtime_provider")
        if audit.get("hard_gates_passed") and backend in {"codex_cli","claude_cli"}:
            runtime=config.model_copy(deep=True);runtime.llm.provider=backend
            resolution.update(runtime_provider=backend,reason="reuse_successful_current_corpus_backend")
    started=time.perf_counter();results={}
    with ThreadPoolExecutor(max_workers=config.llm.max_concurrency) as executor:
        futures={executor.submit(extract_pair,config,runtime,d):d["pair"]["pair_id"] for d in documents}
        for future in as_completed(futures):
            pid=futures[future]
            try:result=future.result()
            except (LLMError,ValueError,OSError) as exc:
                result={"pair_id":pid,"status":"failed","error_type":type(exc).__name__}
            results[pid]=result
            print(f"Critique {pid}: {result['status']}",flush=True)
    states=[results[p["pair_id"]] for p in pairs]
    path=config.paths.kb/"cards_critique.parquet"
    prov_path=config.paths.kb/"cards_critique_provenance.json"
    old_prov=json.loads(prov_path.read_text(encoding="utf-8")) if prov_path.exists() else []
    selected_ids={"C:"+p["comment_paper_id"] for p in pairs}
    old_cards={c["card_id"]:c for c in pq.read_table(path).to_pylist()} if path.exists() else {}
    cards=[CritiqueCard.model_validate(s["card"]) for s in states if s["status"]!="failed" and s["quality_passed"]]
    provenance=[{k:s[k] for k in ("pair_id","available_year","source_years","evidence_sources","request_hash","provider")}
                | {"card_id":s["card"]["card_id"]} for s in states if s["status"]!="failed" and s["quality_passed"]]
    for p in old_prov:
        if p["card_id"] not in selected_ids:
            cards.append(CritiqueCard.model_validate(old_cards[p["card_id"]]));provenance.append(p)
    table=pa.Table.from_pylist([c.model_dump(mode="json") for c in cards],schema=card_arrow_schema(CritiqueCard))
    if not path.exists() or not pq.read_table(path).equals(table):
        backup_file(path,config.paths.llm_cache.parent/"critique_backups")
        path.parent.mkdir(parents=True,exist_ok=True)
        pending=path.with_suffix(".parquet.part")
        pq.write_table(table,pending);pending.replace(path)
    write_json(prov_path,provenance)
    report={"provider_resolution":resolution,"pairs":states,"cards":len(cards),
        "failed":[s["pair_id"] for s in states if s["status"]=="failed"],
        "quality_failed":[s["pair_id"] for s in states if s["status"]!="failed" and not s["quality_passed"]],
        "last_run_seconds":round(time.perf_counter()-started,3)}
    write_json(config.paths.reports/"T04_critique_audit.json",report)
    return report

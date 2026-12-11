"""Portable, factual provenance enrichment from existing local gateway records."""

import json
from pathlib import Path


def model_provenance(record):
    metadata=record.get("cli_metadata") or {}
    model=record.get("model")
    selector=record.get("model_selector")
    default=metadata.get("selected_default_model")
    return {"provider":record.get("provider"),"model":model,
            "model_selector":selector,"default_model_selector":default,
            "effective_model_selector":selector or default,
            "selection_mode":"explicit" if selector else "cli_default" if record.get("provider","").endswith("_cli") else "unreported",
            "actual_model":metadata.get("actual_model"),
            "run_id":record.get("run_id"),"cli_version":metadata.get("cli_version") or record.get("cli_version")}


def enrich(config, existing, *, design_card=None):
    result=dict(existing)
    if design_card and design_card["source"]=="ccie_light":
        return result | {"provider":"external:ccie","model":"external:ccie","model_selector":None,
                         "actual_model":None,"run_id":design_card["extraction_meta"]["run_id"]}
    if design_card:
        if result.get("extraction_meta") not in (None,design_card["extraction_meta"]):
            result={"card_id":design_card["card_id"]}
        result["extraction_meta"]=design_card["extraction_meta"]
        state_path=config.paths.llm_cache.parent/"design"/(design_card["paper_id"]+".json")
        if state_path.exists():
            state=json.loads(state_path.read_text(encoding="utf-8"))
            if state.get("card",{}).get("extraction_meta")==design_card.get("extraction_meta"):
                result.update({k:v for k,v in state.get("audit",{}).items() if k in {
                    "request_hash","provider","model","run_id"}})
        result.setdefault("run_id",design_card["extraction_meta"]["run_id"])
        result.setdefault("model",design_card["extraction_meta"]["model"])
    request=result.get("request_hash")
    path=config.paths.llm_cache/(request+".json") if request else None
    if path and path.exists():
        record=json.loads(path.read_text(encoding="utf-8"))
        result.update(model_provenance(record))
    for key in ("provider","model_selector","actual_model","run_id"):
        result.setdefault(key,None)
    result.setdefault("model",None)
    return result

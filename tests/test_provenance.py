import json

from p2c.config import AppConfig,PathsConfig
from p2c.provenance import enrich


def test_gateway_provenance_keeps_selector_separate_from_unreported_actual_model(tmp_path):
    config=AppConfig(paths=PathsConfig(llm_cache=tmp_path/"llm"))
    config.paths.llm_cache.mkdir()
    request="a"*64
    (config.paths.llm_cache/(request+".json")).write_text(json.dumps({
        "provider":"codex_cli","model":"chosen","run_id":"T03:1",
        "cli_metadata":{"selected_default_model":"chosen","actual_model":None}}),encoding="utf-8")
    result=enrich(config,{"request_hash":request,"actual_model":"stale","selected_run":1,
                          "statement_support_runs":[1],"motif_support_runs":[0,1]})
    assert result["provider"]=="codex_cli" and result["model_selector"] is None
    assert result["default_model_selector"]=="chosen" and result["effective_model_selector"]=="chosen"
    assert result["actual_model"] is None and result["selected_run"]==1
    assert result["statement_support_runs"]==[1] and result["motif_support_runs"]==[0,1]


def test_changed_design_metadata_does_not_reuse_old_provider_without_a_record(tmp_path):
    config=AppConfig(paths=PathsConfig(llm_cache=tmp_path/"llm"))
    card={"source":"self","paper_id":"paper2020","card_id":"D:paper2020",
          "extraction_meta":{"model":"new","run_id":"new_run","created_at":"new"}}
    result=enrich(config,{"provider":"old","extraction_meta":{"model":"old"}},design_card=card)
    assert result["provider"] is None and result["model"]=="new"
    assert result["extraction_meta"]==card["extraction_meta"]


def test_distributed_self_provenance_works_without_local_cache(tmp_path):
    config=AppConfig(paths=PathsConfig(llm_cache=tmp_path/"llm"))
    meta={"model":"selected","run_id":"T02","created_at":"date"}
    existing={"provider":"claude_cli","model_selector":"selected","extraction_meta":meta}
    card={"source":"self","paper_id":"paper2020","card_id":"D:paper2020","extraction_meta":meta}
    result=enrich(config,existing,design_card=card)
    assert result["provider"]=="claude_cli" and result["model_selector"]=="selected"

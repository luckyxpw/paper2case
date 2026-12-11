import hashlib
import json
from pathlib import Path
from unittest.mock import Mock

import pyarrow.parquet as pq
import pytest
from pydantic import ValidationError

from p2c.config import AppConfig, PathsConfig, project_root
from p2c.extract import threats
from p2c.ingest.candidates import PAPER_COLUMNS, replace_csv_if_changed
from p2c.llm import LLMError
from p2c.schemas import threat_response_model
from p2c.taxonomy import load_taxonomy


@pytest.mark.parametrize("role,raised,kind", [
    ("method","method_paper","generic"),("original","authors","instance"),
    ("applied","authors","instance"),("comment","comment","instance"),
])
def test_response_schema_constrains_design_role_and_facet(threat_payload,role,raised,kind):
    model=threat_response_model("DID",role)
    payload=threat_payload | {"raised_by":raised,"card_kind":kind}
    assert model.model_validate({"threats":[payload]}).threats
    enum=model.model_json_schema()["$defs"]["MotifId_DID"]["enum"]
    assert set(enum)=={m.id for m in load_taxonomy().motifs_for("DID")}
    assert "layer" not in model.model_json_schema()["$defs"][f"ExtractedThreat_DID_{role}"]["properties"]
    for bad in ({"design":"IV"},{"motif_id":"IV-WEAK"},{"layer":"identification"},{"raised_by":"wrong"}):
        with pytest.raises(ValidationError): model.model_validate({"threats":[payload | bad]})


@pytest.fixture
def pipeline(tmp_path,threat_payload,monkeypatch):
    config=AppConfig(paths=PathsConfig(
        taxonomy=project_root()/"specs/threat_taxonomy_v1.yaml",
        manifest=tmp_path/"manifest",text=tmp_path/"text",prompts=tmp_path/"prompts",
        kb=tmp_path/"kb",reports=tmp_path/"reports",llm_cache=tmp_path/"cache/llm",
    ))
    config.paths.prompts.mkdir()
    (config.paths.prompts/"threats_system.md").write_text(
        (project_root()/"prompts/threats_system.md").read_text(encoding="utf-8"),encoding="utf-8")
    rows=[]
    for pid,role in (("method2019","method"),("original2020","original"),("comment2021","comment"),("reply2022","reply")):
        rows.append(dict.fromkeys(PAPER_COLUMNS,"") | {"paper_id":pid,"role":role,"design":"DID","title":"Test paper","year":"2020"})
        config.paths.text.mkdir(exist_ok=True)
        (config.paths.text/(pid+".jsonl")).write_text(json.dumps({
            "page":1,"text":"We examine pre-treatment trends.","reference_spans":[],
        })+"\n",encoding="utf-8")
    replace_csv_if_changed(config.paths.manifest/"papers_v1.csv",PAPER_COLUMNS,rows)
    pair={"pair_id":"pair","original_paper_id":"original2020","comment_paper_id":"comment2021",
          "reply_paper_id":"reply2022","verified_by_user":"true","expected_motifs":"SECRET_EXPECTED"}
    replace_csv_if_changed(config.paths.manifest/"comment_pairs_v1.csv",list(pair),[pair])
    calls=[]
    switches={"fail":None,"empty":False}

    class FakeClient:
        last_cache_hit=False
        def __init__(self,settings):
            self.settings=settings
            self.last_request_hash=None
        def complete(self,**kwargs):
            assert kwargs["stage"]=="threats"
            assert "SECRET_EXPECTED" not in kwargs["user"]
            assert "Applicable taxonomy" in kwargs["system"]
            context=json.loads(kwargs["user"].split("\n\n",1)[0].split("\n",1)[1])
            source=context["source_paper_id"]
            index=int(kwargs["run_id"].rsplit(":",1)[1])
            calls.append((source,index))
            self.last_request_hash=hashlib.sha256((kwargs["user"]+kwargs["run_id"]).encode("utf-8")).hexdigest()
            if switches["fail"]==(source,index): raise LLMError("Synthetic provider failure")
            role=context["role"]
            payload=threat_payload | {"raised_by":"method_paper" if role=="method" else "comment" if role=="comment" else "authors",
                                     "card_kind":"generic" if role=="method" else "instance",
                                     "evidence":[{"quote":"We examine pre-treatment trends.","page":1}]}
            config.paths.llm_cache.mkdir(parents=True,exist_ok=True)
            (config.paths.llm_cache/(self.last_request_hash+".json")).write_text(json.dumps({
                "provider":"mock","model":"mock","usage":{"input_tokens":10,"output_tokens":5},
            }),encoding="utf-8")
            return kwargs["response_model"].model_validate({"threats":[] if switches["empty"] else [payload]})

    monkeypatch.setattr(threats,"LLMClient",FakeClient)
    return config,calls,switches


def test_full_corpus_can_stop_on_first_provider_failure_without_fallback(pipeline):
    config,calls,switches=pipeline
    config.llm.max_concurrency=1
    config.llm.provider='codex_cli'
    switches['fail']=('method2019',0)
    first=threats.run_threats(config,paper_ids=['method2019'],full_corpus=True,stop_on_provider_failure=True)
    assert first['failed']==1 and first['cancelled']==2
    assert calls==[('method2019',0)]
    assert first['provider_resolution']['runtime_provider']=='codex_cli'


def test_pipeline_three_runs_comment_target_provenance_and_zero_call_resume(pipeline):
    config,calls,_=pipeline
    preview=threats.run_threats(config,dry_run=True)
    assert preview["requests"]==9 and not calls and not config.paths.kb.exists()
    first=threats.run_threats(config)
    assert first["failed"]==0 and first["paper_count"]==3 and first["accepted_cards"]==3 and first["quality_failed"]==[]
    assert len(calls)==9 and len(set(calls))==9
    path=config.paths.kb/"cards_threat.parquet"
    cards=pq.read_table(path).to_pylist()
    comment=next(c for c in cards if c["raised_by"]=="comment")
    assert comment["paper_id"]=="original2020" and comment["evidence"][0]["verified"]
    provenance=json.loads((config.paths.kb/"cards_threat_provenance.json").read_text(encoding="utf-8"))
    assert next(p for p in provenance if p["card_id"]==comment["card_id"])["source_paper_id"]=="comment2021"
    mtime=path.stat().st_mtime_ns
    second=threats.run_threats(config)
    assert not second["incomplete_papers"] and len(calls)==9
    assert path.stat().st_mtime_ns==mtime
    assert second["first_complete_run_seconds"]==first["last_run_seconds"]
    assert all(r["status"]=="skipped" for p in second["papers"] for r in p["runs"])
    with pytest.raises(ValueError): threats.run_threats(config,paper_ids=["reply2022"],dry_run=True)


def test_partial_failure_resumes_only_the_missing_run(pipeline):
    config,calls,switches=pipeline
    switches["fail"]=("original2020",1)
    first=threats.run_threats(config)
    assert first["failed"]==1 and first["incomplete_papers"]==["original2020"]
    switches["fail"]=None
    second=threats.run_threats(config)
    assert second["failed"]==0 and len(calls)==10 and calls[-1]==("original2020",1)
    assert second["accepted_cards"]==3
    assert second["first_complete_run_seconds"] == pytest.approx(first["last_run_seconds"]+second["last_run_seconds"])


def test_empty_threat_lists_produce_typed_empty_parquet(pipeline):
    config,calls,switches=pipeline
    switches["empty"]=True
    result=threats.run_threats(config,limit=1)
    assert len(calls)==3 and result["accepted_cards"]==0 and result["lowconf_cards"]==0
    assert pq.read_table(config.paths.kb/"cards_threat.parquet").schema.field("agreement").type is not None



def test_auto_falls_back_after_recent_claude_quota_without_changing_model(pipeline, monkeypatch):
    from datetime import datetime, timezone
    from types import SimpleNamespace
    import p2c.llm_cli
    config,_,_=pipeline
    config.paths.llm_cache.mkdir(parents=True,exist_ok=True)
    event = {"created_at":datetime.now(timezone.utc).isoformat(), "provider":"claude_cli",
             "success":False, "error_type":"CLIRateLimit"}
    (config.paths.llm_cache/"usage.jsonl").write_text(json.dumps(event)+"\n",encoding="utf-8")
    monkeypatch.setattr(p2c.llm_cli,"probe_cli",lambda *args,**kwargs:SimpleNamespace(version="fixture"))
    effective,info=threats.resolve_batch_provider(config)
    assert effective.llm.provider=="codex_cli" and config.llm.provider=="auto"
    assert effective.llm.model==config.llm.model=="" and info["reason"].startswith("recent_claude")
    # Explicit model selectors cannot be silently routed to a different provider.
    config.llm.model="explicit-selector"
    effective,_=threats.resolve_batch_provider(config)
    assert effective.llm.provider=="auto"


def test_auto_does_not_fallback_after_a_newer_claude_success(pipeline, monkeypatch):
    from datetime import datetime, timezone
    config,_,_=pipeline
    config.paths.llm_cache.mkdir(parents=True,exist_ok=True)
    timestamp=datetime.now(timezone.utc).isoformat()
    events=[{"created_at":timestamp,"provider":"claude_cli","success":False,"error_type":"CLIRateLimit"},
            {"created_at":timestamp,"provider":"claude_cli","success":True,"error_type":None}]
    (config.paths.llm_cache/"usage.jsonl").write_text("".join(json.dumps(e)+"\n" for e in events),encoding="utf-8")
    effective,info=threats.resolve_batch_provider(config)
    assert effective is config and info["runtime_provider"]=="auto"

def test_new_prompt_fingerprint_starts_a_new_batch_timing_history(pipeline):
    config, calls, _ = pipeline
    first = threats.run_threats(config, limit=1)
    prompt = config.paths.prompts/"threats_system.md"
    prompt.write_text(prompt.read_text(encoding="utf-8")+"\nNew generic classification rule.\n", encoding="utf-8")
    second = threats.run_threats(config, limit=1)
    assert len(calls) == 6
    assert len(second["run_history"]) == 1
    assert second["first_complete_run_seconds"] == second["last_run_seconds"]
    assert second["papers"][0]["runs"][0]["fingerprint"] != first["papers"][0]["runs"][0]["fingerprint"]


def test_superseded_taxonomy_cards_in_selected_scope_are_not_validated(pipeline):
    config, _, _ = pipeline
    threats.run_threats(config, limit=1)
    path = config.paths.kb/"cards_threat.parquet"
    table = pq.read_table(path)
    rows = table.to_pylist()
    rows[0]["motif_id"] = "DID-BAD-CONTROLS"
    pq.write_table(__import__("pyarrow").Table.from_pylist(rows, schema=table.schema),path)
    result = threats.run_threats(config, limit=1)
    assert result["accepted_cards"] == 1
    assert pq.read_table(path).to_pylist()[0]["motif_id"] == "DID-PT-TREND"


def test_revision_report_uses_retained_status_and_keeps_expected_motifs_out_of_prompts(pipeline):
    from p2c.extract.threat_report import build_report
    config, calls, _ = pipeline
    audit = threats.run_threats(config)
    sources = [p["source_paper_id"] for p in audit["papers"]]
    baseline = {"accepted":{"count":3,"gen_other_count":1,"by_source":{s:{"GEN-OTHER":1} for s in sources}},
                "lowconf":{"count":1,"by_source":{}},"usage_lines":0}
    (config.paths.reports/"T03_fix_before.json").write_text(json.dumps(baseline),encoding="utf-8")
    (config.paths.llm_cache/"usage.jsonl").write_text("",encoding="utf-8")
    preview = build_report(config,dry_run=True)
    assert preview["hard_gates_passed"] and preview["accepted_cards"]==3
    assert not (config.paths.reports/"T03_fix.md").exists()
    result = build_report(config)
    assert result["hard_gates_passed"] and len(calls)==9
    report = (config.paths.reports/"T03_fix.md").read_text(encoding="utf-8")
    assert "reviews/T03_review.md" in report and "T03_fix_before.json" in report


def test_auto_uses_codex_after_two_distinct_recent_timeouts(pipeline, monkeypatch):
    from datetime import datetime, timezone
    from types import SimpleNamespace
    import p2c.llm_cli
    config,_,_=pipeline
    config.paths.llm_cache.mkdir(parents=True,exist_ok=True)
    events=[{"created_at":datetime.now(timezone.utc).isoformat(),"provider":"claude_cli",
             "success":False,"error_type":"CLITimeout","request_hash":str(i)} for i in range(2)]
    path=config.paths.llm_cache/"usage.jsonl"
    path.write_text(json.dumps(events[0])+"\n",encoding="utf-8")
    monkeypatch.setattr(p2c.llm_cli,"probe_cli",lambda *args,**kwargs:SimpleNamespace(version="fixture"))
    assert threats.resolve_batch_provider(config)[0] is config
    path.write_text("".join(json.dumps(e)+"\n" for e in events),encoding="utf-8")
    effective,info=threats.resolve_batch_provider(config)
    assert effective.llm.provider=="codex_cli"
    assert info["reason"]=="multiple_recent_claude_timeouts"
    assert effective.llm.model==config.llm.model==""


def test_incomplete_batch_resume_keeps_successful_runtime_backend(pipeline):
    config,calls,switches=pipeline
    switches["fail"]=("original2020",1)
    first=threats.run_threats(config)
    path=config.paths.reports/"T03_threats_audit.json"
    first["provider_resolution"]={"runtime_provider":"codex_cli"}
    path.write_text(json.dumps(first),encoding="utf-8")
    switches["fail"]=None
    resumed=threats.run_threats(config)
    assert not resumed["incomplete_papers"]
    assert resumed["provider_resolution"]["reason"]=="resume_previous_batch_backend"
    assert resumed["provider_resolution"]["runtime_provider"]=="codex_cli"
    assert len(calls)==10

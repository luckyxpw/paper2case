import json
from pathlib import Path
from unittest.mock import Mock

import pyarrow.parquet as pq
import pytest
from pydantic import ValidationError

from p2c.config import AppConfig, PathsConfig, project_root
from p2c.extract import critique
from p2c.ingest.candidates import PAPER_COLUMNS, replace_csv_if_changed
from p2c.schemas import critique_response_model


def payload():
    return {"critique_type":"comment","year":2008,"venue":"Test","authors":["Critic"],
            "motif_ids":["DID-INFERENCE"],"critique_summary":"The critic challenges inference. The reply disagrees.",
            "verdict":"disputed","evidence":[
                {"source_paper_id":"comment2008","quote":"Errors require clustering at the state level.","page":1},
                {"source_paper_id":"reply2012","quote":"We report revised clustered estimates.","page":1}]}


def test_response_requires_valid_source_evidence_from_both_documents():
    model=critique_response_model(("comment2008","reply2012"),"DID")
    assert len(model.model_validate(payload()).evidence)==2
    for bad in (
        payload() | {"evidence":payload()["evidence"][:1]},
        payload() | {"motif_ids":["IV-WEAK"]},
        payload() | {"evidence":[e | {"source_paper_id":"wrong"} for e in payload()["evidence"]]},
        payload() | {"evidence":[payload()["evidence"][0] | {"quote":"Errors ... clustering."},payload()["evidence"][1]]},
    ):
        with pytest.raises(ValidationError):model.model_validate(bad)


@pytest.fixture
def pipeline(tmp_path,monkeypatch):
    config=AppConfig(paths=PathsConfig(
        taxonomy=project_root()/"specs/threat_taxonomy_v1.yaml",
        manifest=tmp_path/"manifest",text=tmp_path/"text",prompts=tmp_path/"prompts",
        kb=tmp_path/"kb",reports=tmp_path/"reports",llm_cache=tmp_path/"cache/llm"))
    config.paths.prompts.mkdir()
    (config.paths.prompts/"critique_system.md").write_text(
        (project_root()/"prompts/critique_system.md").read_text(encoding="utf-8"),encoding="utf-8")
    rows=[]
    for pid,role,year,text in (
        ("original2000","original",2000,"Original abstract."),
        ("comment2008","comment",2008,"Errors require clustering at the state level."),
        ("reply2012","reply",2012,"We report revised clustered estimates.")):
        rows.append(dict.fromkeys(PAPER_COLUMNS,"")|{"paper_id":pid,"role":role,"design":"DID",
            "title":"Title","year":str(year),"authors":"Known Author","venue":"Verified Venue"})
        config.paths.text.mkdir(exist_ok=True)
        (config.paths.text/(pid+".jsonl")).write_text(json.dumps({"page":1,"text":text,"reference_spans":[]})+"\n",encoding="utf-8")
    replace_csv_if_changed(config.paths.manifest/"papers_v1.csv",PAPER_COLUMNS,rows)
    pair={"pair_id":"pair","original_paper_id":"original2000","comment_paper_id":"comment2008",
          "reply_paper_id":"reply2012","verified_by_user":"true","expected_motifs":"NEVER_SEND_GOLD"}
    replace_csv_if_changed(config.paths.manifest/"comment_pairs_v1.csv",list(pair),[pair])
    calls=[]
    class FakeClient:
        last_request_hash="a"*64
        last_cache_hit=False
        def __init__(self,settings):pass
        def complete(self,**kwargs):
            assert kwargs["stage"]=="critique"
            assert "NEVER_SEND_GOLD" not in kwargs["user"]+kwargs["system"]
            calls.append(kwargs)
            config.paths.llm_cache.mkdir(parents=True,exist_ok=True)
            (config.paths.llm_cache/(self.last_request_hash+".json")).write_text(
                json.dumps({"provider":"mock","model":"mock","usage":{"input_tokens":10,"output_tokens":5}}),encoding="utf-8")
            return kwargs["response_model"].model_validate(payload())
    monkeypatch.setattr(critique,"LLMClient",FakeClient)
    return config,calls


def test_pair_pipeline_verifies_against_correct_source_and_resumes_without_calls(pipeline):
    config,calls=pipeline
    assert critique.run_critique(config,dry_run=True)["requests"]==1 and not calls
    first=critique.run_critique(config)
    assert not first["failed"] and not first["quality_failed"] and len(calls)==1
    card=pq.read_table(config.paths.kb/"cards_critique.parquet").to_pylist()[0]
    assert card["year"]==2008 and card["venue"]=="Verified Venue" and card["authors"]==["Known Author"]
    assert all(e["verified"] for e in card["evidence"])
    assert all("source_paper_id" not in e for e in card["evidence"])
    prov=json.loads((config.paths.kb/"cards_critique_provenance.json").read_text(encoding="utf-8"))[0]
    assert prov["available_year"]==2012 and prov["evidence_sources"]==["comment2008","reply2012"]
    mtime=(config.paths.kb/"cards_critique.parquet").stat().st_mtime_ns
    assert critique.run_critique(config)["pairs"][0]["status"]=="skipped" and len(calls)==1
    assert (config.paths.kb/"cards_critique.parquet").stat().st_mtime_ns==mtime


def test_pair_preflight_budget_and_unknown_year_error(pipeline):
    config,_=pipeline
    doc=critique.prepare_pair(config,critique.select_pairs(config)[0])
    assert doc["available_year"]==2012
    assert set(doc["visible"])=={"comment2008","reply2012"}
    assert all(not s["truncated"] for s in doc["input_stats"].values())
    config.llm.stages.critique.max_chars=30
    doc=critique.prepare_pair(config,critique.select_pairs(config)[0])
    assert sum(s["input_characters"] for s in doc["input_stats"].values())<=30

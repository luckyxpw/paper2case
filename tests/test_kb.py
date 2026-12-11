import json

import bm25s
import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from p2c.config import AppConfig, PathsConfig, project_root
from p2c.ingest.candidates import PAPER_COLUMNS, replace_csv_if_changed
from p2c.ingest.ccie import card_arrow_schema
from p2c.kb.base_rates import effective_year, threat_rates
from p2c.kb.build import build_kb, kb_stats, published_artifacts
from p2c.schemas import DesignCard, ThreatCard, CritiqueCard


def find(rows,motif="DID-PT-TREND",year=2020,field=None):
    return next(r for r in rows if r["design"]=="DID" and r["motif_id"]==motif
                and r["as_of_year"]==year and r["field"]==field)


def test_rates_count_unique_papers_zero_threat_denominators_and_future_sources():
    designs=[{"paper_id":p,"source":"self","design":"DID","available_year":2020,"x_jel":["J21"],"y_jel":["I21"]}
             for p in ("a","b")]
    designs += [{"paper_id":"external","source":"ccie_light","design":"DID","available_year":2020}]
    threats=[{"paper_id":"a","card_kind":"instance","motif_id":"DID-PT-TREND","available_year":2020,
              "response_type":"not_addressed","severity":"medium"},
             {"paper_id":"a","card_kind":"instance","motif_id":"DID-PT-TREND","available_year":2020,
              "response_type":"diagnostic_test","severity":"high"},
             {"paper_id":"b","card_kind":"instance","motif_id":"DID-PT-TREND","available_year":2022,
              "response_type":"argument_only","severity":"low"},
             {"paper_id":"method","card_kind":"generic","motif_id":"DID-PT-TREND","available_year":2010,
              "response_type":"not_addressed","severity":"high"}]
    critiques=[{"card_id":"C:c","target_paper_id":"a","motif_ids":["DID-PT-TREND"],"year":2010,"available_year":2023}]
    rates=threat_rates(designs,threats,critiques)
    early=find(rates)
    assert early["n_papers_design"]==2 and early["n_papers_with_motif"]==1 and early["share"]==.5
    assert early["share_unaddressed"]==1 and early["severity_dist"]=={"high":1,"medium":0,"low":0}
    assert early["n_critiques"]==0 and early["n"]==2 and early["small_sample"]
    assert find(rates,field="I")["n_papers_design"]==2
    assert find(rates,year=2022)["n_papers_with_motif"]==2
    assert find(rates,year=2022)["share_unaddressed"]==.5
    assert find(rates,year=2023)["n_critiques"]==1
    assert find(rates,motif="DID-ANTICIPATION")["share"]==0
    assert not any(r["as_of_year"]==2010 for r in rates)


def test_availability_minimum_year_and_small_sample_boundary():
    card={"year":2021,"extraction_meta":{"manifest_year":2019}}
    assert effective_year(card,2020)==2019
    with pytest.raises(ValueError):effective_year({})
    designs=[{"paper_id":str(i),"source":"self","design":"IV","available_year":2020} for i in range(10)]
    rows=threat_rates(designs,[],[])
    assert all(r["n"]==10 and not r["small_sample"] and r["share"]==0 for r in rows)


@pytest.fixture
def corpus(tmp_path,design_payload,threat_payload):
    kb=tmp_path/"kb";kb.mkdir()
    config=AppConfig(paths=PathsConfig(
        taxonomy=project_root()/"specs/threat_taxonomy_v1.yaml",manifest=tmp_path/"manifest",raw_ccie=tmp_path/"raw_ccie",
        kb=kb,database=kb/"test.duckdb",index=kb/"index",llm_cache=tmp_path/"cache/llm",
        reports=tmp_path/"reports"))
    own=DesignCard.model_validate(design_payload|{"ccie_paper_id":"dp1"})
    other=DesignCard.model_validate(design_payload|{"paper_id":"second2021","card_id":"D:second2021","year":2021})
    external=[]
    for index in (1,2):
        external.append(DesignCard.model_validate(design_payload|{
            "paper_id":f"ccie-dp{index}","card_id":f"D:ccie-dp{index}","ccie_paper_id":f"dp{index}",
            "source":"ccie_light","jel_source":"ccie","evidence":[]}))
    threat=ThreatCard.model_validate(threat_payload|{
        "card_id":"T:example2020:DID-PT-TREND","paper_id":"example2020","agreement":1,"layer":"identification",
        "evidence":[{"quote":"Exact quote","page":1,"verified":True}]})
    generic=threat.model_copy(update={"card_id":"T:method2019:DID-PT-TREND","paper_id":"method2019",
                                    "card_kind":"generic","raised_by":"method_paper"})
    critic=CritiqueCard.model_validate({
        "card_id":"C:comment2022","target_paper_id":"example2020","critique_paper_id":"comment2022",
        "reply_paper_id":"reply2023","critique_type":"comment","year":2022,"venue":"Test","authors":["Critic"],
        "motif_ids":["DID-PT-TREND"],"critique_summary":"The critic disagrees. The reply disputes it.",
        "verdict":"disputed","evidence":[{"quote":"Exact quote","page":1,"verified":True},
                                      {"quote":"Reply quote","page":1,"verified":True}]})
    for name,cards,model in (("cards_design_self.parquet",[own,other],DesignCard),
                            ("cards_design_ccie.parquet",external,DesignCard),
                            ("cards_threat.parquet",[threat,generic],ThreatCard),
                            ("cards_critique.parquet",[critic],CritiqueCard)):
        pq.write_table(pa.Table.from_pylist([c.model_dump(mode="json") for c in cards],schema=card_arrow_schema(model)),kb/name)
    prov=[{"card_id":c.card_id,"source_paper_id":c.paper_id,"source_role":"method" if c.card_kind=="generic" else "applied",
           "source_year":"2019" if c.card_kind=="generic" else "2020","retained":True} for c in (threat,generic)]
    (kb/"cards_threat_provenance.json").write_text(json.dumps(prov),encoding="utf-8")
    (kb/"cards_critique_provenance.json").write_text(json.dumps([{
        "card_id":critic.card_id,"available_year":2023,"source_years":{"comment2022":2022,"reply2023":2023},
        "evidence_sources":["comment2022","reply2023"]}]),encoding="utf-8")
    method=pa.Table.from_pylist([{"design":"DID","field":None,"period":"2020-2024","n":20,"small_sample":False,"source":"ccie"}])
    pq.write_table(method,kb/"base_rates_method.parquet")
    rows=[dict.fromkeys(PAPER_COLUMNS,"")|{"paper_id":pid,"role":role,"design":"DID","year":str(year)}
          for pid,role,year in (("example2020","applied",2020),("second2021","original",2021),
              ("method2019","method",2019),("comment2022","comment",2022),("reply2023","reply",2023))]
    replace_csv_if_changed(config.paths.manifest/"papers_v1.csv",PAPER_COLUMNS,rows)
    return config


def test_build_deduplicates_creates_indexes_and_preserves_source_mapping(corpus):
    config=corpus
    preview=build_kb(config,dry_run=True)
    assert preview["counts"]["design_cards"]==3 and preview["ccie_duplicates_removed"]==1
    assert not config.paths.database.exists() and not config.paths.index.exists()
    result=build_kb(config)
    assert result["counts"]["threat_cards"]==2
    with duckdb.connect(str(config.paths.database),read_only=True) as db:
        assert db.execute("select count(*) from design_cards where source='self'").fetchone()[0]==2
        assert db.execute("select available_year from critique_cards").fetchone()[0]==2023
        assert db.execute("select evidence_sources from critique_cards").fetchone()[0]==["comment2022","reply2023"]
        assert db.execute("select linked_critique_ids from threat_cards where paper_id='example2020'").fetchone()[0]==["C:comment2022"]
        assert db.execute("select n_papers_with_motif from base_rates_threat where field is null and design='DID' and motif_id='DID-PT-TREND' and as_of_year=2020").fetchone()[0]==1
    for kind,count in (("a",3),("b",2)):
        _,index_root=published_artifacts(config)
        metadata=json.loads((index_root/kind/"metadata.json").read_text(encoding="utf-8"))
        assert metadata["documents"]==count
        index=bm25s.BM25.load(str(index_root/kind),load_corpus=True,mmap=True,show_progress=False,verbosity=0)
        assert len(index.corpus)==count
    stats=kb_stats(config)
    assert stats["counts"]["papers"]==5 and stats["max_threat_denominator"]==2


def test_build_is_idempotent_and_limited_preview_does_not_mutate(corpus):
    config=corpus
    build_kb(config)
    mtime=config.paths.database.stat().st_mtime_ns
    assert build_kb(config)["status"]=="unchanged"
    assert config.paths.database.stat().st_mtime_ns==mtime
    assert build_kb(config,limit=1,dry_run=True)["counts"]["papers"]==1
    assert config.paths.database.stat().st_mtime_ns==mtime


def test_admission_quarantines_target_design_threats_and_critique(corpus):
    from p2c.kb.build import collect
    (corpus.paths.kb/"admission.json").write_text(json.dumps({
        "excluded_papers":{"example2020":["design_evidence_below_90pct"]},"gen_other_passed":True}),encoding="utf-8")
    data=collect(corpus)
    assert not any(c["paper_id"]=="example2020" for c in data["design"])
    assert not any(c["ccie_paper_id"]=="dp1" for c in data["design"])
    assert data["ccie_quarantined"]==1
    assert not any(c["paper_id"]=="example2020" for c in data["threat"])
    assert not data["critique"]


def test_missing_index_component_rebuilds_without_model_calls(corpus):
    config=corpus
    build_kb(config)
    _,index_root=published_artifacts(config)
    path=index_root/"b/vocab.index.json"
    path.unlink()
    assert build_kb(config)["status"]=="built"
    _,new_index=published_artifacts(config)
    assert (new_index/"b/vocab.index.json").exists()


def test_rebuild_keeps_a_live_mmap_reader_on_its_immutable_snapshot(corpus):
    from p2c.retrieval.common import load_store
    build_kb(corpus)
    old=load_store(corpus)
    old_database,old_index=published_artifacts(corpus)
    path=corpus.paths.kb/"cards_design_self.parquet"
    original=pq.read_table(path)
    rows=original.to_pylist();rows[0]['title']='A revised title'
    pq.write_table(pa.Table.from_pylist(rows,schema=original.schema),path)
    assert build_kb(corpus)['status']=='built'
    database,index=published_artifacts(corpus)
    assert database!=old_database and index!=old_index
    assert old_database.exists() and (old_index/'a/metadata.json').exists()
    assert old.design[0]['title']!='A revised title'
    assert any(c['title']=='A revised title' for c in load_store(corpus).design)
    assert len(old.indexes['a'][0].get_scores(['policy']))==len(old.design)


def test_missing_instance_denominator_is_reported_in_full_build(corpus):
    config=corpus
    path=config.paths.kb/"cards_design_self.parquet"
    table=pq.read_table(path)
    pq.write_table(table.slice(1),path)
    with pytest.raises(ValueError,match="no self design denominator"):
        build_kb(config,dry_run=True)


def test_query_cache_identity_ignores_only_operational_snapshot_location(tmp_path):
    from p2c.kb.build import publication_fingerprint
    config=AppConfig(paths=PathsConfig(kb=tmp_path))
    path=tmp_path/'build_manifest.json'
    publication={'inputs':{'version':4,'files':{'cards':'same'}},'counts':{'design_cards':3},
                 'snapshot':{'directory':'generation-1','database':'kb.duckdb'},'legacy_database_updated':True}
    path.write_text(json.dumps(publication),encoding='utf-8');first=publication_fingerprint(config)
    publication['snapshot']['directory']='generation-2';publication['legacy_database_updated']=False
    path.write_text(json.dumps(publication),encoding='utf-8')
    assert publication_fingerprint(config)==first
    publication['inputs']['files']['cards']='changed'
    path.write_text(json.dumps(publication),encoding='utf-8')
    assert publication_fingerprint(config)!=first

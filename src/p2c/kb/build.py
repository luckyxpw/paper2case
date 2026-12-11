"""Validated local card warehouse and persistent BM25 indexes."""

import hashlib
import json
import time
import re
import shutil
from pathlib import Path

import bm25s
import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

from p2c.extract.threats import write_json
from p2c.ingest.ccie import card_arrow_schema
from p2c.ingest.pdf2text import manifest_rows
from p2c.kb.base_rates import effective_year, fields_of, rates_table, threat_rates
from p2c.schemas import DesignCard, ThreatCard, CritiqueCard
from p2c.taxonomy import load_taxonomy
from p2c.provenance import enrich
from p2c.kb.ccie_metadata import metadata_lookup, metadata_for, method_papers

BUILD_VERSION=5


def published_artifacts(config, publication=None):
    """Resolve one immutable database/index pair from the atomic manifest."""
    if publication is None:
        path=config.paths.kb/"build_manifest.json"
        publication=json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    snapshot=publication.get("snapshot")
    if not snapshot:return config.paths.database,config.paths.index
    name=snapshot["directory"];database_name=snapshot["database"]
    if not re.fullmatch(r"generation-\d+",name) or Path(database_name).name!=database_name:
        raise ValueError("Invalid knowledge-base snapshot path")
    directory=config.paths.index/name
    return directory/database_name,directory


def publication_fingerprint(config):
    """Content identity excludes the operational generation directory name."""
    path=config.paths.kb/"build_manifest.json"
    if not path.exists():return None
    publication=json.loads(path.read_text(encoding="utf-8"))
    semantic={k:v for k,v in publication.items() if k not in {"snapshot","legacy_database_updated"}}
    return hashlib.sha256(json.dumps(semantic,sort_keys=True,ensure_ascii=False).encode("utf-8")).hexdigest()


def read_cards(path,model):
    return [model.model_validate(c).model_dump(mode="json") for c in pq.read_table(path).to_pylist()]


def collect(config, *, limit=None):
    if limit is not None and limit<0:raise ValueError("limit must be nonnegative")
    manifest=manifest_rows(config)
    chosen=manifest if limit is None else manifest[:limit]
    selected={p["paper_id"] for p in chosen}
    admission_path=config.paths.kb/"admission.json"
    admission=json.loads(admission_path.read_text(encoding="utf-8")) if admission_path.exists() else {}
    if admission.get("gen_other_passed") is False:
        raise ValueError("Retained GEN-OTHER share must be below 15%; review admission report")
    rejected=set(admission.get("excluded_papers",{}))
    selected-=rejected
    paper_map={p["paper_id"]:p for p in manifest}
    own=read_cards(config.paths.kb/"cards_design_self.parquet",DesignCard)
    rejected_ccie={c["ccie_paper_id"] for c in own if c["paper_id"] in rejected and c.get("ccie_paper_id")}
    dpath=config.paths.kb/"cards_design_provenance.json"
    dprov={p["card_id"]:p for p in json.loads(dpath.read_text(encoding="utf-8"))} if dpath.exists() else {}
    for c in own:dprov[c["card_id"]]=enrich(config,dprov.get(c["card_id"],{"card_id":c["card_id"]}),design_card=c)
    own=[c for c in own if c["paper_id"] in selected]
    linked={c["ccie_paper_id"] for c in own if c.get("ccie_paper_id")}
    ccie_path=config.paths.kb/"cards_design_ccie.parquet"
    external=read_cards(ccie_path,DesignCard) if ccie_path.exists() else []
    lookup=metadata_lookup(config)
    duplicate_count=sum(c["ccie_paper_id"] in linked for c in external)
    quarantine_count=sum(c["ccie_paper_id"] in rejected_ccie for c in external)
    external=[c for c in external if c["ccie_paper_id"] not in linked|rejected_ccie]
    if limit is not None:external=external[:limit]
    designs=own+external
    for c in designs:
        c["available_year"]=effective_year(c,paper_map.get(c["paper_id"],{}).get("year"))
        meta=metadata_for(c,lookup) if c["source"]=="ccie_light" else None
        c["keywords"]=(meta.get("keywords") or "") if meta else ""
        c["metadata_jel_codes"]=(meta.get("jel_codes") or "") if meta else ""
        c["provenance"]=json.dumps(enrich(config,dprov.get(c["card_id"],{}),design_card=c),ensure_ascii=False)
        c["denominator_eligible"]=c["source"]=="self" and paper_map.get(c["paper_id"],{}).get("role") in {"original","applied"}
    own_map={c["paper_id"]:c for c in own}
    prov={p["card_id"]:p for p in json.loads((config.paths.kb/"cards_threat_provenance.json").read_text(encoding="utf-8"))}
    prov={key:enrich(config,value) for key,value in prov.items()}
    threats=read_cards(config.paths.kb/"cards_threat.parquet",ThreatCard)
    enriched=[]
    for c in threats:
        p=prov[c["card_id"]];source=p["source_paper_id"]
        if source not in selected or c["paper_id"] in rejected:continue
        if p.get("retained") is False:raise ValueError("Low-confidence card in retrieval input")
        if not any(e["verified"] for e in c["evidence"]):raise ValueError("Retained threat lacks verified evidence")
        target=own_map.get(c["paper_id"])
        if c["card_kind"]=="instance" and target is None:
            if limit is None:raise ValueError("Instance threat has no self design denominator")
            continue
        year=int(paper_map[source]["year"])
        if p["source_role"]!="comment" and target:year=target["available_year"]
        if target:year=max(year,target["available_year"])
        c.update(source_paper_id=source,available_year=year,
                 fields=sorted({j[0] for j in (target or {}).get("x_jel",[]) if j}) if c["card_kind"]=="instance" else [],
                 provenance=json.dumps(p,ensure_ascii=False))
        enriched.append(c)
    cprov={p["card_id"]:p for p in json.loads((config.paths.kb/"cards_critique_provenance.json").read_text(encoding="utf-8"))}
    cprov={key:enrich(config,value) for key,value in cprov.items()}
    critiques=read_cards(config.paths.kb/"cards_critique.parquet",CritiqueCard)
    critiques=[c for c in critiques if c["target_paper_id"] in own_map and c["critique_paper_id"] in selected
               and (not c["reply_paper_id"] or c["reply_paper_id"] in selected)]
    for c in critiques:
        p=cprov[c["card_id"]]
        source_years=p["source_years"]
        if int(p["available_year"])!=max(source_years.values()):
            raise ValueError("Critique availability must cover every supplied source")
        allowed={c["critique_paper_id"]} | ({c["reply_paper_id"]} if c["reply_paper_id"] else set())
        if set(p["evidence_sources"]) != allowed:
            raise ValueError("Critique evidence must identify every supplied source")
        c.update(available_year=max(int(p["available_year"]),own_map[c["target_paper_id"]]["available_year"]),
                 evidence_sources=p["evidence_sources"],provenance=json.dumps(p,ensure_ascii=False))
        if len(c["evidence_sources"])!=len(c["evidence"]):raise ValueError("Critique evidence source mapping mismatch")
    for c in enriched:
        c["linked_critique_ids"]=sorted(x["card_id"] for x in critiques if x["target_paper_id"]==c["paper_id"])
    for name,rows in (("design",designs),("threat",enriched),("critique",critiques)):
        ids=[c["card_id"] for c in rows]
        if len(ids)!=len(set(ids)):raise ValueError(f"Duplicate {name} card id")
    method_path=config.paths.kb/"base_rates_method.parquet"
    method=pq.read_table(method_path) if method_path.exists() else pa.Table.from_pylist([],schema=pa.schema([
        ("design",pa.string()),("field",pa.string()),("period",pa.string()),("period_start",pa.int32()),
        ("period_end",pa.int32()),("n",pa.int64()),("small_sample",pa.bool_()),("source",pa.string())]))
    if limit is not None:method=method.slice(0,limit)
    return {"design":designs,"threat":enriched,"critique":critiques,"papers":chosen,"method":method,
            "ccie_duplicates_removed":duplicate_count,
            "ccie_quarantined":quarantine_count,
            "provenance_updates":{"cards_design_provenance.json":list(dprov.values()),
                                  "cards_threat_provenance.json":list(prov.values()),
                                  "cards_critique_provenance.json":list(cprov.values())},
            "method_papers":method_papers(config,lookup) if limit is None else []}


def card_table(rows,model,extra):
    keys=set(model.model_fields)
    table=pa.Table.from_pylist([{k:v for k,v in c.items() if k in keys} for c in rows],schema=card_arrow_schema(model))
    for name,typ in extra:
        table=table.append_column(name,pa.array([c[name] for c in rows],type=typ))
    return table


def index_text(kind,card):
    keys=("title","research_question","x_concept","y_concept","x_variable","y_variable","variation_source","design_subtype","keywords","metadata_jel_codes") if kind=="a" else (
        "threat_statement","mechanism","response_detail")
    return "\n".join(str(card.get(k,"")) for k in keys)


def save_index(path,kind,cards):
    path.mkdir(parents=True,exist_ok=True)
    corpus=[{"card_id":c["card_id"],"available_year":c["available_year"],"text":index_text(kind,c)} for c in cards]
    if corpus:
        tokens=bm25s.tokenize([c["text"] for c in corpus],stopwords="english",show_progress=False)
        retriever=bm25s.BM25()
        retriever.index(tokens,show_progress=False)
        retriever.save(str(path),corpus=corpus,show_progress=False)
    write_json(path/"metadata.json",{"version":BUILD_VERSION,"kind":kind,"documents":len(corpus),
        "card_ids":[c["card_id"] for c in cards],"empty":not bool(corpus),"bm25s_version":bm25s.__version__,
        "fields":["title","research_question","x_concept","y_concept","x_variable","y_variable","variation_source","design_subtype","keywords","metadata_jel_codes"]
            if kind=="a" else ["threat_statement","mechanism","response_detail"]})


def _inputs(config,limit):
    paths=[config.paths.kb/n for n in ("cards_design_self.parquet","cards_design_ccie.parquet",
        "cards_threat.parquet","cards_threat_provenance.json","cards_critique.parquet",
        "cards_critique_provenance.json","base_rates_method.parquet")]
    paths.extend([config.paths.manifest/"papers_v1.csv",config.paths.taxonomy])
    paths.append(config.paths.kb/"cards_design_provenance.json")
    paths.append(config.paths.kb/"admission.json")
    paths.append(config.paths.raw_ccie/"stage1_paper_metadata.parquet")
    paths.extend(sorted(config.paths.raw_ccie.glob("claim_graph_edge_metadata_part*.parquet")))
    root=config.paths.taxonomy.parent.parent
    def key(path,index):
        try:return path.relative_to(root).as_posix()
        except ValueError:return f"configured/{index}-{path.name}"
    return {"version":BUILD_VERSION,"limit":limit,
            "files":{key(p,i):hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None for i,p in enumerate(paths)}}


def indexes_complete(root):
    required=("data.csc.index.npy","indices.csc.index.npy","indptr.csc.index.npy",
              "vocab.index.json","params.index.json","corpus.jsonl")
    for kind in ("a","b"):
        metadata=root/kind/"metadata.json"
        if not metadata.exists():return False
        value=json.loads(metadata.read_text(encoding="utf-8"))
        if not value["empty"] and not all((root/kind/name).exists() for name in required):return False
    return True


def build_kb(config, *, limit=None, dry_run=False):
    inputs=_inputs(config,limit)
    manifest_path=config.paths.kb/"build_manifest.json"
    previous=json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    previous_database,previous_index=published_artifacts(config,previous)
    destinations=[previous_database,previous_index/"a/metadata.json",previous_index/"b/metadata.json",
                  config.paths.kb/"base_rates.parquet"]
    if previous.get("inputs")==inputs and all(p.exists() for p in destinations) and indexes_complete(previous_index):
        return {"status":"unchanged","dry_run":dry_run,"counts":previous["counts"]}
    data=collect(config,limit=limit)
    counts={name:len(data[key]) for name,key in (("design_cards","design"),("threat_cards","threat"),("critique_cards","critique"),("papers","papers"))}
    if dry_run:return {"dry_run":True,"counts":counts,"ccie_duplicates_removed":data["ccie_duplicates_removed"],"limit":limit}
    rates=rates_table(threat_rates(data["design"],data["threat"],data["critique"],taxonomy=load_taxonomy(config.paths.taxonomy)))
    tables={
        "design_cards":card_table(data["design"],DesignCard,[("available_year",pa.int32()),("keywords",pa.string()),("metadata_jel_codes",pa.string()),("provenance",pa.string())]),
        "threat_cards":card_table(data["threat"],ThreatCard,[("source_paper_id",pa.string()),("available_year",pa.int32()),
                         ("fields",pa.list_(pa.string())),("linked_critique_ids",pa.list_(pa.string())),("provenance",pa.string())]),
        "critique_cards":card_table(data["critique"],CritiqueCard,[("available_year",pa.int32()),("evidence_sources",pa.list_(pa.string())),("provenance",pa.string())]),
        "base_rates_threat":rates,"base_rates_method":data["method"],
        "papers":pa.Table.from_pylist(data["papers"],schema=pa.schema([(k,pa.string()) for k in (
            data["papers"][0].keys() if data["papers"] else ["paper_id","role","design","title","year","pdf_path"])])),
    }
    tables["method_papers"]=pa.Table.from_pylist(data["method_papers"],schema=pa.schema([
        ("paper_id",pa.string()),("available_year",pa.int32()),("fields",pa.list_(pa.string())),
        ("jel_fields",pa.list_(pa.string())),("empirical",pa.bool_()),("design",pa.string())]))
    config.paths.index.mkdir(parents=True,exist_ok=True)
    config.paths.database.parent.mkdir(parents=True,exist_ok=True)
    tag=str(time.time_ns())
    generation=config.paths.index/("generation-"+tag)
    generation.mkdir()
    for kind,key in (("a","design"),("b","threat")):
        save_index(generation/kind,kind,data[key])
    database=generation/config.paths.database.name
    with duckdb.connect(str(database)) as connection:
        for name,table in tables.items():
            connection.register("input_table",table)
            connection.execute(f"CREATE TABLE {name} AS SELECT * FROM input_table")
            connection.unregister("input_table")
    backups=config.paths.llm_cache.parent/"kb_build_backups"/tag
    backups.mkdir(parents=True,exist_ok=True)
    # Readers may hold Windows mmap handles indefinitely. Never rename or
    # remove their generation; publish a new immutable pair instead.
    # Keep the configured DuckDB path as a compatibility mirror. Internal
    # readers use the manifest pair even when this mirror is locked.
    mirror=config.paths.database.with_name(config.paths.database.name+"."+tag+".part")
    shutil.copyfile(database,mirror)
    mirror_updated=True
    try:
        if config.paths.database.exists():shutil.copy2(config.paths.database,backups/config.paths.database.name)
        mirror.replace(config.paths.database)
    except PermissionError:
        mirror_updated=False
        mirror.unlink(missing_ok=True)
    rates_path=config.paths.kb/"base_rates.parquet"
    if not rates_path.exists() or not pq.read_table(rates_path).equals(rates):
        temporary=rates_path.with_suffix(".parquet.part")
        pq.write_table(rates,temporary);temporary.replace(rates_path)
    counts.update(base_rates_threat=rates.num_rows,base_rates_method=data["method"].num_rows)
    for filename,values in data["provenance_updates"].items():write_json(config.paths.kb/filename,values)
    inputs=_inputs(config,limit)
    result={"status":"built","inputs":inputs,"counts":counts,"ccie_duplicates_removed":data["ccie_duplicates_removed"],
            "ccie_quarantined":data["ccie_quarantined"],
            "snapshot":{"directory":generation.name,"database":database.name},"legacy_database_updated":mirror_updated,
            "indexes":{"a":len(data["design"]),"b":len(data["threat"])},"limited":limit is not None}
    write_json(manifest_path,result)
    return {k:v for k,v in result.items() if k!="inputs"}


def kb_stats(config, *, limit=None, dry_run=False):
    if limit is not None and limit<0:raise ValueError("limit must be nonnegative")
    database,_=published_artifacts(config)
    if not database.exists():raise FileNotFoundError("Knowledge base missing; run p2c kb build")
    with duckdb.connect(str(database),read_only=True) as connection:
        names=["design_cards","threat_cards","critique_cards","base_rates_threat","base_rates_method","papers"]
        if limit is not None:names=names[:limit]
        counts={name:connection.execute(f"SELECT count(*) FROM {name}").fetchone()[0] for name in names}
        distribution=connection.execute("SELECT design, source, count(*) AS n FROM design_cards GROUP BY 1,2 ORDER BY 1,2").fetchall()
        threats=connection.execute("SELECT design, card_kind, count(*) AS n FROM threat_cards GROUP BY 1,2 ORDER BY 1,2").fetchall()
        years=connection.execute("SELECT min(as_of_year),max(as_of_year),max(n),bool_and(small_sample) FROM base_rates_threat").fetchone()
        available={name:[{"design":a,"available_year":b,"n":n} for a,b,n in connection.execute(
            f"SELECT design,available_year,count(*) FROM {name} GROUP BY 1,2 ORDER BY 1,2").fetchall()]
            for name in ("design_cards","threat_cards")}
    return {"dry_run":dry_run,"counts":counts,"design_by_source":[{"design":a,"source":b,"n":n} for a,b,n in distribution],
            "threat_by_kind":[{"design":a,"card_kind":b,"n":n} for a,b,n in threats],
            "available_year_distribution":available,
            "threat_rates_years":list(years[:2]),"max_threat_denominator":years[2],"all_threat_rates_small_sample":years[3]}

"""Draft plans use only original opening sections; gold labels are attached later."""

import hashlib
import json
import re
import unicodedata
from pathlib import Path

import pyarrow.parquet as pq
from pydantic import Field, model_validator
from rapidfuzz import fuzz

from p2c.extract.critique import select_pairs
from p2c.ingest.pdf2text import manifest_rows, read_pages
from p2c.llm import LLMClient
from p2c.schemas import QuerySpec, SchemaModel, NonEmpty
from p2c.taxonomy import load_taxonomy

VERSION="T06_cases_v1"
OPENING_SELECTOR_VERSION=3


class ReviewQuerySpec(QuerySpec):
    x_jel_guess: list[str] = Field(min_length=1,max_length=3)
    y_jel_guess: list[str] = Field(min_length=1,max_length=3)

    @model_validator(mode="after")
    def valid_facets(self):
        if any(not re.fullmatch(r"[A-Z][0-9]{2}",x) for x in self.x_jel_guess+self.y_jel_guess):
            raise ValueError("Each JEL guess must be a three-character code")
        allowed={m.id for m in load_taxonomy().motifs_for(self.design)}
        if {m.value for m in self.suspected_motifs}-allowed:
            raise ValueError("Query motifs must apply to design")
        return self


class PlanDraft(SchemaModel):
    idea_text: NonEmpty = Field(max_length=1800)
    gold_query_spec: ReviewQuerySpec


def write_json(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    pending=path.with_suffix(path.suffix+".tmp")
    pending.write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    pending.replace(path)


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()] if path.exists() else []


def save_cases(path,cases):
    path.parent.mkdir(parents=True,exist_ok=True)
    pending=path.with_suffix(".jsonl.tmp")
    pending.write_text("".join(json.dumps(c,ensure_ascii=False)+"\n" for c in cases),encoding="utf-8")
    pending.replace(path)


def attach_aliases(config,case,documents,candidates):
    matches=alias_matches(documents,candidates)
    audit=config.paths.llm_cache.parent/"eval_aliases"/(case["case_id"]+".json")
    write_json(audit,matches)
    case["exclude_paper_ids"]=sorted({d["paper_id"] for d in documents}|{a["ccie_paper_id"] for a in matches})
    # Full CCIE metadata remains local; the portable draft carries only the
    # exclusions and match diagnostics required for evaluation review.
    case["alias_matches"]=[{k:v for k,v in a.items() if k not in {"title","authors"}} for a in matches]
    case["alias_evidence_path"]=str(audit)
    case["gold_query_spec"].update(as_of_year=case["as_of_year"],exclude_paper_ids=case["exclude_paper_ids"])
    ReviewQuerySpec.model_validate(case["gold_query_spec"])


def normalize_title(text):
    return " ".join(re.findall(r"[a-z0-9]+",unicodedata.normalize("NFKD",text).casefold()))


def surnames(authors):
    if isinstance(authors,str):authors=re.split(r";|\band\b",authors,flags=re.I)
    result=set()
    for author in authors or []:
        tokens=normalize_title(author).split()
        while tokens and tokens[-1] in {"jr","sr","ii","iii","iv"}:tokens.pop()
        if tokens:result.add(tokens[-1])
    return result


def alias_matches(documents,candidates,threshold=85):
    """Conservative title+surname match; every hit remains a human-review proposal."""
    matches=[]
    for doc in documents:
        def core_title(value):
            value=re.sub(r"(?i)\b(?:a\s+)?(?:comment|reply|rejoinder|response)\b"," ",value)
            return normalize_title(value)
        title=core_title(doc["title"])
        names=surnames(doc["authors"])
        for c in candidates:
            pid=str(c["paper_id"])
            candidate_title=core_title(c.get("title") or "")
            title_score=max(fuzz.token_sort_ratio(title,candidate_title),fuzz.token_set_ratio(title,candidate_title))
            shared=names & surnames(c.get("authors"))
            # Explicit manifest aliases also survive a subtitle/version mismatch.
            explicit=bool(doc.get("ccie_paper_id")) and pid.removeprefix("ccie-").casefold()==doc["ccie_paper_id"].casefold()
            if explicit or (title_score>=threshold and shared):
                local_id="ccie-"+re.sub(r"[^a-z0-9_-]+","-",pid.removeprefix("ccie-").lower()).strip("-")
                matches.append({"source_paper_id":doc["paper_id"],"ccie_paper_id":local_id,
                                "title":c.get("title"),"authors":c.get("authors"),"title_score":round(title_score,2),
                                "shared_surnames":sorted(shared),"explicit_manifest_alias":explicit,
                                "alias_needs_review":True})
    return sorted({(m["source_paper_id"],m["ccie_paper_id"]):m for m in matches}.values(),
                  key=lambda m:(m["source_paper_id"],-m["title_score"],m["ccie_paper_id"]))


def alias_candidates(config):
    path=config.paths.raw_ccie/"stage1_paper_metadata.parquet"
    candidates=pq.read_table(path,columns=["paper_id","title","authors"]).to_pylist() if path.exists() else []
    # Design cards can have a CCIE title absent from the paper-metadata release.
    for path in sorted(config.paths.kb.glob("cards_design_ccie*.parquet")):
        candidates+=pq.read_table(path,columns=["paper_id","title","authors"]).to_pylist()
    return candidates


def opening_sections(pages,max_chars=30000):
    """Keep abstract/introduction up to section 2/II, omitting damaged covers."""
    body=[];used=[];size=0
    # Section headings are short, single lines. Long numbered prose and wrapped
    # footnotes must not truncate the introduction at their leading '2'.
    boundary=re.compile(r"(?m)^[ \t]*(?:2\.?|II\.?)[ \t]+[A-Z][^\n]{2,68}$")
    first_section=re.compile(r"(?m)^[ \t]*(?:1\.?|I\.?)[ \t]+([A-Z][^\n]{2,68})$")
    for page in pages:
        if page.get("excluded_from_model") or page.get("is_reference"):continue
        text=(page.get("verification_texts") or [page["text"]])[0]
        if all(value in text.casefold() for value in ("jstor","your use","terms")):
            continue
        stop=boundary.search(text)
        first=first_section.search(text)
        if first and "introduction" not in first.group(1).casefold() and (stop is None or first.start()<stop.start()):
            stop=first
        if stop:text=text[:stop.start()]
        text=text[:max_chars-size]
        if text.strip():body.append(f"[Physical page {page['page']}]\n"+text);used.append(page["page"]);size+=len(text)
        if stop or size>=max_chars:break
    if not body:raise ValueError("No usable abstract/introduction text")
    return "\n\n".join(body),used


def query_system(taxonomy,design=None):
    motifs=taxonomy.motifs_for(design) if design else taxonomy.motifs
    return ("Build a research-plan QuerySpec from only the supplied idea. Do not use results, known criticisms, "
            "gold labels, author identities or outside paper knowledge. JEL guesses: 1-3 uppercase three-character "
            "codes on each side. Suspected motifs must apply to the selected design. Preserve given temporal and "
            "exclusion filters exactly. Return structured JSON. Taxonomy:\n"+
            json.dumps([{k:getattr(m,k) for k in ("id","name_en","design","mechanism")} for m in motifs],ensure_ascii=False))


def case_labels(config,critique):
    """Union only accepted comment cards; never infer retention from agreement."""
    path=config.paths.kb/"cards_threat.parquet"
    threats=pq.read_table(path).to_pylist() if path.exists() else []
    path=config.paths.kb/"cards_threat_provenance.json"
    provenance={r["card_id"]:r for r in json.loads(path.read_text(encoding="utf-8"))} if path.exists() else {}
    comment_id=critique["critique_paper_id"]
    retained=[]
    for card in threats:
        if card.get("raised_by")!="comment":continue
        meta=provenance.get(card["card_id"],{})
        source=meta.get("source_paper_id") or card.get("source_paper_id")
        if source==comment_id:
            if meta.get("retained") is False:raise ValueError("Unretained comment card in accepted file")
            retained.append(card)
    primary=sorted(set(critique["motif_ids"]))
    return {"gold_primary":primary,"gold_motifs":sorted(set(primary)|{r["motif_id"] for r in retained}),
            "gold_label_sources":{"critique_card_id":critique["card_id"],
                                  "retained_comment_card_ids":sorted(r["card_id"] for r in retained)}}


def make_cases(config,*,limit=None,dry_run=False,client=None,output_path=None):
    pairs=select_pairs(config,limit=limit)
    output=output_path or config.paths.eval/"cases_v1.jsonl"
    if dry_run:return {"dry_run":True,"pair_ids":[p["pair_id"] for p in pairs],"output":str(output)}
    rows={r["paper_id"]:r for r in manifest_rows(config)}
    critiques={c["critique_paper_id"]:c for c in pq.read_table(config.paths.kb/"cards_critique.parquet").to_pylist()}
    existing={c["case_id"]:c for c in read_jsonl(output)}
    candidates=alias_candidates(config)
    taxonomy=load_taxonomy(config.paths.taxonomy)
    client=client or LLMClient(config)
    stats=[]
    for pair in pairs:
        case_id="retro-"+pair["pair_id"]
        docs=[rows[pair[r+"_paper_id"]] for r in ("original","comment","reply") if pair.get(r+"_paper_id")]
        if case_id in existing:
            if existing[case_id].get("needs_review") and existing[case_id].get("alias_needs_review"):
                attach_aliases(config,existing[case_id],docs,candidates)
                save_cases(output,existing.values())
            stats.append({"case_id":case_id,"status":"skipped_existing"});continue
        original=rows[pair["original_paper_id"]]
        critique=critiques[pair["comment_paper_id"]]
        source,pages=opening_sections(read_pages(config.paths.text/(original["paper_id"]+".jsonl")))
        system=("Rewrite ONLY the supplied original paper's abstract/introduction as a prospective research plan in Chinese. "
                "Remove ALL empirical findings, coefficient magnitudes, significance, conclusions and any criticism or reply. "
                "Use at most 700 Chinese characters in 1-2 paragraphs. Do not add threat diagnostics, robustness suggestions, "
                "modern estimators or alternative instrument functional forms. These do not belong in idea_text. "
                "The taxonomy is ONLY for QuerySpec; never turn its warnings into extra research-plan content. "
                "Do not name papers/authors or identify the historical controversy. Keep proposed variables, sample and "
                "identification variation. Set gold_query_spec from that plan; it is only a draft for human review.\n"+
                query_system(taxonomy,pair["design"]))
        # No comment text, expected_motifs or gold critique labels enter the LLM.
        draft=client.complete(system=system,user=json.dumps({"design":pair["design"],"original_opening":source},ensure_ascii=False),
                              response_model=PlanDraft,run_id=VERSION+":"+pair["pair_id"],stage="design")
        year=int(original["year"])
        query=draft.gold_query_spec.model_dump(mode="json")
        query.update(as_of_year=year,exclude_paper_ids=[])
        if query["design"]!=pair["design"]:raise ValueError("Generated design disagrees with verified pair")
        case={"case_id":case_id,"type":"retro","idea_text":draft.idea_text,"as_of_year":year,
              "exclude_paper_ids":[],**case_labels(config,critique),"gold_critique_card_id":critique["card_id"],
              "gold_query_spec":query,"needs_review":True,"alias_needs_review":True,
              "notes":"Cutoff uses the supplied original PDF version year; stable paper_id may contain a later publication year. "
                      "QuerySpec and plan require human review. Gold motifs are the union of critique and accepted comment threats; gold_primary comes from critique. Alias candidates require review.",
              "generation":{"version":VERSION,"original_paper_id":original["paper_id"],"physical_pages":pages,
                            "opening_selector_version":OPENING_SELECTOR_VERSION,
                            "opening_sha256":hashlib.sha256(source.encode("utf-8")).hexdigest(),
                            "request_hash":client.last_request_hash}}
        attach_aliases(config,case,docs,candidates)
        existing[case_id]=case
        save_cases(output,existing.values())
        stats.append({"case_id":case_id,"status":"created","aliases":len(case["alias_matches"]),"request_hash":client.last_request_hash})
    return {"dry_run":False,"output":str(output),"cases":stats,"gate":"human_review_required"}

"""Cumulative, unique-paper threat frequencies; no model calls."""

from collections import Counter

import pyarrow as pa

from p2c.taxonomy import load_taxonomy


RATE_SCHEMA = pa.schema([
    ("design",pa.string()),("motif_id",pa.string()),("field",pa.string()),("as_of_year",pa.int32()),
    ("n_papers_design",pa.int64()),("n_papers_with_motif",pa.int64()),("share",pa.float64()),
    ("share_unaddressed",pa.float64()),
    ("severity_dist",pa.struct([("high",pa.int64()),("medium",pa.int64()),("low",pa.int64())])),
    ("n_critiques",pa.int64()),("source",pa.string()),("n",pa.int64()),("small_sample",pa.bool_()),
])


def fields_of(card):
    return sorted({code[0].upper() for key in ("x_jel","y_jel") for code in card.get(key,[])
                   if code and code[0].isalpha()})


def effective_year(card, manifest_year=None):
    meta=card.get("extraction_meta") or {}
    years=[int(y) for y in (card.get("year"),meta.get("manifest_year"),manifest_year) if y not in (None,"")]
    if not years:
        raise ValueError("A source availability year is required")
    return min(years)


def threat_rates(designs, threats, critiques, *, taxonomy=None):
    """Denominator: self original/applied papers, including zero-threat papers.

    A field is the union of x/y JEL initials; field=None is the overall stratum.
    share_unaddressed is conditional on papers with the motif, with a paper
    counted once if any available card explicitly leaves that motif unaddressed.
    Severity is each paper's maximum, so severity counts sum to the numerator.
    """
    taxonomy=taxonomy or load_taxonomy()
    papers={d["paper_id"]:d for d in designs if d["source"]=="self" and d.get("denominator_eligible",True)}
    instances=[t for t in threats if t["card_kind"]=="instance"]
    if any(t["paper_id"] not in papers for t in instances):
        raise ValueError("Instance threat has no self design denominator")
    years=sorted({d["available_year"] for d in papers.values()} |
                 {t["available_year"] for t in instances} |
                 {c["available_year"] for c in critiques})
    results=[]
    severity_rank={"low":0,"medium":1,"high":2}
    for year in years:
        for design in sorted({p["design"] for p in papers.values()}):
            eligible=[p for p in papers.values() if p["design"]==design and p["available_year"]<=year]
            fields=[None]+sorted({f for p in eligible for f in fields_of(p)})
            for field in fields:
                denominator={p["paper_id"] for p in eligible if field is None or field in fields_of(p)}
                if not denominator:
                    continue
                for motif in taxonomy.motifs_for(design):
                    rows=[t for t in instances if t["paper_id"] in denominator
                          and t["motif_id"]==motif.id and t["available_year"]<=year]
                    with_motif={t["paper_id"] for t in rows}
                    unaddressed={t["paper_id"] for t in rows if t["response_type"] in {
                        "not_addressed","acknowledged_not_addressed"}}
                    severities=Counter()
                    for pid in with_motif:
                        worst=max((t["severity"] for t in rows if t["paper_id"]==pid),key=severity_rank.get)
                        severities[worst]+=1
                    n_critiques=len({c["card_id"] for c in critiques if c["target_paper_id"] in denominator
                        and c["available_year"]<=year and motif.id in c["motif_ids"]})
                    n=len(denominator)
                    results.append({"design":design,"motif_id":motif.id,"field":field,"as_of_year":year,
                        "n_papers_design":n,"n_papers_with_motif":len(with_motif),"share":len(with_motif)/n,
                        "share_unaddressed":len(unaddressed)/len(with_motif) if with_motif else 0.,
                        "severity_dist":{k:severities[k] for k in ("high","medium","low")},
                        "n_critiques":n_critiques,"source":"self_instance_cards","n":n,"small_sample":n<10})
    return results


def rates_table(rows):
    return pa.Table.from_pylist(rows,schema=RATE_SCHEMA)

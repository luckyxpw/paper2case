"""Refresh distributable CCIE derivatives; read upstream Parquet as data only."""

import hashlib
import csv
import json
import math
import random
import re
import shutil
import time
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from p2c.config import AppConfig
from p2c.schemas import DesignCard, Evidence, ExtractionMeta
from p2c.ingest.candidates import (
    CANDIDATE_COLUMNS, TITLE_MATCH_THRESHOLD, backup_file, exclude_s3_draft_titles,
    initialize_manifests, merge_draft_manifests, read_drafts,
    replace_csv_if_changed, select_candidates,
)

UPSTREAM_REVISION = "b61a86736ccf6ec58428404f44ac32882808523a"
RAW_BASE = f"https://raw.githubusercontent.com/prashgarg/CausalClaimsInEconomics/{UPSTREAM_REVISION}"
SOURCE_FILES = (
    "analysis_data/core/paper_level/stage1_paper_metadata.parquet",
    *(f"analysis_data/core/graph_aggregated/claim_graph_edge_metadata_part0{i}.parquet" for i in range(1, 4)),
)
METHOD_MAP = {"did": "DID", "iv": "IV", "event study": "DID"}
LEGACY_SSIV_PATTERN = re.compile(
    r"bartik|shift[- ]share|industry (mix|composition|shares)|exposure design|share[- ]weighted|enclave",
    re.IGNORECASE,
)
SSIV_RULE_VERSION = "gp-arxiv2405.20604v2-context-v2"
SSIV_REFERENCE = "https://arxiv.org/html/2405.20604v2"
# The paper distinguishes Bartik/shift-share mentions from generic IV terms.
# Separator variants and contextual guards below are our implementation choices.
SSIV_PATTERN = re.compile(r"\b(?:bartik|shift[\s-]*shares?|ssiv)\b", re.IGNORECASE)
SSIV_CONTEXT_PATTERN = re.compile(
    r"\b(?:industry[\s-]+(?:mix|composition|shares?)|share[\s-]+weight(?:ed|ing)|"
    r"(?:immigra(?:nt|tion)|migrant)[\s-]+enclaves?|enclave[\s-]+instruments?)\b", re.IGNORECASE,
)
SSIV_EXPOSURE_PATTERN = re.compile(r"\bexposure[\s-]+designs?\b", re.IGNORECASE)
SSIV_COMPONENT_PATTERN = re.compile(r"\bshares?\b.*\b(?:shocks?|growth)\b|\b(?:shocks?|growth)\b.*\bshares?\b", re.IGNORECASE | re.DOTALL)
# Conservative, explicit-method denominator. 'other' and unknown classifications
# are not silently assumed empirical; the report exposes all excluded groups.
EMPIRICAL_METHODS = {
    "did", "iv", "event study", "rct", "rdd", "fixed effects models",
    "structural estimation", "bayesian methods", "var", "matching methods",
    "machine learning methods", "synthetic controls",
}
REQUIRED_GRAPH_COLUMNS = {
    "paper_id", "title", "year", "edge_overlap", "cause", "effect",
    "sources_of_exogenous_variation", "jel_cause", "jel_effect", "causal_inference_method",
}


def download_sources(raw_dir: Path, *, dry_run: bool = False) -> list[Path]:
    """Download atomically; validate existing files and never re-download them."""
    targets = [raw_dir / Path(relative).name for relative in SOURCE_FILES]
    if dry_run:
        return targets
    raw_dir.mkdir(parents=True, exist_ok=True)
    manifest = []
    for relative, target in zip(SOURCE_FILES, targets, strict=True):
        if not target.exists():
            print(f"Downloading {target.name}", flush=True)
            pending = target.with_suffix(".parquet.part")
            for attempt in range(3):
                try:
                    request = Request(f"{RAW_BASE}/{relative}", headers={"User-Agent": "Paper2Case-local-import"})
                    with urlopen(request, timeout=30) as response, pending.open("wb") as handle:
                        shutil.copyfileobj(response, handle, length=64 * 1024)
                    # Own the descriptor explicitly: Windows otherwise retains
                    # a lock when a Parquet reader's constructor rejects HTML.
                    with pending.open("rb") as validation_handle:
                        with pq.ParquetFile(validation_handle):
                            pass
                    pending.replace(target)
                    break
                except (OSError, URLError) as exc:
                    if attempt == 2:
                        raise
                    print(f"Retry {target.name}: {type(exc).__name__}", flush=True)
                    time.sleep(2 ** attempt)
                finally:
                    pending.unlink(missing_ok=True)
        parquet = pq.ParquetFile(target)
        digest = hashlib.sha256()
        with target.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        manifest.append({
            "file": target.name, "url": f"{RAW_BASE}/{relative}",
            "revision": UPSTREAM_REVISION, "sha256": digest.hexdigest(),
            "bytes": target.stat().st_size, "rows": parquet.metadata.num_rows,
        })
        print(f"Ready {target.name}: {parquet.metadata.num_rows} rows", flush=True)
    (raw_dir / "sources.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    return targets


def data_dictionary(paths: list[Path]) -> dict:
    """Count Arrow nulls and retain three distinct non-null examples per column."""
    result = {}
    for path in paths:
        parquet = pq.ParquetFile(path)
        columns = {
            field.name: {"dtype": str(field.type), "nulls": 0, "examples": []}
            for field in parquet.schema_arrow
        }
        seen = {name: set() for name in columns}
        for batch in parquet.iter_batches(batch_size=4096):
            for name, array in zip(batch.schema.names, batch.columns, strict=True):
                record = columns[name]
                record["nulls"] += array.null_count
                if len(record["examples"]) < 3:
                    for value in pc.unique(array).to_pylist():
                        if value is None:
                            continue
                        marker = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
                        if marker not in seen[name]:
                            seen[name].add(marker)
                            record["examples"].append(value)
                        if len(record["examples"]) == 3:
                            break
        rows = parquet.metadata.num_rows
        for record in columns.values():
            record["missing_ratio"] = record["nulls"] / rows if rows else 0
        result[path.name] = {"rows": rows, "columns": columns}
    return result


def write_dictionary(paths: list[Path], output: Path) -> dict:
    dictionary = data_dictionary(paths)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(dictionary, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8",
    )
    return dictionary


def text(value) -> str:
    return value if isinstance(value, str) else ""


def normalize_title(value) -> str:
    return " ".join(text(value).casefold().split())


def integer_year(value) -> int | None:
    if isinstance(value, (int, float)) and math.isfinite(value) and value == int(value) and value > 0:
        return int(value)
    return None


def metadata_external_id(paper_id: str) -> str | None:
    if paper_id.endswith("_nber"):
        return "w" + paper_id.removesuffix("_nber")
    if paper_id.endswith("_cepr"):
        return paper_id.removesuffix("_cepr")
    return None


def metadata_indexes(path: Path) -> tuple[dict, dict]:
    rows = pq.read_table(path).to_pylist()
    by_id, by_title = defaultdict(list), defaultdict(list)
    for row in rows:
        by_id[metadata_external_id(row["paper_id"])].append(row)
        key = (normalize_title(row["title"]), integer_year(row["year_of_release"]))
        if key[0] and key[1] is not None:
            by_title[key].append(row)
    return by_id, by_title


def match_metadata(paper: dict, by_id: dict, by_title: dict) -> tuple[dict | None, str]:
    """Validate transformed IDs by exact normalized title/year; no fuzzy matches."""
    key = (normalize_title(paper["title"]), paper["year"])
    matches = [r for r in by_id.get(paper["paper_id"], []) if (
        normalize_title(r["title"]), integer_year(r["year_of_release"])
    ) == key]
    if len(matches) == 1:
        return matches[0], "id_and_title_year"
    if len(matches) > 1:
        return None, "ambiguous_metadata"
    matches = by_title.get(key, [])
    if len(matches) == 1:
        return matches[0], "unique_title_year"
    return None, "ambiguous_metadata" if matches else "unmatched_metadata"


def fields_for(row: dict, field_columns: list[str]) -> list[str]:
    return sorted(name.removeprefix("is_") for name in field_columns if row.get(name) is True)


def ssiv_signal(row: dict) -> dict | None:
    original = text(row.get("sources_of_exogenous_variation")) + " " + text(row.get("causal_identification"))
    normalized = unicodedata.normalize("NFKC", original).translate(str.maketrans({
        **{char: "-" for char in "‐‑‒–—―−"}, "\u00ad": "", "\u200b": "",
    }))
    match = SSIV_PATTERN.search(normalized)
    if match:
        return {"match": match.group(), "match_family": "explicit_method", "matched_text": original}
    if text(row.get("causal_inference_method")).strip().lower() != "iv":
        return None
    match = SSIV_CONTEXT_PATTERN.search(normalized)
    family = "iv_share_structure"
    if match is None and SSIV_COMPONENT_PATTERN.search(normalized):
        match = SSIV_EXPOSURE_PATTERN.search(normalized)
        family = "iv_exposure_components"
    return {"match": match.group(), "match_family": family, "matched_text": original} if match else None


def design_for(row: dict) -> str | None:
    design = METHOD_MAP.get(text(row.get("causal_inference_method")).strip().lower())
    if design is not None and ssiv_signal(row):
        return "SSIV"
    return design


def parse_snippets(value) -> list[str]:
    if isinstance(value, list):
        return [snippet for part in value for snippet in parse_snippets(part)]
    if isinstance(value, str) and value.strip():
        if value.lstrip().startswith("["):
            try:
                parsed = json.loads(value)
            except ValueError:
                pass
            else:
                if isinstance(parsed, list):
                    return parse_snippets(parsed)
        return [value]
    return []


def collect_papers(graph_paths: list[Path], *, retain_edges: bool = True) -> tuple[dict, dict]:
    """Scan all edges for denominators, retaining only qualifying design edges."""
    papers: dict[str, dict] = {}
    audit = {
        "graph_rows": 0, "eligible_rows": 0, "invalid_year_rows": 0,
        "missing_title_rows": 0, "method_rows": Counter(), "field_columns": [],
        "optional_columns_present": {}, "duplicate_eligible_edges": 0,
    }
    for path in graph_paths:
        file = pq.ParquetFile(path)
        missing = REQUIRED_GRAPH_COLUMNS - set(file.schema_arrow.names)
        if missing:
            raise ValueError(f"Missing CCIE columns in {path.name}: {sorted(missing)}")
        field_columns = [name for name in file.schema_arrow.names if name.startswith("is_") and (
            pa.types.is_boolean(file.schema_arrow.field(name).type)
        )]
        if audit["field_columns"] and field_columns != audit["field_columns"]:
            raise ValueError("Field flags differ across CCIE shards")
        audit["field_columns"] = field_columns
        optional = [name for name in ("claim_snippets", "causal_identification") if name in file.schema_arrow.names]
        audit["optional_columns_present"][path.name] = optional
        columns = sorted(REQUIRED_GRAPH_COLUMNS | set(field_columns) | set(optional))
        if not retain_edges:
            columns = sorted({"paper_id","title","year","causal_inference_method","sources_of_exogenous_variation"} | set(field_columns) | ({"causal_identification"} if "causal_identification" in optional else set()))
        for batch in file.iter_batches(batch_size=8192, columns=columns):
            for row in batch.to_pylist():
                audit["graph_rows"] += 1
                method = text(row["causal_inference_method"]).strip().lower()
                audit["method_rows"][method] += 1
                year = integer_year(row["year"])
                if year is None:
                    audit["invalid_year_rows"] += 1
                    continue
                paper = papers.setdefault(row["paper_id"], {
                    "paper_id": row["paper_id"], "title": text(row["title"]), "year": year,
                    "methods": set(), "fields": set(), "all_designs": set(), "edges": {},
                })
                # Refuse to attach conflicting years/titles to an identifier.
                if year != paper["year"] or (row["title"] and paper["title"] and (
                    normalize_title(row["title"]) != normalize_title(paper["title"])
                )):
                    raise ValueError(f"Conflicting identity for graph paper {row['paper_id']}")
                if not paper["title"]:
                    paper["title"] = text(row["title"])
                paper["methods"].add(method)
                paper["fields"].update(fields_for(row, field_columns))
                design = design_for(row)
                if design:
                    paper["all_designs"].add(design)
                if not retain_edges:
                    continue
                if design is None or row["edge_overlap"] < 4:
                    continue
                if not text(row["title"]).strip():
                    audit["missing_title_rows"] += 1
                    continue
                audit["eligible_rows"] += 1
                row["design"] = design
                row["legacy_design"] = (
                    "SSIV" if LEGACY_SSIV_PATTERN.search(text(row.get("sources_of_exogenous_variation")) + " " + text(row.get("causal_identification")))
                    else METHOD_MAP[method]
                )
                key = (row["cause"], row["effect"])
                previous = paper["edges"].get(key)
                if previous is not None:
                    audit["duplicate_eligible_edges"] += 1
                if previous is None or row["edge_overlap"] > previous["edge_overlap"]:
                    paper["edges"][key] = row
    return papers, audit


def preferred_design(designs: set[str]) -> str:
    # One design per paper; SSIV is a subtype of IV and takes precedence.
    return next(design for design in ("SSIV", "IV", "DID") if design in designs)


def jel_codes(value: str) -> list[str]:
    return list(dict.fromkeys(re.findall(r"\b[A-Z][0-9]{2}\b", value.upper())))


def build_cards(papers: dict, metadata_path: Path) -> tuple[list[DesignCard], list[dict], dict]:
    by_id, by_title = metadata_indexes(metadata_path)
    cards, candidates, matches, regex_examples = [], [], Counter(), []
    reclassified, legacy_counts = [], Counter()
    created_at = datetime.now(timezone.utc)
    for paper_id, paper in sorted(papers.items()):
        edges = sorted(paper["edges"].values(), key=lambda r: (-r["edge_overlap"], r["cause"], r["effect"]))
        if not edges:
            continue
        metadata, match = match_metadata(paper, by_id, by_title)
        matches[match] += 1
        metadata = metadata or {}
        design = preferred_design({row["design"] for row in edges})
        old_design = preferred_design({row["legacy_design"] for row in edges})
        legacy_counts[old_design] += 1
        if old_design != design:
            reclassified.append({"ccie_paper_id": paper_id, "title": paper["title"], "old_design": old_design, "new_design": design})
        top = edges[:3]
        sources = list(dict.fromkeys(row["sources_of_exogenous_variation"] for row in edges if text(row["sources_of_exogenous_variation"]).strip()))
        variation = "; ".join(sources)
        subtype = "other"
        if design == "DID" and any(row["causal_inference_method"].strip().lower() == "event study" for row in edges):
            subtype = "event_study"
        if design == "SSIV":
            subtype = "immigrant_enclave" if re.search(r"enclave", variation, re.I) else "bartik" if SSIV_PATTERN.search(
                unicodedata.normalize("NFKC", variation).translate(str.maketrans({char: "-" for char in "‐‑‒–—―−"}))
            ) else "other"
            matched_edge = next(row for row in edges if row["design"] == "SSIV")
            regex_examples.append({
                "ccie_paper_id": paper_id, "title": paper["title"],
                "method": matched_edge["causal_inference_method"],
                **ssiv_signal(matched_edge),
                "edge_overlap": matched_edge["edge_overlap"],
            })
        snippets = list(dict.fromkeys(s for row in edges for s in parse_snippets(row.get("claim_snippets"))))
        snippets = list(dict.fromkeys(snippets + parse_snippets(metadata.get("claim_snippets"))))
        local_id = "ccie-" + re.sub(r"[^a-z0-9_-]+", "-", paper_id.lower()).strip("-")
        card = DesignCard(
            card_id=f"D:{local_id}", paper_id=local_id, source="ccie_light", jel_source="ccie",
            title=paper["title"], authors=[a.strip() for a in text(metadata.get("authors")).split(";") if a.strip()],
            year=paper["year"], venue="", doi=None, ccie_paper_id=paper_id,
            research_question="; ".join(f"{row['cause']} → {row['effect']}" for row in top),
            x_concept="; ".join(dict.fromkeys(row["cause"] for row in top)),
            y_concept="; ".join(dict.fromkeys(row["effect"] for row in top)),
            x_variable="", y_variable="",
            x_jel=list(dict.fromkeys(code for row in top for code in jel_codes(row["jel_cause"]))),
            y_jel=list(dict.fromkeys(code for row in top for code in jel_codes(row["jel_effect"]))),
            unit_of_analysis="", sample_scope="", design=design, design_subtype=subtype,
            variation_source=variation, main_spec="", key_result="",
            evidence=[Evidence(quote=s, origin="ccie_snippet", page=None, verified=False) for s in snippets],
            extraction_meta=ExtractionMeta(model="external:ccie", run_id="ccie_eo4", created_at=created_at),
        )
        cards.append(card)
        # A canonical stratum uses the first x-JEL initial, then y-JEL, then flag.
        jel = card.x_jel + card.y_jel
        stratum = jel[0][0] if jel else next(iter(sorted(paper["fields"])), "unclassified")
        candidates.append({
            "ccie_paper_id": paper_id, "title": card.title, "authors": "; ".join(card.authors),
            "year": card.year, "design": card.design, "subtype": subtype,
            "n_edges": len(edges), "eo_max": edges[0]["edge_overlap"],
            "research_question": card.research_question, "stratum": stratum,
        })
    ids = [card.paper_id for card in cards]
    if len(ids) != len(set(ids)):
        raise ValueError("External paper ids collide after slug normalization")
    return cards, candidates, {
        "metadata_matches": dict(matches), "ssiv_examples": regex_examples,
        "legacy_card_counts": dict(legacy_counts), "reclassified_cards": reclassified,
        "ssiv_rule_version": SSIV_RULE_VERSION,
    }


def method_usage(papers: dict) -> list[dict]:
    denominators, numerators, graph_totals = defaultdict(set), defaultdict(set), defaultdict(set)
    for paper_id, paper in papers.items():
        period = paper["year"] // 5 * 5
        fields = [None, *(sorted(paper["fields"]) or ["unclassified"])]
        for field in fields:
            graph_totals[field, period].add(paper_id)
            if not (paper["methods"] & EMPIRICAL_METHODS):
                continue
            denominators[field, period].add(paper_id)
            if paper["all_designs"]:
                design = preferred_design(paper["all_designs"])
                numerators[design, field, period].add(paper_id)
    rows = []
    for (field, period), eligible in sorted(denominators.items(), key=lambda item: (str(item[0][0]), item[0][1])):
        for design in ("DID", "IV", "SSIV"):
            n = len(numerators[design, field, period])
            rows.append({
                "design": design, "field": field, "period": f"{period}-{period + 4}",
                "period_start": period, "period_end": period + 4,
                "n_papers": n, "n_empirical_papers": len(eligible),
                "share_of_empirical_papers": n / len(eligible),
                "n_graph_papers": len(graph_totals[field, period]),
                "source": "ccie", "n": n, "small_sample": n < 10,
                "denominator_definition": "explicit_empirical_methods_only",
            })
    return rows


def card_arrow_schema(model=DesignCard) -> pa.Schema:
    """Derive Arrow storage types from the sole domain Schema, including empty lists."""
    schema = model.model_json_schema()

    def convert(node: dict) -> pa.DataType:
        if "$ref" in node:
            return convert(schema["$defs"][node["$ref"].rsplit("/", 1)[-1]])
        if "anyOf" in node:
            return convert(next(branch for branch in node["anyOf"] if branch.get("type") != "null"))
        kind = node.get("type")
        if kind == "array":
            return pa.list_(convert(node["items"]))
        if kind == "object":
            return pa.struct([pa.field(name, convert(value)) for name, value in node["properties"].items()])
        return {"string": pa.string(), "integer": pa.int64(), "number": pa.float64(), "boolean": pa.bool_()}[kind]

    return pa.schema([pa.field(name, convert(node)) for name, node in schema["properties"].items()])


def write_parquet_if_missing(path: Path, table: pa.Table, *, replace: bool = False, backup_dir: Path | None = None) -> None:
    if path.exists() and not replace:
        return
    if backup_dir is not None:
        backup_file(path, backup_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_suffix(".parquet.part")
    try:
        pq.write_table(table, pending, compression="zstd")
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


def write_generated_text(path: Path, contents: str, *, backup_dir: Path) -> None:
    if path.exists() and path.read_text(encoding="utf-8") == contents:
        return
    backup_file(path, backup_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_suffix(path.suffix + ".part")
    try:
        pending.write_text(contents, encoding="utf-8")
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


def report_text(audit: dict, dictionary: dict, *, local: bool, root: Path) -> str:
    """Keep all CCIE row-level examples in the ignored, local review report."""
    lines = [
        "# T01 CCIE 导入与 S3 候选", "", "## Done", "",
        "- 下载固定上游版本的 4 个 Parquet，仅读取数据，不执行上游脚本；已存在文件跳过。",
        "- 先生成完整数据字典，再按实际列名、EO≥4 和方法筛选构建并校验轻量设计卡。",
        "- 生成方法使用基率、领域分层候选、空 papers 清单与 8 组待人工核对的 S2 种子。",
        "- 长任务按产物续跑，支持 --limit / --dry-run；有限运行产物使用 _limitN 后缀。规则版本改变时备份并重建派生卡片/基率；草稿和 PDF 状态改变时重新合并清单、过滤候选，不重复下载原始数据。",
        "", "## Stats", "", f"上游提交：`{UPSTREAM_REVISION}`。真实 LLM 调用、token 和费用均为 0。",
        "", f"图谱行数：{audit['graph_rows']}；论文数：{audit['n_graph_papers']}；EO≥4 的目标方法边：{audit['eligible_rows']}。",
        "", f"卡片数量：`{json.dumps(audit['card_counts'], ensure_ascii=False)}`；候选数量：`{json.dumps(audit['candidate_counts'], ensure_ascii=False)}`。",
        "", f"metadata 对应情况：`{json.dumps(audit['metadata_matches'], ensure_ascii=False)}`。",
        "", f"方法基率行数：{audit['n_method_rates']}；基率使用所有 EO 的方法分类，EO≥4 仅用于轻量卡。",
        "", "验证记录：`" + json.dumps(audit.get("validation", {"status": "待复核"}), ensure_ascii=False) + "`。",
        "", "### 年份分布", "", "| Design | 年份 | 卡片数 |", "|---|---:|---:|",
    ]
    for design, distribution in sorted(audit["year_distribution"].items()):
        lines.extend(f"| {design} | {year} | {count} |" for year, count in sorted(distribution.items(), key=lambda pair: int(pair[0])))
    lines += ["", "### 领域分布（原始 is_* 标志，可多标签）", "", "| Design | 领域 | 卡片数 |", "|---|---|---:|"]
    for design, distribution in sorted(audit["field_distribution"].items()):
        lines.extend(f"| {design} | {field} | {count} |" for field, count in sorted(distribution.items()))
    lines += [
        "", "## Samples", "",
        "完整本地报告：`reports/T01_ccie_local.md`（含所有列的数据字典、seed=42 的 10 张完整卡、20 条 SSIV 命中）。",
        "原始下载、该本地报告与候选 CSV 保留在 .gitignore；完整 CCIE 轻量设计卡和方法使用基率按 PLAN §1.5(d) 随仓库发布，有限运行产物仍保留本地。",
    ]
    manifest = audit.get("draft_merge", {})
    lines += [
        "", "### 草稿合并与 PDF 可用性", "",
        f"草稿共 {manifest.get('draft_rows', 0)} 行；PDF 存在的条目 {len(manifest.get('available_paper_ids', []))} 篇；papers_v1.csv 当前 {manifest.get('papers_rows')} 行。",
        "原有人工行和非空字段保留。只有 pdf_path 指向实际文件的草稿行才合并；priority/motifs/subtype/batch/revisited_by/where_to_find 以 draft_metadata JSON 写入 notes，revisited_by 另保留独立列。",
        "--limit 运行仅生成有限 CCIE 产物，不把部分草稿写入正式 papers_v1.csv；完整运行每次重新检查 PDF。",
        "", "草稿来源指纹：`" + json.dumps(audit.get("draft_sources", {}), ensure_ascii=False, sort_keys=True) + "`。",
        "", "#### 缺失 PDF", "", "| 草稿 | paper_id | 标题 | pdf_path |", "|---|---|---|---|",
    ]
    for item in manifest.get("missing_pdfs", []):
        cells = [str(item.get(name, "")).replace("|", "&#124;").replace("\n", " ") for name in ("source", "paper_id", "title", "pdf_path")]
        lines.append("| " + " | ".join(cells) + " |")
    if not manifest.get("missing_pdfs"):
        status = "有限运行不检查" if manifest.get("limited_run") else "无缺失 PDF"
        lines.append(f"| — | — | {status} | — |")
    if manifest.get("conflicts"):
        lines += ["", "现有人工字段与草稿的差异（保留人工值）：", "```json", json.dumps(manifest["conflicts"], ensure_ascii=False, indent=2), "```"]
    lines += [
        "", "### S3 标题排除", "",
        f"在分层抽样前，对全部 S3 草稿做标题模糊匹配，共排除 {len(audit.get('excluded_draft_titles', []))} 条 CCIE 卡片。与 PDF 是否存在无关。",
        f"标题统一 Unicode/大小写/标点，使用 token_set_ratio ≥ {TITLE_MATCH_THRESHOLD}，且较短/较长规范化标题长度比至少 0.75，避免短通用标题的子集误匹配；不按年份截断，兼容工作论文与发表版本年份不同。",
        "排除后再填充 DID/IV/SSIV 的领域配额；完整逐条命中与分数见本地完整报告。",
    ]
    if local:
        lines += ["", "```json", json.dumps(audit.get("excluded_draft_titles", []), ensure_ascii=False, indent=2), "```"]
    if local:
        lines += ["", "### 数据字典（缺失率为 Arrow null / 总行数；空字符串不冒充 null）", ""]
        for filename, data in dictionary.items():
            lines += [f"#### {filename}（{data['rows']} 行）", "", "| 列 | dtype | 缺失率 | 三个不同的非空示例（不足三个时全部列出） |", "|---|---|---:|---|"]
            for name, column in data["columns"].items():
                examples = json.dumps(column["examples"], ensure_ascii=False, default=str).replace("|", "&#124;").replace("\n", " ")
                lines.append(f"| {name} | {column['dtype']} | {column['missing_ratio']:.6%} | {examples} |")
        lines += ["", "### 随机卡片（seed=42）", "", "```json", json.dumps(audit["sample_cards"], ensure_ascii=False, indent=2), "```"]
        lines += ["", "### SSIV 正则命中（按外部 paper_id 排序取 20 条）", "", "```json", json.dumps(audit["ssiv_examples"][:20], ensure_ascii=False, indent=2), "```"]
    lines += [
        "", "## Failures", "",
        f"无效年份行：{audit['invalid_year_rows']}；目标方法但缺标题行：{audit['missing_title_rows']}；重复合格边：{audit['duplicate_eligible_edges']}。",
        "下载器对网络异常最多重试两次；损坏/非 Parquet 响应报错并清理临时文件。未执行任何外部脚本。",
        "", "## Deviations", "", "### 实际字段映射（不推断缺失内容）", "",
        "| PLAN 含义 | 实际字段及处理 |", "|---|---|",
        "| 方法 | graph.causal_inference_method，实际为小写 did / iv / event study；最后一种并入 DID |",
        "| 置信度 | graph.edge_overlap；保留 ≥4 的边，不使用 is_method_causal_inference 代替 EO |",
        "| x/y 与 JEL | cause/effect、jel_cause/jel_effect；按 EO 降序、cause/effect 字典序取前三条唯一边 |",
        "| 年份 | graph.year；metadata.year_of_release 用于 ID 对应校验；必须为正整数年份 |",
        "| paper_id | graph 的 wNNNN / DPNNNN 与 metadata 的 NNNN_nber / DPNNNN_cepr 不同；转换后还要求标题和年份一致，失败才尝试唯一标题+年份对应；歧义不填作者 |",
        "| 领域 | graph 中 boolean 型 is_*，保留多标签；无标签为 unclassified；field=null 为全领域汇总 |",
        "| SSIV | 只在 sources_of_exogenous_variation 与存在时的 causal_identification 执行下述改进规则，不对标题补猜 |",
        "| 缺失字段 | 当前三个图谱分片均无 causal_identification / claim_snippets；证据为空，未构造引文和页码 |",
        "| provenance | extraction_meta.model=external:ccie、run_id=ccie_eo4、created_at=导入 UTC 时间 |",
        "| 未提供的设计内容 | venue、具体变量、样本、main_spec、key_result 留空；RQ 是前三条 cause→effect 的明确拼接，不声称来自全文 |",
        "", "同篇论文多种目标方法时，单卡按 SSIV > IV > DID 选择；字段来源保留在本地审计。",
        "", "### SSIV 关键词与规则改动", "",
        f"规则版本：`{SSIV_RULE_VERSION}`。参考 [Goldsmith-Pinkham, Tracking the Credibility Revolution across Fields, arXiv v2, §2.2/§2.3 与 Table 3]({SSIV_REFERENCE})。",
        "该文把 Bartik/shift-share 提及与一般 IV 提及分开统计；Table 3 展示关键词的大小写、词形和通配处理，并没有给出可直接移植的完整 SSIV 正则。",
        "本文工程扩展：Bartik、shift-share/shift share/shiftshare 和 SSIV 作为明确方法词；统一 Unicode 连字符、软连字符和空白，增加单词边界。",
        "原来宽泛的 industry mix/composition/shares、share-weighted、immigration/enclave 线索只在上游 IV 分类中使用；exposure design 还必须出现 share 与 shock/growth 组成线索。裸露的 enclave/exposure design 不再把 DID 自动改为 SSIV。",
        "一般 IV/2SLS/排他性词不会单独触发 SSIV。上下文条件、缩写和 Unicode 处理是本项目补充，不是声称作者原样使用了这些规则。关键词命中仍只是待核对分类。",
        "", f"原规则卡片分布：`{json.dumps(audit.get('legacy_card_counts', {}), ensure_ascii=False)}`；新分布：`{json.dumps(audit['card_counts'], ensure_ascii=False)}`；改变设计标签 {len(audit.get('reclassified_cards', []))} 篇。",
        "命中依据分布：`" + json.dumps(dict(Counter(row.get("match_family", "legacy") for row in audit.get("ssiv_examples", []))), ensure_ascii=False) + "`；逐条标签变化见本地完整报告。",
        "", "候选按设计分别最多 120/80/60。以首个 x-JEL 首字母为领域层，缺失时用首个 y-JEL，再用领域标志；名额足够时每个领域至少一篇，其余用比例最大余数法分配。层内优先 EO、再按 n_edges 和 ID 排序，最终 CSV 仍按 EO 降序。",
        "", "### 基率分母限制", "",
        "源文件没有独立的实证论文标志。这里的 share_of_empirical_papers 仅针对显式归类到以下实证方法的图谱论文，denominator_definition=explicit_empirical_methods_only：",
        ", ".join(sorted(EMPIRICAL_METHODS)) + "。",
        "排除 theoretical/non-empirical、simulation、do not know 和 other；不把这些含糊类别猜作实证论文。分子、分母均按论文去重，且不受 EO 筛选影响；无法覆盖无图谱边的论文。n 是该 design 的论文数，n<10 标记 small_sample。",
        "", f"可识别实证方法的全领域论文数：{audit['n_explicit_empirical_papers']}；其余图谱论文数：{audit['n_excluded_denominator_papers']}。",
        "", "## Open questions", "",
        "1. 已决：审查方与用户认可上述保守基率分母口径。该值仍不能扩展解释为所有实证论文的无偏基率。",
        "2. 已决：S2 第 7 组 design=IV，notes=类 shift-share；verified_by_user 不因本次设计标签决定而自动改为 true。",
        "3. SSIV 只是改进关键词规则的候选分类；本地报告的 20 条命中供人工检查，不能据此确认识别有效。",
        "4. 缺失 PDF 的草稿暂不加入正式抽取清单，放入对应文件后重跑 ccie 即可合并；不自动下载论文。",
        "", "## How to verify", "", "```powershell",
        "# 在此项目根目录执行",
        "& '.\\.venv\\Scripts\\python.exe' -m p2c ccie --dry-run",
        "& '.\\.venv\\Scripts\\python.exe' -m p2c ccie",
        "& '.\\.venv\\Scripts\\python.exe' -m pytest -q", "```", "",
        f"导入记录：`{Path(audit['audit_path']).relative_to(root).as_posix()}`；原始下载清单：`data/raw/ccie/sources.json`。",
        "PLAN SHA-256：`" + audit["plan_sha256"] + "`；未修改 PLAN、taxonomy 或审查方文档。",
        "数据源：[CCIE 固定版本](https://github.com/prashgarg/CausalClaimsInEconomics/tree/" + UPSTREAM_REVISION + ")。",
    ]
    if local:
        lines += ["", "### 改变标签的卡片", "", "```json", json.dumps(audit.get("reclassified_cards", []), ensure_ascii=False, indent=2), "```"]
    return "\n".join(lines) + "\n"


def run_import(config: AppConfig, *, limit: int | None = None, dry_run: bool = False, inspect_only: bool = False) -> dict:
    if limit is not None and limit < 0:
        raise ValueError("limit must be nonnegative")
    paths = config.paths
    suffix = "" if limit is None else f"_limit{limit}"
    card_path = paths.kb / f"cards_design_ccie{suffix}.parquet"
    rate_path = paths.kb / f"base_rates_method{suffix}.parquet"
    candidate_path = paths.manifest / f"candidates_s3{suffix}.csv"
    pool_path = paths.raw_ccie / f"candidate_pool{suffix}.parquet"
    audit_path = paths.raw_ccie / f"import_audit{suffix}.json"
    dictionary_path = paths.raw_ccie / "data_dictionary.json"
    report_path = paths.reports / f"T01_ccie{suffix}.md"
    local_report_path = paths.reports / f"T01_ccie_local{suffix}.md"
    output_paths = [card_path, rate_path, candidate_path, report_path, local_report_path, audit_path, pool_path]
    root = paths.taxonomy.parent.parent.resolve()
    backups = paths.raw_ccie / "previous_runs"
    preview = {"dry_run": dry_run, "limit": limit, "outputs": [str(p) for p in output_paths], "source_revision": UPSTREAM_REVISION}
    if dry_run:
        preview["downloads"] = [str(p) for p in download_sources(paths.raw_ccie, dry_run=True)]
        if not inspect_only and limit is None:
            preview["draft_merge"] = merge_draft_manifests(paths.manifest, root=root, dry_run=True)
        return preview
    old_audit = json.loads(audit_path.read_text(encoding="utf-8")) if audit_path.exists() else {}
    core_ready = (
        old_audit.get("ssiv_rule_version") == SSIV_RULE_VERSION
        and old_audit.get("source_revision") == UPSTREAM_REVISION
        and all(p.exists() for p in [card_path, rate_path, pool_path, dictionary_path])
    )
    outputs_existed = all(p.exists() for p in output_paths)
    if not core_ready or inspect_only:
        source_paths = download_sources(paths.raw_ccie)
        dictionary = (
            json.loads(dictionary_path.read_text(encoding="utf-8")) if dictionary_path.exists()
            else write_dictionary(source_paths, dictionary_path)
        )
    else:
        dictionary = json.loads(dictionary_path.read_text(encoding="utf-8"))
    if inspect_only:
        return preview | {"dictionary": str(dictionary_path)}
    initialize_manifests(paths.manifest)
    if limit is None:
        manifest = merge_draft_manifests(paths.manifest, root=root)
        # Availability is checked every run; do not persist transient "just added" flags.
        manifest = {key: value for key, value in manifest.items() if key not in {"added_paper_ids", "manifest_changed"}}
    else:
        manifest = {"limited_run": True, "draft_rows": 0, "missing_pdfs": [], "papers_rows": None}
    if not core_ready:
        papers, audit = collect_papers(source_paths[1:])
        if limit is not None:
            papers = dict(sorted(papers.items())[:limit])
        cards, candidate_rows, card_audit = build_cards(papers, source_paths[0])
        rates = method_usage(papers)
        write_parquet_if_missing(card_path, pa.Table.from_pylist([c.model_dump(mode="json") for c in cards], schema=card_arrow_schema()), replace=True, backup_dir=backups)
        rate_schema = pa.schema([
            ("design", pa.string()), ("field", pa.string()), ("period", pa.string()),
            ("period_start", pa.int64()), ("period_end", pa.int64()),
            ("n_papers", pa.int64()), ("n_empirical_papers", pa.int64()),
            ("share_of_empirical_papers", pa.float64()), ("n_graph_papers", pa.int64()),
            ("source", pa.string()), ("n", pa.int64()), ("small_sample", pa.bool_()),
            ("denominator_definition", pa.string()),
        ])
        write_parquet_if_missing(rate_path, pa.Table.from_pylist(rates, schema=rate_schema), replace=True, backup_dir=backups)
        pool_schema = pa.schema([(name, pa.int64() if name in {"year", "n_edges", "eo_max"} else pa.string()) for name in [*CANDIDATE_COLUMNS, "stratum"]])
        write_parquet_if_missing(pool_path, pa.Table.from_pylist(candidate_rows, schema=pool_schema), replace=True, backup_dir=backups)
        years, fields = defaultdict(Counter), defaultdict(Counter)
        for card in cards:
            years[card.design][str(card.year)] += 1
            for field in sorted(papers[card.ccie_paper_id]["fields"]) or ["unclassified"]:
                fields[card.design][field] += 1
        n_empirical = sum(bool(paper["methods"] & EMPIRICAL_METHODS) for paper in papers.values())
        audit.update(card_audit)
        audit.update({
            "source_revision": UPSTREAM_REVISION, "limit": limit,
            "n_graph_papers": len(papers), "card_counts": dict(Counter(c.design for c in cards)),
            "n_method_rates": len(rates), "year_distribution": dict(years), "field_distribution": dict(fields),
            "n_explicit_empirical_papers": n_empirical, "n_excluded_denominator_papers": len(papers) - n_empirical,
            "plan_sha256": hashlib.sha256((root / "docs/PLAN_v1.md").read_bytes()).hexdigest(),
            "audit_path": str(audit_path),
        })
    else:
        audit = dict(old_audit)
    stored_table = pq.read_table(card_path)
    cards = [DesignCard.model_validate(row | {"jel_source": "ccie"}) for row in stored_table.to_pylist()]
    upgraded = pa.Table.from_pylist([card.model_dump(mode="json") for card in cards], schema=card_arrow_schema())
    if not stored_table.equals(upgraded):
        write_parquet_if_missing(card_path, upgraded, replace=True, backup_dir=backups)
    candidate_rows = pq.read_table(pool_path).to_pylist()
    drafts, draft_sources = read_drafts(paths.manifest)
    eligible, excluded = exclude_s3_draft_titles(candidate_rows, drafts)
    candidates = select_candidates(eligible)
    replace_csv_if_changed(candidate_path, CANDIDATE_COLUMNS, [
        {name: str(row[name]) for name in CANDIDATE_COLUMNS} for row in candidates
    ], backup_dir=backups)
    audit.update({
        "audit_path": str(audit_path),
        "draft_merge": manifest, "draft_sources": draft_sources,
        "candidate_counts": dict(Counter(row["design"] for row in candidates)),
        "excluded_draft_titles": excluded, "title_match_threshold": TITLE_MATCH_THRESHOLD,
        "sample_cards": [card.model_dump(mode="json") for card in random.Random(42).sample(cards, min(10, len(cards)))],
    })
    paths.reports.mkdir(parents=True, exist_ok=True)
    for target, local in [(report_path, False), (local_report_path, True)]:
        write_generated_text(target, report_text(audit, dictionary, local=local, root=root), backup_dir=backups)
    write_generated_text(audit_path, json.dumps(audit, ensure_ascii=False, indent=2) + "\n", backup_dir=backups)
    return preview | {
        "resumed": bool(core_ready and outputs_existed and old_audit == audit),
        "card_counts": audit["card_counts"], "candidate_counts": audit["candidate_counts"],
        "papers_rows": manifest["papers_rows"], "missing_pdfs": len(manifest["missing_pdfs"]),
        "excluded_draft_matches": len(excluded),
    }

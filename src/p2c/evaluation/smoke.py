"""One synthetic query per installed runtime; never score unreviewed cases."""

from p2c.evaluation.cases import write_json
from p2c.evaluation.runtime import run_skill

IDEA=("我计划用地区—年份面板研究分批实施的职业培训补贴对企业就业人数的影响。"
      "政策采用年份因地区而异，样本为2010—2020年，拟用地区和年份双向固定效应。"
      "我担心地区原有就业趋势、提前反应和处理效应异质性，需要审查设计并形成威胁台账。"
      "已有就业、补贴采用年份、地区人口和产业结构数据；平行趋势尚未检验。")


def run_smoke(config,*,runtime="both",limit=None,dry_run=False):
    if runtime not in {"both","claude","codex"}:raise ValueError("runtime must be both, claude or codex")
    if limit is not None and limit<0:raise ValueError("limit must be nonnegative")
    targets=["codex","claude"] if runtime=="both" else [runtime]
    if limit is not None:targets=targets[:limit]
    if dry_run:return {"dry_run":True,"runtimes":targets,"idea_text":IDEA,"formal_evaluation":False}
    outcomes=[]
    for target in targets:
        result=run_skill(config,runtime=target,idea_text=IDEA,run_id="synthetic_did_v1")
        # Raw ledgers may contain local-only CCIE data, so keep full output in cache.
        write_json(config.paths.llm_cache.parent/"T06_smoke"/(target+".json"),result)
        summary={k:v for k,v in result.items() if k not in {"ledger_markdown","result"}}
        write_json(config.paths.reports/("T06_smoke_"+target+".json"),summary)
        outcomes.append(summary)
    return {"dry_run":False,"formal_evaluation":False,"outcomes":outcomes}

"""Formal evaluation is locked until cases and aliases are reviewed."""
import argparse
import json
import sys
from pathlib import Path
from p2c.config import load_config
from p2c.evaluation.runner import run_eval

if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode",choices=["retrieval","e2e"],default="retrieval")
    parser.add_argument("--runtime",choices=["claude","codex"])
    parser.add_argument("--phase",choices=["baseline","repaired","expanded","incremental"],default="repaired",help="expanded freezes T07 automatic queries; incremental freezes T10 queries; baseline reproduces the legacy parser.")
    parser.add_argument("--cases-path",type=Path)
    parser.add_argument("--limit",type=int)
    parser.add_argument("--dry-run",action="store_true")
    args=parser.parse_args()
    try:result=run_eval(load_config(),**vars(args))
    except ValueError as exc:parser.error(str(exc))
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if any(r["status"]!="completed" for r in result.get("results",[])):sys.exit(1)

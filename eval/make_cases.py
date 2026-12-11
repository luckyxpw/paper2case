"""Generate review-only retrospective drafts: python eval/make_cases.py."""
import argparse
import json
import sys
from p2c.config import load_config
from p2c.evaluation.cases import make_cases

if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit",type=int)
    parser.add_argument("--dry-run",action="store_true")
    args=parser.parse_args()
    print(json.dumps(make_cases(load_config(),**vars(args)),ensure_ascii=False,indent=2))

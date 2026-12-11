"""Generate T16 metadata candidates; never download candidate PDFs or run models."""

import argparse
import json
from p2c.config import load_config
from p2c.ingest.china_candidate_pipeline import run

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--limit',type=int,help='Maximum new HTTP requests; limited runs cache metadata without publishing the draft')
parser.add_argument('--dry-run',action='store_true',help='Show the request plan without network access or file writes')
args=parser.parse_args()
print(json.dumps(run(load_config(),limit=args.limit,dry_run=args.dry_run),ensure_ascii=False,indent=2),flush=True)

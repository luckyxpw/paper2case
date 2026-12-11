"""Retrieval changes must invalidate end-to-end model caches too."""

import hashlib
import json
from p2c.config import project_root


def retrieval_fingerprint():
    root=project_root()/"src/p2c/retrieval"
    digest=hashlib.sha256()
    for path in sorted(root.glob("*.py")):
        if path.name in {"demo.py","report.py"}:continue
        digest.update(path.name.encode("utf-8"));digest.update(path.read_bytes())
    return digest.hexdigest()


def case_fingerprints(context, cases):
    return {case['case_id']:hashlib.sha256(json.dumps({'context':context,'case':case},sort_keys=True).encode()).hexdigest()
            for case in cases}


def result_fingerprint(context, cases):
    return hashlib.sha256(json.dumps({'context':context,'cases':cases},sort_keys=True).encode()).hexdigest()

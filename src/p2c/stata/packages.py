"""Verified author/SSC installation sources; GitHub revisions are pinned."""

import concurrent.futures
import hashlib
import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import urlopen


def _download(url: str, path: Path) -> bytes:
    if path.exists():
        return path.read_bytes()
    for attempt in range(3):
        try:
            with urlopen(url, timeout=30) as response:
                data = response.read()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            return data
        except OSError:
            if attempt == 2:
                raise
            time.sleep(attempt+1)


def prepare_sources(directory: Path, *, limit: int | None = None, dry_run: bool = False, packages: list[str] | None = None) -> list[dict]:
    """Cache author/SSC files for local net install; no arbitrary repository code."""
    if limit is not None and limit < 0:
        raise ValueError("limit must be nonnegative")
    selected = list(SOURCES.items())[:limit]
    if packages is not None:
        if set(packages)-set(SOURCES):
            raise ValueError("Unknown package")
        selected = [(name, source) for name, source in selected if name in packages]
    if dry_run:
        return [{"package": name, **source} for name, source in selected]
    records = []
    for name, source in selected:
        target = directory / name
        if source["method"] == "copy":
            files = [name+".ado", name+".sthlp"]
        else:
            raw = _download(source["url"]+"/"+name+".pkg", target / "upstream.pkg")
            text = raw.decode("utf-8", errors="replace")
            # Examples/test data are not required to execute installed commands.
            files = [line.split()[1] for line in text.splitlines()
                     if re.match(r"^[fF]\s+\S+\s*$", line)
                     and Path(line.split()[1]).suffix.lower() in {".ado", ".mata", ".mlib", ".sthlp", ".hlp", ".plugin", ".dll"}]
        if not files:
            raise ValueError(f"No runtime files in package {name}")

        def fetch(relative):
            destination = target / Path(relative).name
            url = urljoin(source["url"]+"/", relative)
            data = _download(url, destination)
            return {"file": destination.name, "url": url, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}

        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            entries = list(pool.map(fetch, files))
        (target / (name+".pkg")).write_text("v 3\nd Paper2Case cached upstream runtime files\n"+"".join("f "+entry["file"]+"\n" for entry in entries), encoding="utf-8")
        (target / "stata.toc").write_text(f'v 3\np {name} Verified upstream runtime files\n', encoding="utf-8")
        record = {"package": name, **source, "files": entries}
        (target / "provenance.json").write_text(json.dumps(record, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        records.append(record)
        print(f"Stata package source ready: {name} ({len(entries)} files)", flush=True)
    return records


def setup_commands(plus_dir: Path, sources_dir: Path, *, limit: int | None = None) -> str:
    lines = []
    for name in list(SOURCES)[:limit]:
        check = "findfile lmoremata.mlib" if name == "moremata" else "which "+("mvnormalden" if name == "mvtnorm" else name)
        lines += ["capture "+check, "if _rc {", f'    display "P2C_INSTALL {name}"',
                  f'    net install {name}, from("{(sources_dir/name).as_posix()}")', "}", check]
    return "\n".join(lines)


def setup_packages(config, *, limit: int | None = None, dry_run: bool = False) -> dict:
    from p2c.stata.render import render_do
    from p2c.stata.runner import run_do

    if limit is not None and limit < 0:
        raise ValueError("limit must be nonnegative")
    root = config.paths.taxonomy.parent.parent
    plus, sources = root / "cache/stata/ado/plus", root / "cache/stata/sources"
    selected = list(SOURCES)[:limit]
    if dry_run or not selected:
        return {"status": "dry_run" if dry_run else "skipped", "packages": selected, "ado_dir": str(plus)}
    plus.mkdir(parents=True, exist_ok=True)
    work = root / "cache/stata/setup_runtime"
    work.mkdir(parents=True, exist_ok=True)
    probe = work / "package_probe.do"
    lines = ["version 17", "set more off", f'sysdir set PLUS "{plus.as_posix()}"']
    for name in selected:
        filename = "mvnormalden.ado" if name == "mvtnorm" else name+".ado"
        lines += [f"capture findfile {filename}", "local rc = _rc", 'local found ""',
                  'if `rc\'==0 local found `"`r(fn)\'"\'', f'display "P2C_CHECK {name} `rc\'|`found\'"']
    probe.write_text("\n".join(lines)+"\n", encoding="utf-8")
    check = run_do(probe, exe=config.stata.exe, timeout=60)
    if check["status"] != "passed":
        return check
    found = {}
    for match in re.finditer(r"(?m)^P2C_CHECK (\w+) (\d+)\|([^\r\n]*)", probe.with_suffix(".log").read_text(encoding="utf-8", errors="replace")):
        if match.group(2) == "0":
            found[match.group(1)] = match.group(3).strip()
    missing = [name for name in selected if name not in found]
    prepare_sources(sources, packages=missing)
    path = render_do("00_setup", {"params": {"package_limit": limit}}, work)
    result = run_do(path, exe=config.stata.exe, timeout=config.stata.timeout_seconds)
    versions = []
    for name in selected:
        file = "mvnormalden.ado" if name == "mvtnorm" else name+".ado"
        candidate = Path(found[name]) if name in found else plus / file[0] / file
        headers = []
        if candidate.exists():
            headers = [line.strip() for line in candidate.read_text(encoding="utf-8", errors="replace").splitlines()[:50] if line.strip().startswith("*!")]
        versions.append({"package": name, "source": SOURCES[name], "file": str(candidate), "version_headers": headers,
                         "sha256": hashlib.sha256(candidate.read_bytes()).hexdigest() if candidate.exists() else None})
    result.update({"missing_before": missing, "installed_count": len(missing) if result["status"] == "passed" else None, "packages": versions})
    (work / "setup_result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    return result

SOURCES = {'ftools': {'method': 'net',
            'url': 'https://raw.githubusercontent.com/sergiocorreia/ftools/7b3663e49ea5c5b81638c55be29edf416e68e8b7/src',
            'revision': '7b3663e49ea5c5b81638c55be29edf416e68e8b7'},
 'reghdfe': {'method': 'net',
             'url': 'https://raw.githubusercontent.com/sergiocorreia/reghdfe/c1a7f8a5f166ba09745f25718cbc64951bf1f980/src',
             'revision': 'c1a7f8a5f166ba09745f25718cbc64951bf1f980'},
 'ranktest': {'method': 'net',
              'url': 'http://fmwww.bc.edu/repec/bocode/r',
              'revision': 'SSC snapshot; record installed ado version'},
 'ivreg2': {'method': 'net',
            'url': 'http://fmwww.bc.edu/repec/bocode/i',
            'revision': 'SSC snapshot; record installed ado version'},
 'avar': {'method': 'net',
          'url': 'http://fmwww.bc.edu/repec/bocode/a',
          'revision': 'SSC snapshot; record installed ado version'},
 'drdid': {'method': 'net',
           'url': 'https://raw.githubusercontent.com/friosavila/csdid_drdid/e368c107bbb805c6f057dcf7acba1cf21699a5f1/code',
           'revision': 'e368c107bbb805c6f057dcf7acba1cf21699a5f1'},
 'csdid': {'method': 'net',
           'url': 'https://raw.githubusercontent.com/friosavila/csdid_drdid/e368c107bbb805c6f057dcf7acba1cf21699a5f1/code',
           'revision': 'e368c107bbb805c6f057dcf7acba1cf21699a5f1'},
 'did_imputation': {'method': 'copy',
                    'url': 'https://raw.githubusercontent.com/borusyak/did_imputation/767c8d6670a751170910d419bbafd323df92ef08',
                    'revision': '767c8d6670a751170910d419bbafd323df92ef08'},
 'bacondecomp': {'method': 'net',
                 'url': 'http://fmwww.bc.edu/repec/bocode/b',
                 'revision': 'SSC snapshot; record installed ado version'},
 'honestdid': {'method': 'net',
               'url': 'https://raw.githubusercontent.com/mcaceresb/stata-honestdid/f56934c399d357fac9f3036fc15ce3adf8968597',
               'revision': 'f56934c399d357fac9f3036fc15ce3adf8968597'},
 'boottest': {'method': 'net',
              'url': 'https://raw.githubusercontent.com/droodman/boottest/13182315c896438ced53d84a9b9be8f8a854a0e6',
              'revision': '13182315c896438ced53d84a9b9be8f8a854a0e6'},
 'ivreghdfe': {'method': 'net',
               'url': 'https://raw.githubusercontent.com/sergiocorreia/ivreghdfe/bfb5577a6dbdfb029ab4ab6a7e93f7257a827b42/src',
               'revision': 'bfb5577a6dbdfb029ab4ab6a7e93f7257a827b42'},
 'weakivtest': {'method': 'net',
                'url': 'http://fmwww.bc.edu/repec/bocode/w',
                'revision': 'SSC snapshot; record installed ado version'},
 'weakiv': {'method': 'net',
            'url': 'http://fmwww.bc.edu/repec/bocode/w',
            'revision': 'SSC snapshot; record installed ado version'},
 'mvtnorm': {'method': 'net',
             'url': 'http://fmwww.bc.edu/repec/bocode/m',
             'revision': 'SSC snapshot; record installed ado version'},
 'plausexog': {'method': 'net',
               'url': 'http://fmwww.bc.edu/repec/bocode/p',
               'revision': 'SSC snapshot; record installed ado version'},
 'bartik_weight': {'method': 'copy',
                   'url': 'https://raw.githubusercontent.com/paulgp/bartik-weight/722ceb85484d6a2bf77985edf2403515eacd1770/code',
                   'revision': '722ceb85484d6a2bf77985edf2403515eacd1770'},
 'ssaggregate': {'method': 'copy',
                 'url': 'https://raw.githubusercontent.com/borusyak/shift-share/802724b4d7e2b16645fd3d0d45dd54d8491de349',
                 'revision': '802724b4d7e2b16645fd3d0d45dd54d8491de349'},
 'eventstudyinteract': {'method': 'net',
                        'url': 'http://fmwww.bc.edu/repec/bocode/e',
                        'revision': 'SSC snapshot; record installed ado version'},
 'ppmlhdfe': {'method': 'net',
              'url': 'https://raw.githubusercontent.com/sergiocorreia/ppmlhdfe/b85665d8f674e93c1e07446a9a2b29be7f797910/src',
              'revision': 'b85665d8f674e93c1e07446a9a2b29be7f797910'},
 'hdfe': {'method': 'net',
          'url': 'http://fmwww.bc.edu/repec/bocode/h',
          'revision': 'SSC snapshot; record installed ado version'},
 'acreg': {'method': 'net',
           'url': 'http://fmwww.bc.edu/repec/bocode/a',
           'revision': 'SSC snapshot; record installed ado version'},
 'estout': {'method': 'net',
            'url': 'https://raw.githubusercontent.com/benjann/estout/80cbefd8471650096ca7b5a67484fa2b845dce7a',
            'revision': '80cbefd8471650096ca7b5a67484fa2b845dce7a'}}

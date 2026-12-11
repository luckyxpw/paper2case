"""Thin native batch runner; source/data paths are never shell-evaluated."""

import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path


def common_stata_paths() -> list[Path]:
    candidates = []
    if os.name == "nt":
        from ctypes import windll
        mask=windll.kernel32.GetLogicalDrives()
        drives=[Path(chr(65+i)+":/") for i in range(26) if mask&(1<<i)
                and windll.kernel32.GetDriveTypeW(chr(65+i)+":/")==3]
        program_files=os.environ.get("ProgramFiles")
        for version in (19, 18, 17):
            for name in ("StataMP-64.exe", "StataSE-64.exe", "Stata-64.exe"):
                candidates += [drive/f"stata{version}"/name for drive in drives]
                if program_files:candidates.append(Path(program_files)/f"Stata{version}"/name)
    else:
        candidates += [Path("/Applications/Stata/StataMP.app/Contents/MacOS/stata-mp"), Path("/usr/local/stata/stata-mp")]
    return candidates


def find_stata(exe: Path | None = None) -> tuple[Path, str]:
    if exe is not None:
        path = exe.expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError(f"Configured Stata executable not found: {path}")
        return path, "config"
    for path in common_stata_paths():
        if path.is_file():
            return path.resolve(), "common_directory"
    for name in ("stata-mp", "StataMP-64", "stata-se", "stata"):
        found = shutil.which(name)
        if found:
            return Path(found).resolve(), "PATH"
    raise FileNotFoundError("Stata not found; configure stata.exe")


def parse_log(text: str) -> dict:
    lines = text.splitlines()
    errors = [{"line": i+1, "code": int(match.group(1)), "context": lines[max(0,i-2):i+1]}
              for i,line in enumerate(lines) if (match := re.fullmatch(r"\s*r\((\d+)\);\s*", line)) and int(match.group(1))]
    # Do not publish the license banner in diagnostics.
    safe = [line for line in lines if not re.search(r"Serial number:|Licensed to:|Stata license:", line, re.I)]
    version = re.search(r"(?m)^P2C_STATA_VERSION\s+([\d.]+)", text)
    return {"errors": errors, "log_tail": safe[-50:], "version": version.group(1) if version else None}


def run_do(do_path: Path, *, exe: Path | None = None, timeout: float = 600,
           limit: int | None = None, dry_run: bool = False) -> dict:
    if timeout <= 0 or (limit is not None and limit < 0):
        raise ValueError("timeout must be positive and limit nonnegative")
    path = do_path.resolve()
    if not path.is_file():
        raise FileNotFoundError(path)
    if limit == 0:
        return {"status": "skipped", "do_path": str(path)}
    binary, source = find_stata(exe)
    command = [str(binary), "/e" if os.name == "nt" else "-b", "do", str(path)]
    result = {"do_path": str(path), "executable": str(binary), "source": source,
              "command": command, "cwd": str(path.parent), "log_path": str(path.with_suffix(".log"))}
    if dry_run:
        return result | {"status": "dry_run"}
    startup = None
    if os.name == "nt":
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0
    started = time.perf_counter()
    # A prior log must not turn a failed invocation into apparent success.
    log = path.with_suffix(".log")
    old_mtime = log.stat().st_mtime_ns if log.exists() else None
    try:
        process = subprocess.run(command, cwd=path.parent, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=False, timeout=timeout,
            startupinfo=startup, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        code, timed_out = process.returncode, False
    except subprocess.TimeoutExpired:
        code, timed_out = None, True
    fresh = log.exists() and (old_mtime is None or log.stat().st_mtime_ns != old_mtime)
    parsed = parse_log(log.read_text(encoding="utf-8", errors="replace")) if fresh else {"errors": [], "log_tail": [], "version": None}
    status = "timeout" if timed_out else "failed" if code or parsed["errors"] or not fresh else "passed"
    return result | parsed | {"status": status, "process_returncode": code,
        "elapsed_seconds": round(time.perf_counter()-started, 3), "fresh_log": fresh}


def doctor(exe: Path | None = None, *, dry_run: bool = False, limit: int | None = None) -> dict:
    if limit == 0:
        return {"status": "skipped"}
    try:
        binary, source = find_stata(exe)
    except FileNotFoundError as exc:
        return {"status": "unavailable", "message": str(exc)}
    if dry_run:
        return {"status": "dry_run", "executable": str(binary), "source": source}
    with tempfile.TemporaryDirectory(prefix="p2c-stata-doctor-") as directory:
        path = Path(directory) / "version.do"
        path.write_text('version 17\ndisplay "P2C_STATA_VERSION " c(stata_version)\nexit, clear\n', encoding="utf-8")
        result = run_do(path, exe=binary, timeout=30)
    return {key: result.get(key) for key in ("status", "executable", "version", "elapsed_seconds")} | {"source": source}

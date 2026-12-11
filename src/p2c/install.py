"""Native MCP registration, backups and read-only installation diagnostics."""

import json
import hashlib
import os
import shutil
import subprocess
import time
import tomllib
from pathlib import Path

from p2c.config import project_root
from p2c.llm_cli import native_command,CLIUnavailableError,codex_binary_diagnostics

SERVER_NAME="paper2case"


def skill_path(target,scope,project=None):
    if scope=="project":
        return (project or Path.cwd()).resolve()/(".agents" if target=="codex" else ".claude")/"skills/paper2case/SKILL.md"
    home=Path.home()/".agents" if target=="codex" else Path(os.environ.get("CLAUDE_CONFIG_DIR",str(Path.home()/".claude")))
    return home/"skills/paper2case/SKILL.md"


def install_skill(target,scope,*,project=None,dry_run=False):
    source=project_root()/"agent/skills/paper2case/SKILL.md"
    contents=source.read_bytes()
    destination=skill_path(target,scope,project)
    row={"path":str(destination),"sha256":hashlib.sha256(contents).hexdigest()}
    references=list((source.parent/"references").rglob("*")) if (source.parent/"references").is_dir() else []
    references=[p for p in references if p.is_file()]
    refs_match=all((destination.parent/p.relative_to(source.parent)).is_file() and
        (destination.parent/p.relative_to(source.parent)).read_bytes()==p.read_bytes() for p in references)
    if destination.is_file() and destination.read_bytes()==contents and refs_match:
        return row|{"status":"unchanged"}
    if dry_run:return row|{"status":"would_update" if destination.exists() else "would_add"}
    destination.parent.mkdir(parents=True,exist_ok=True)
    backup=None
    if destination.exists():
        backup=destination.with_name(destination.name+".p2c-backup-"+str(time.time_ns()))
        shutil.copy2(destination,backup)
    pending=destination.with_name(".SKILL."+str(time.time_ns())+".tmp")
    try:
        pending.write_bytes(contents)
        pending.replace(destination)
    finally:pending.unlink(missing_ok=True)
    for reference in references:
        target=destination.parent/reference.relative_to(source.parent)
        if target.is_file() and target.read_bytes()==reference.read_bytes():continue
        target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists():shutil.copy2(target,target.with_name(target.name+".p2c-backup-"+str(time.time_ns())))
        pending=target.with_name(target.name+".part")
        try:
            pending.write_bytes(reference.read_bytes());pending.replace(target)
        finally:pending.unlink(missing_ok=True)
    return row|{"status":"installed","backup":str(backup) if backup else None}


def launcher():
    root=project_root()
    uv=shutil.which("uv")
    if not uv:
        bundled=root/".tools/bin/uv.exe"
        uv=str(bundled) if bundled.is_file() else None
    if not uv:raise FileNotFoundError("uv is required for MCP registration")
    return {"command":str(Path(uv).resolve()),"args":["run","--project",str(root),"python","-m","p2c","serve"]}


def config_path(target,scope,project=None):
    if target not in {"codex","claude"} or scope not in {"user","project"}:raise ValueError("Invalid target/scope")
    if scope=="project":
        root=(project or Path.cwd()).resolve()
        return root/(".codex/config.toml" if target=="codex" else ".mcp.json")
    if target=="codex":
        return Path(os.environ.get("CODEX_HOME",str(Path.home()/".codex")))/"config.toml"
    custom=os.environ.get("CLAUDE_CONFIG_DIR")
    return Path(custom)/".claude.json" if custom else Path.home()/".claude.json"


def registration(path,target):
    if not path.exists():return None
    text=path.read_text(encoding="utf-8")
    data=tomllib.loads(text) if target=="codex" else json.loads(text)
    return data.get("mcp_servers" if target=="codex" else "mcpServers",{}).get(SERVER_NAME)


def matches(entry,desired):
    return bool(entry and entry.get("command")==desired["command"] and entry.get("args")==desired["args"]
                and entry.get("enabled",True) is not False and not entry.get("url"))


def execute(argv,*,cwd,env=None,timeout=20):
    return subprocess.run(argv,cwd=cwd,env=env,stdin=subprocess.DEVNULL,capture_output=True,
                          text=True,encoding="utf-8",errors="replace",timeout=timeout,shell=False,
                          creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))


def probe(target,config):
    command=native_command(target+"_cli",**({"codex_bin":config.llm.codex_bin} if target=="codex" and config.llm.codex_bin else {}))
    version=execute([*command,"--version"],cwd=project_root())
    help_result=execute([*command,"mcp","add","--help"],cwd=project_root())
    if version.returncode or help_result.returncode or (target=="claude" and "--scope" not in help_result.stdout):
        raise CLIUnavailableError(f"{target} lacks supported MCP registration")
    return command,version.stdout.strip()


def install(config, *,target="both",scope="user",limit=None,dry_run=False,project=None):
    if target not in {"claude","codex","both"}:raise ValueError("target must be claude, codex or both")
    if scope not in {"user","project"}:raise ValueError("scope must be user or project")
    if limit is not None and limit<0:raise ValueError("limit must be nonnegative")
    targets=["claude","codex"] if target=="both" else [target]
    if limit is not None:targets=targets[:limit]
    (project_root()/"agent/skills/paper2case/SKILL.md").read_bytes()
    desired=launcher()
    rows=[]
    for item in targets:
        path=config_path(item,scope,project)
        try:
            command,version=probe(item,config)
        except (CLIUnavailableError,OSError,subprocess.TimeoutExpired) as exc:
            if target!="both":raise
            rows.append({"target":item,"scope":scope,"status":"unavailable","error_type":type(exc).__name__})
            continue
        current=registration(path,item)
        argv=[*command,"mcp","add"]
        if item=="claude":argv+=["--scope",scope,"--transport","stdio"]
        argv += [SERVER_NAME,"--",desired["command"],*desired["args"]]
        row={"target":item,"scope":scope,"config_path":str(path),"version":version,"command":argv}
        if matches(current,desired):
            rows.append(row|{"status":"unchanged","skill":install_skill(item,scope,project=project,dry_run=dry_run)});continue
        if dry_run:
            rows.append(row|{"status":"would_update" if current else "would_add","backup_required":path.exists(),
                             "skill":install_skill(item,scope,project=project,dry_run=True)});continue
        backup=None
        if path.exists():
            backup=path.with_name(path.name+".p2c-backup-"+str(time.time_ns()))
            shutil.copy2(path,backup)
        env=dict(os.environ)
        if item=="codex" and scope=="project":env["CODEX_HOME"]=str(path.parent)
        cwd=(project or Path.cwd()).resolve() if scope=="project" else project_root()
        path.parent.mkdir(parents=True,exist_ok=True)
        try:
            if current:
                remove=[*command,"mcp","remove"]
                if item=="claude":remove+=["--scope",scope]
                result=execute([*remove,SERVER_NAME],cwd=cwd,env=env)
                if result.returncode:raise RuntimeError(f"{item} MCP remove failed ({result.returncode})")
            result=execute(argv,cwd=cwd,env=env)
            if result.returncode or not matches(registration(path,item),desired):
                raise RuntimeError(f"{item} MCP registration failed ({result.returncode})")
        except Exception:
            if backup:shutil.copy2(backup,path)
            raise
        rows.append(row|{"status":"installed","backup":str(backup) if backup else None,
                         "skill":install_skill(item,scope,project=project)})
    return {"ok":any(r["status"]!="unavailable" for r in rows),"dry_run":dry_run,"registrations":rows}


def knowledge_base_status(config):
    from p2c.kb.build import published_artifacts
    import pyarrow.parquet as pq
    database,index_root=published_artifacts(config)
    ccie=config.paths.kb/'cards_design_ccie.parquet'
    status={'exists':ccie.is_file(),'cards':0,'warning':None}
    if status['exists']:
        try:status['cards']=pq.ParquetFile(ccie).metadata.num_rows
        except (OSError,ValueError):status['warning']='CCIE light cards are unreadable; restore the bundled file or rebuild with p2c ccie.'
        if not status['cards'] and status['warning'] is None:
            status['warning']='CCIE light cards are empty; restore the bundled file or rebuild with p2c ccie.'
    else:
        status['warning']='CCIE light cards are missing; restore kb/cards_design_ccie.parquet or rebuild with p2c ccie.'
    return {'exists':database.is_file(),'path':str(database),
        'indexes_present':all((index_root/k/'metadata.json').is_file() for k in ('a','b')),
        'ccie_light':status}


def doctor(config, *,limit=None,dry_run=False,project=None):
    if limit is not None and limit<0:raise ValueError("limit must be nonnegative")
    desired=launcher()
    targets=["claude","codex"] if limit is None else ["claude","codex"][:limit]
    rows=[]
    for target in targets:
        row={"target":target}
        try:
            _,version=probe(target,config);row.update(available=True,version=version)
        except (CLIUnavailableError,OSError,subprocess.TimeoutExpired) as exc:
            row.update(available=False,error_type=type(exc).__name__)
        scopes=[]
        for scope in ("user","project"):
            path=config_path(target,scope,project)
            entry=registration(path,target)
            scopes.append({"scope":scope,"path":str(path),"registered":entry is not None,
                           "matches_current_repo":matches(entry,desired)})
        row["mcp"]=scopes;rows.append(row)
    from p2c.stata.runner import doctor as stata_doctor
    stata=stata_doctor(config.stata.exe,limit=limit,dry_run=dry_run)
    kb=knowledge_base_status(config)
    # Compare source content, not only the presence of a same-named Skill.
    cwd=(project or Path.cwd()).resolve()
    claude_home=Path(os.environ.get("CLAUDE_CONFIG_DIR",str(Path.home()/".claude")))
    skill_paths={"codex":[Path.home()/".agents/skills/paper2case/SKILL.md",cwd/".agents/skills/paper2case/SKILL.md",
                           Path(os.environ.get("CODEX_HOME",str(Path.home()/".codex")))/"skills/paper2case/SKILL.md"],
                 "claude":[claude_home/"skills/paper2case/SKILL.md",cwd/".claude/skills/paper2case/SKILL.md"]}
    source=project_root()/"agent/skills/paper2case/SKILL.md"
    def checked(path):
        references=[p for p in (source.parent/"references").rglob("*") if p.is_file()]
        refs_match=all((path.parent/p.relative_to(source.parent)).is_file() and
            (path.parent/p.relative_to(source.parent)).read_bytes()==p.read_bytes() for p in references)
        return {"path":str(path),"exists":path.is_file(),"matches_source":source.is_file() and path.is_file() and path.read_bytes()==source.read_bytes() and refs_match}
    skill={"source_exists":source.is_file(),"targets":{}}
    for name,paths in skill_paths.items():
        checks=[checked(p) for p in paths]
        skill["targets"][name]={"installed":any(p["exists"] for p in checks),
                                "matches_source":any(p["matches_source"] for p in checks),"paths":checks}
    ok=kb["exists"] and kb["indexes_present"] and any(r["available"] and any(
        m["matches_current_repo"] and checked(skill_path(r["target"],m["scope"],project))["matches_source"] for m in r["mcp"]
        ) for r in rows)
    return {"ok":ok,"dry_run":dry_run,"cli":rows,"kb":kb,"skill":skill,"stata":stata,
            "deepseek":{"key_present":bool(os.environ.get("DEEPSEEK_API_KEY")),
                        "selected":config.llm.provider=="deepseek"},
            "codex_binaries":codex_binary_diagnostics(codex_bin=config.llm.codex_bin,limit=limit)}

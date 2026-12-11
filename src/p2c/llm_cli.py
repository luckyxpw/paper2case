"""Isolated local CLI backends. All model requests enter through p2c.llm."""

import json
import os
import queue
import re
import shutil
import subprocess
import tempfile
import threading
import time
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from p2c.config import LLMConfig
from p2c.llm import ProviderResponse, TokenUsage

CLI_NAMES = {"claude_cli": "claude", "codex_cli": "codex"}
PACKAGE_NAMES = {"claude_cli": "@anthropic-ai/claude-code", "codex_cli": "@openai/codex"}
CODEX_DISABLED_FEATURES = (
    "shell_tool", "shell_snapshot", "apps", "plugins", "hooks", "multi_agent",
    "browser_use", "computer_use", "image_generation", "memories", "skill_mcp_dependency_install",
)
RATE_LIMIT = re.compile(r"\b429\b|rate[_ -]?limit|too many requests|usage limit|quota exceeded", re.I)
_LIMITERS: dict[int, threading.BoundedSemaphore] = {}
_LIMITERS_LOCK = threading.Lock()
_MODEL_LISTS: dict[tuple[str, ...], list[dict]] = {}


class CLIUnavailableError(RuntimeError):
    pass


@dataclass(frozen=True)
class CLISpec:
    provider: str
    command: tuple[str, ...]
    version: str
    help_text: str
    root_help: str = ""
    default_model: str | None = None

    @property
    def native_schema(self) -> bool:
        return ("--json-schema" if self.provider == "claude_cli" else "--output-schema") in self.help_text


def desktop_codex_binary() -> Path | None:
    """Discover the desktop runtime cache; hashes/users must not be hardcoded."""
    local = os.environ.get("LOCALAPPDATA")
    if not local:
        return None
    directory = Path(local) / "OpenAI/Codex/bin"
    candidates = [directory / "codex.exe", *directory.glob("*/codex.exe")]
    candidates = [path for path in candidates if path.is_file()]
    return max(candidates, key=lambda path: (path.stat().st_mtime_ns, str(path))).resolve() if candidates else None


def _native_from_path(provider: str, found: str | Path) -> tuple[str, ...]:
    """Resolve npm shims to their native executable, never shell-evaluate argv."""
    name = CLI_NAMES[provider]
    path = Path(found).expanduser().resolve()
    if not path.is_file():
        raise CLIUnavailableError(f"Local CLI binary does not exist: {path}")
    if path.suffix.lower() not in {".cmd", ".bat", ".ps1", ".js"}:
        return (str(path),)
    candidates = [Path(found).parent / "node_modules" / PACKAGE_NAMES[provider], path.parent.parent]
    for package in candidates:
        metadata_path = package / "package.json"
        if not metadata_path.is_file():
            continue
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        if metadata.get("name") != PACKAGE_NAMES[provider]:
            continue
        entry = metadata.get("bin", {})
        relative = entry.get(name) if isinstance(entry, dict) else entry
        if relative:
            binary = package / relative
            if binary.suffix.lower() == ".exe" and binary.is_file():
                return (str(binary.resolve()),)
        binaries = sorted(package.rglob(name + (".exe" if os.name == "nt" else "")))
        binaries = [binary for binary in binaries if binary.is_file() and "vendor" in binary.parts]
        if len(binaries) == 1:
            return (str(binaries[0].resolve()),)
    raise CLIUnavailableError(f"Cannot resolve a native {name} binary from its wrapper")


def native_command(provider: str, *, codex_bin: Path | None = None) -> tuple[str, ...]:
    """Codex precedence: explicit config > desktop runtime > PATH."""
    if provider == "codex_cli":
        if codex_bin is not None:
            return _native_from_path(provider, codex_bin)
        desktop = desktop_codex_binary()
        if desktop is not None:
            return _native_from_path(provider, desktop)
    found = shutil.which(CLI_NAMES[provider])
    if found is None:
        raise CLIUnavailableError(f"Local CLI not found: {CLI_NAMES[provider]}")
    return _native_from_path(provider, found)


def codex_binary_diagnostics(*, codex_bin: Path | None = None, limit: int | None = None) -> dict:
    """Read binary versions only; never start a model or install/update anything."""
    if limit is not None and limit < 0:
        raise ValueError("limit must be nonnegative")
    if limit == 0:
        return {"binaries": [], "warnings": []}
    candidates = [("config", codex_bin), ("desktop", desktop_codex_binary()), ("PATH", shutil.which("codex"))]
    rows = []
    versions = {}
    # Resolve once, so an invalid explicit override cannot silently fall back.
    try:
        selected = native_command("codex_cli", codex_bin=codex_bin)
        resolution_error = None
    except CLIUnavailableError as exc:
        selected, resolution_error = None, str(exc)
    with tempfile.TemporaryDirectory(prefix="p2c-doctor-") as directory:
        for source, path in candidates:
            if path is None or (limit is not None and len(rows) >= limit):
                continue
            row = {"source": source, "path": str(path), "selected": False}
            try:
                command = _native_from_path("codex_cli", path)
                result = subprocess.run(
                    [*command, "--version"], cwd=directory, stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
                    errors="replace", timeout=15, check=False, shell=False,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                if result.returncode:
                    raise CLIUnavailableError(f"Version probe exited {result.returncode}")
                version = result.stdout.strip()
                row.update({"binary": command[0], "version": version, "selected": command == selected})
                match = re.search(r"(\d+)\.(\d+)\.(\d+)", version)
                if match:
                    versions[source] = tuple(map(int, match.groups()))
            except (CLIUnavailableError, OSError, subprocess.TimeoutExpired) as exc:
                row["error"] = str(exc)
            rows.append(row)
    warnings = []
    if "PATH" in versions and "desktop" in versions and versions["PATH"] < versions["desktop"]:
        warnings.append("PATH 上的 codex 过旧，建议 npm i -g @openai/codex@latest")
    return {"binaries": rows, "warnings": warnings, "resolution_error": resolution_error}


def probe_cli(provider: str, *, resolve_default: bool = True, codex_bin: Path | None = None) -> CLISpec:
    command = native_command(provider, codex_bin=codex_bin) if codex_bin is not None else native_command(provider)
    outputs = []
    commands = [("--version",), ("--help",)]
    if provider == "codex_cli":
        commands.append(("exec", "--help"))
    with tempfile.TemporaryDirectory(prefix="p2c-probe-") as directory:
        for args in commands:
            result = subprocess.run(
                [*command, *args], cwd=directory, stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                encoding="utf-8", errors="replace", timeout=15, check=False,
                shell=False, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            if result.returncode:
                raise CLIUnavailableError(f"Cannot probe {provider}: exit {result.returncode}")
            outputs.append(result.stdout.strip())
    help_text = outputs[-1]
    required = (
        ["--print", "--safe-mode", "--tools", "--system-prompt", "--output-format", "--setting-sources", "--strict-mcp-config"]
        if provider == "claude_cli" else
        ["--ignore-user-config", "--ignore-rules", "--sandbox", "--ephemeral", "--json", "--skip-git-repo-check"]
    )
    missing = [option for option in required if option not in help_text]
    if missing:
        raise CLIUnavailableError(f"{provider} lacks isolation options: {', '.join(missing)}")
    default_model = None
    if provider == "codex_cli" and resolve_default:
        # A stale model catalog must never silently replace the user's selector.
        default_model = codex_default_model()
        if not default_model:
            default_model = choose_codex_default(None, query_codex_models(command))
    return CLISpec(provider, command, outputs[0], help_text, outputs[1], default_model)


def codex_default_model(path: Path | None = None) -> str | None:
    """Read only the model selector; never import user instructions/settings."""
    if path is None:
        directory = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex")))
        path = directory / "config.toml"
    if not path.exists():
        return None
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    value = data.get("model")
    return value if isinstance(value, str) and value.strip() else None


def choose_codex_default(configured: str | None, models: list[dict]) -> str | None:
    """Preserve the user's model; consult the account default only when absent."""
    if configured:
        return configured
    return next((model["model"] for model in models if model.get("isDefault")), None)


def query_codex_models(command: tuple[str, ...]) -> list[dict]:
    """Read account capabilities via model/list; never create a thread or turn."""
    if command in _MODEL_LISTS:
        return _MODEL_LISTS[command]
    with tempfile.TemporaryDirectory(prefix="p2c-model-list-") as directory:
        env = dict(os.environ)
        env.pop("OPENAI_API_KEY", None)
        env.pop("ANTHROPIC_API_KEY", None)
        argv = [
            *command, "app-server", "--stdio", "-c", "project_doc_max_bytes=0",
            "-c", "skills.include_instructions=false", "-c", 'developer_instructions=""',
            "--disable", "hooks", "--disable", "plugins", "--disable", "apps",
        ]
        process = subprocess.Popen(
            argv, cwd=directory, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace",
            shell=False, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        mailbox: queue.Queue = queue.Queue()

        def read():
            for line in process.stdout:
                mailbox.put(line)

        threading.Thread(target=read, daemon=True).start()

        def send(value):
            process.stdin.write(json.dumps(value) + "\n")
            process.stdin.flush()

        def receive(identifier):
            while True:
                value = json.loads(mailbox.get(timeout=30))
                if value.get("id") == identifier:
                    return value

        try:
            send({"id": 1, "method": "initialize", "params": {"clientInfo": {"name": "paper2case", "version": "0.1.0"}}})
            if "result" not in receive(1):
                return []
            send({"method": "initialized"})
            send({"id": 2, "method": "model/list", "params": {"limit": 100, "includeHidden": False}})
            response = receive(2)
            models = response.get("result", {}).get("data", [])
            if models:
                _MODEL_LISTS[command] = models
            return models
        except (queue.Empty, ValueError, OSError):
            return []
        finally:
            process.terminate()
            try:
                process.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.communicate()


def detect_cli(provider: str = "auto", *, codex_bin: Path | None = None) -> CLISpec:
    def probe(candidate):
        if candidate == "codex_cli" and codex_bin is not None:
            return probe_cli(candidate, codex_bin=codex_bin)
        return probe_cli(candidate)

    if provider != "auto":
        return probe(provider)
    for candidate in ("claude_cli", "codex_cli"):
        try:
            return probe(candidate)
        except (CLIUnavailableError, OSError, subprocess.TimeoutExpired):
            continue
    raise CLIUnavailableError("Neither a safely supported Claude CLI nor Codex CLI was found")


def command_for(spec: CLISpec, settings: LLMConfig, system: str, schema: dict, directory: Path) -> list[str]:
    if spec.provider == "claude_cli":
        args = [
            *spec.command, "--print", "--safe-mode", "--tools", "",
            "--disable-slash-commands", "--setting-sources", "",
            "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}',
            "--no-chrome", "--no-session-persistence", "--permission-mode", "dontAsk",
            "--output-format", "stream-json", "--verbose", "--system-prompt", system,
        ]
        if spec.native_schema:
            args += ["--json-schema", json.dumps(schema, ensure_ascii=False)]
    else:
        args = [
            *spec.command, "exec", "--ignore-user-config", "--ignore-rules", "--strict-config",
            "--ephemeral", "--skip-git-repo-check", "--sandbox", "read-only",
            "--json", "--color", "never", "--output-last-message", str(directory / "answer.json"),
        ]
        overrides = [
            'approval_policy="never"', "project_doc_max_bytes=0", 'web_search="disabled"',
            "mcp_servers={}", "skills.include_instructions=false", "skills.bundled.enabled=false",
            "developer_instructions=" + json.dumps(system, ensure_ascii=False),
        ]
        for override in overrides:
            args += ["-c", override]
        for feature in CODEX_DISABLED_FEATURES:
            args += ["--disable", feature]
        if spec.native_schema:
            path = directory / "schema.json"
            path.write_text(json.dumps(schema, ensure_ascii=False), encoding="utf-8")
            args += ["--output-schema", str(path)]
    selected_model = settings.model.strip() or spec.default_model
    if selected_model:
        args += ["--model", selected_model]
    if spec.provider == "codex_cli":
        args.append("-")
    if os.name == "nt" and len(subprocess.list2cmdline(args)) > 30000:
        raise ValueError("CLI arguments exceed the Windows command-line budget; shorten the system prompt/schema")
    return args


def json_records(stdout: str) -> list[dict]:
    try:
        value = json.loads(stdout)
    except ValueError:
        records = []
        for line in stdout.splitlines():
            if not line.strip():
                continue
            value = json.loads(line)
            if not isinstance(value, dict):
                raise ValueError("CLI JSONL record is not an object")
            records.append(value)
        return records
    if not isinstance(value, dict):
        raise ValueError("CLI output is not an object")
    return [value]


def parse_output(spec: CLISpec, stdout: str, stderr: str, returncode: int, final_text: str | None = None, *, allow_tools: bool = False) -> ProviderResponse:
    metadata: dict[str, Any] = {"cli_version": spec.version, "cli_provider": spec.provider}
    usage = TokenUsage(None, None, None, None)
    model = None
    payload: Any = None
    tool_use = False
    failed = returncode != 0
    item_types = []
    error_messages = []
    try:
        records = json_records(stdout)
    except (ValueError, TypeError):
        records = []
    for record in records:
        model = record.get("model") or model
        if record.get("type") == "system" and record.get("subtype") == "init":
            tool_use |= bool(set(record.get("tools", [])) - {"StructuredOutput"})
        item = record.get("item", {})
        if isinstance(item, dict):
            item_type = item.get("type")
            if item_type:
                item_types.append(item_type)
            if item_type == "agent_message":
                payload = item.get("text")
            elif item_type == "error":
                failed = True
                error_messages.append(item.get("message", ""))
            elif item_type and item_type not in {"reasoning"}:
                tool_use = True
        message = record.get("message", {})
        if isinstance(message, dict):
            model = message.get("model") or model
            for block in message.get("content", []):
                tool_use |= block.get("type") in {"tool_use", "server_tool_use"} and block.get("name") != "StructuredOutput"
        if "structured_output" in record:
            payload = record["structured_output"]
        elif record.get("type") == "result":
            payload = record.get("result")
        if record.get("is_error") or record.get("type") in {"error", "turn.failed"}:
            failed = True
            error = record.get("error", record)
            if isinstance(error, dict):
                error_messages.append(error.get("message", ""))
        if record.get("type") in {"result", "turn.completed"}:
            data = record.get("usage") or {}
            usage = TokenUsage(
                input_tokens=data.get("input_tokens"), output_tokens=data.get("output_tokens"),
                cache_read_input_tokens=data.get("cache_read_input_tokens", data.get("cached_input_tokens")),
                cache_creation_input_tokens=data.get("cache_creation_input_tokens"),
            )
            model_usage = record.get("modelUsage", {})
            if not model and len(model_usage) == 1:
                model = next(iter(model_usage))
    if not model:
        match = re.search(r"(?m)^model:\s*([\w.:/-]+)\s*$", stderr)
        model = match.group(1) if match else None
    metadata["actual_model"] = model
    metadata["selected_default_model"] = spec.default_model
    metadata["tools_used"] = tool_use
    metadata["item_types"] = sorted(set(item_types))
    metadata["exit_code"] = returncode
    diagnostic = stdout + "\n" + stderr
    for category, pattern in [
        ("authentication_required", r"not logged in|login required|authentication|\b401\b|\b403\b"),
        ("model_unavailable", r"model[^\n]*(?:not found|not available|does not exist|not supported)"),
        ("configuration_error", r"error loading config|unexpected argument|unknown (?:flag|feature)|unrecognized"),
    ]:
        if re.search(pattern, diagnostic, re.I):
            metadata["diagnostic_category"] = category
            break
    # Restrict diagnostics to CLI JSON error messages; never persist stderr,
    # environment values, headers, or arbitrary output from failed processes.
    safe_messages = [message[:1000] for message in error_messages if isinstance(message, str) and not re.search(
        r"api[_ -]?key|authorization|bearer|password|secret|sk-[A-Za-z0-9]", message, re.I,
    )]
    if safe_messages:
        metadata["diagnostic_messages"] = safe_messages
    rate_limited = bool(RATE_LIMIT.search(stdout + "\n" + stderr)) and (failed or not payload)
    error = "CLIToolUseError" if tool_use and not allow_tools else "CLIRateLimit" if rate_limited else "CLIProcessError" if failed else None
    if error is None:
        if final_text is not None:
            payload = final_text
        if payload is None and len(records) == 1 and "type" not in records[0]:
            payload = records[0]
        if payload is None:
            error = "CLIOutputError"
    return ProviderResponse(
        text=json.dumps(payload, ensure_ascii=False) if isinstance(payload, dict) else payload or "",
        usage=usage, error=error, metadata=metadata,
        raw_output=stdout if error is None else None, rate_limited=rate_limited,
    )


class CLIProvider:
    def __init__(self, spec: CLISpec):
        self.spec = spec
        self.cache_metadata = {
            "cli_version": spec.version, "cli_provider": spec.provider,
            "executable": spec.command[0], "isolation_version": 1,
        }
        if spec.default_model:
            self.cache_metadata["default_model_selector"] = spec.default_model

    def generate(self, *, settings: LLMConfig, system: str, user: str, schema: dict[str, Any], schema_name: str) -> ProviderResponse:
        with _LIMITERS_LOCK:
            limiter = _LIMITERS.setdefault(settings.max_concurrency, threading.BoundedSemaphore(settings.max_concurrency))
        with limiter, tempfile.TemporaryDirectory(prefix="p2c-extract-") as temp:
            directory = Path(temp) / "work"
            sidecars = Path(temp) / "io"
            directory.mkdir()
            sidecars.mkdir()
            if not self.spec.native_schema:
                user += "\n\nReturn JSON conforming to this schema:\n" + json.dumps(schema, ensure_ascii=False)
            command = command_for(self.spec, settings, system, schema, sidecars)
            env = dict(os.environ)
            # Subscription login stays available; no inherited API-key fallback.
            for key in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY"):
                env.pop(key, None)
            if self.spec.provider == "claude_cli":
                env.pop("CLAUDECODE", None)  # A separate, isolated headless invocation.
            try:
                result = subprocess.run(
                    command, input=user, cwd=directory, env=env, shell=False,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                    encoding="utf-8", errors="replace", timeout=settings.cli_timeout_seconds,
                    check=False, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
            except subprocess.TimeoutExpired:
                return ProviderResponse("", TokenUsage(None, None, None, None), error="CLITimeout", metadata=self.cache_metadata)
            output = sidecars / "answer.json"
            final_text = output.read_text(encoding="utf-8") if output.exists() else None
            return parse_output(self.spec, result.stdout, result.stderr, result.returncode, final_text)


class SkillCLIProvider(CLIProvider):
    """Tool-enabled subscription runtime, used only through the normal LLM gateway.

    Unlike extraction, this loads the installed query Skill and the registered
    MCP server. Execution demos can preauthorize the single user-requested
    runner tool for that invocation; ordinary research queries remain read-only.
    """

    def __init__(self,spec,workspace,mcp_entry,trace_dir,*,execution_authorized=False):
        super().__init__(spec)
        self.workspace=workspace.resolve()
        self.mcp_entry=dict(mcp_entry)
        self.trace_dir=trace_dir
        self.attempt=0
        self.cache_metadata.update(runtime_mode="query_skill_v1")
        if spec.provider=="codex_cli":
            # A research-review run needs a live server before model work.
            # Keep this invocation-only; never rewrite the user's registration.
            self.mcp_entry["startup_timeout_sec"]=max(120,float(mcp_entry.get("startup_timeout_sec",0)))
            self.mcp_entry.update(required=True,startup_readiness="connection")
            self.cache_metadata["mcp_connection_policy"]={key:self.mcp_entry[key] for key in
                ("startup_timeout_sec","required","startup_readiness")}
        self.execution_authorized=execution_authorized
        if execution_authorized:
            self.cache_metadata["mcp_authorized_tools"]=["run_stata"]

    def generate(self,*,settings,system,user,schema,schema_name):
        self.attempt+=1
        self.trace_dir.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="p2c-skill-io-") as temp:
            io=Path(temp)
            if self.spec.provider=="claude_cli":
                command=[*self.spec.command,"-p","--no-chrome","--no-session-persistence",
                         "--setting-sources","user","--settings",'{"disableAllHooks":true}',
                         "--strict-mcp-config","--mcp-config",json.dumps({"mcpServers":{"paper2case":self.mcp_entry}}),
                         "--tools","Read,Write,Edit,Skill","--allowedTools","Read,Write,Edit,Skill,mcp__paper2case",
                         "--permission-mode","dontAsk","--output-format","stream-json","--verbose",
                         "--append-system-prompt",system,"--json-schema",json.dumps(schema,ensure_ascii=False)]
                prompt="Use the installed /paper2case skill.\n"+user
            else:
                schema_path=io/"schema.json"
                schema_path.write_text(json.dumps(schema,ensure_ascii=False),encoding="utf-8")
                command=[*self.spec.command,"exec","--ignore-user-config","--ignore-rules","--ephemeral",
                         "--skip-git-repo-check","--sandbox","workspace-write","--json","--color","never",
                         "--output-schema",str(schema_path),"--output-last-message",str(io/"answer.json")]
                overrides=['approval_policy="never"',"project_doc_max_bytes=0",'web_search="disabled"',
                           "developer_instructions="+json.dumps(system,ensure_ascii=False)]
                for key in ("command","args","env","startup_timeout_sec","required","startup_readiness"):
                    if key in self.mcp_entry:
                        value=self.mcp_entry[key]
                        # Native registered command/args contain no credentials.
                        if isinstance(value,dict):
                            for name,entry in value.items():overrides.append("mcp_servers.paper2case."+key+"."+name+"="+json.dumps(entry))
                        else:overrides.append("mcp_servers.paper2case."+key+"="+json.dumps(value))
                if self.execution_authorized:
                    # Official per-tool policy: preauthorized only for the
                    # execution-demo invocation requested by the caller.
                    overrides.append('mcp_servers.paper2case.tools.run_stata.approval_mode="approve"')
                    overrides.append("mcp_servers.paper2case.tool_timeout_sec="+str(settings.cli_timeout_seconds))
                for override in overrides:command += ["-c",override]
                for feature in ("apps","plugins","hooks","multi_agent","browser_use","computer_use","image_generation","memories"):
                    command += ["--disable",feature]
                command.append("-")
                prompt="Use the installed $paper2case skill.\n"+user
            selected=settings.model.strip() or self.spec.default_model
            if selected:
                if self.spec.provider=="codex_cli":command[-1:-1]=["--model",selected]
                else:command += ["--model",selected]
            env=dict(os.environ)
            for key in ("OPENAI_API_KEY","ANTHROPIC_API_KEY","CLAUDECODE","CLAUDE_CODE_SAFE_MODE","CLAUDE_CODE_SIMPLE"):
                env.pop(key,None)
            process=subprocess.Popen(command,cwd=self.workspace,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE,text=True,encoding="utf-8",errors="replace",shell=False,
                                     creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            timed_out=False
            try:stdout,stderr=process.communicate(prompt,timeout=settings.cli_timeout_seconds)
            except subprocess.TimeoutExpired:
                timed_out=True
                if os.name=="nt":
                    subprocess.run(["taskkill","/PID",str(process.pid),"/T","/F"],capture_output=True,
                                   creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                else:process.kill()
                stdout,stderr=process.communicate()
            # Local-only trace may contain CCIE records; never distribute it.
            trace=self.trace_dir/f"attempt_{time.time_ns()}_{self.attempt}.jsonl"
            trace.write_text(stdout,encoding="utf-8")
            output=io/"answer.json"
            result=parse_output(self.spec,stdout,stderr,process.returncode,
                                output.read_text(encoding="utf-8") if output.exists() else None,allow_tools=True)
            try:records=json_records(stdout) if stdout.strip() else []
            except (ValueError,TypeError):records=[]
            calls=[]
            for record in records:
                for block in record.get("message",{}).get("content",[]):
                    if block.get("type")=="tool_use":calls.append({"name":block.get("name"),"input":block.get("input")})
                item=record.get("item",{})
                if item.get("type") in {"mcp_tool_call","command_execution","file_change"}:
                    calls.append({k:item.get(k) for k in ("type","server","tool","arguments","command","status") if k in item})
            metadata=dict(result.metadata or {})|{"trace_path":str(trace),"tool_calls":calls,"workspace":str(self.workspace),
                                                 "retryable":False}
            return ProviderResponse(result.text,result.usage,error="CLITimeout" if timed_out else result.error,
                                    metadata=metadata,raw_output=result.raw_output,rate_limited=result.rate_limited)

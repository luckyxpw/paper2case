"""Typer entry point. Future task commands remain explicit placeholders."""

from pathlib import Path
import json
from typing import Annotated

import typer

from p2c.config import load_config

app = typer.Typer(no_args_is_help=True, help="Paper2Case: DID / IV identification-threat retrieval.")
schemas_app = typer.Typer(no_args_is_help=True, help="Export the Pydantic JSON Schemas.")
app.add_typer(schemas_app, name="schemas")
llm_app = typer.Typer(no_args_is_help=True, help="Inspect and smoke-test local LLM backends.")
app.add_typer(llm_app, name="llm")
stata_app = typer.Typer(no_args_is_help=True, help="Run Stata batches and registered diagnostics.")
app.add_typer(stata_app, name="stata")
kb_app=typer.Typer(no_args_is_help=True,help="Build and inspect the local knowledge base.")
app.add_typer(kb_app,name="kb")

Limit = Annotated[int | None, typer.Option("--limit", min=0, help="Process at most N items.")]
DryRun = Annotated[bool, typer.Option("--dry-run", help="Preview without writes or model calls.")]


@schemas_app.command("export")
def schemas_export(limit: Limit = None, dry_run: DryRun = False) -> None:
    """Export to the configured specs/schemas directory; unchanged files are skipped."""
    from p2c.schemas import export_schemas

    output_dir: Path = load_config().paths.schemas
    paths = export_schemas(output_dir, limit=limit, dry_run=dry_run)
    for path in paths:
        typer.echo(f"{'Would export' if dry_run else 'Schema'}: {path}")


@llm_app.command("smoke")
def llm_smoke(
    limit: Limit = None, dry_run: DryRun = False,
    provider: Annotated[str, typer.Option("--provider", help="all, claude_cli or codex_cli")] = "all",
) -> None:
    """Run a cached synthetic DesignExtraction through each available CLI."""
    from p2c.cli_smoke import smoke_cli

    if provider not in {"all", "claude_cli", "codex_cli"}:
        raise typer.BadParameter("Choose all, claude_cli or codex_cli")
    results = smoke_cli(load_config(), limit=limit, dry_run=dry_run, provider=provider)
    if not dry_run:
        path = load_config().paths.reports / "T01b_cli_smoke.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        previous = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
        combined = {item["provider"]: item for item in previous}
        combined.update({item["provider"]: item for item in results})
        path.write_text(json.dumps(list(combined.values()), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    typer.echo(json.dumps([{k: v for k, v in result.items() if k not in {"raw_output", "validated"}} for result in results], ensure_ascii=False, indent=2))
    if any(result["status"] in {"failed", "quote_check_failed"} for result in results):
        raise typer.Exit(code=1)


@llm_app.command("doctor")
def llm_doctor(limit: Limit = None, dry_run: DryRun = False) -> None:
    """Diagnose Codex binary resolution using local version probes only."""
    from p2c.llm_cli import codex_binary_diagnostics

    result = codex_binary_diagnostics(codex_bin=load_config().llm.codex_bin, limit=limit)
    typer.echo(json.dumps(result, ensure_ascii=False, indent=2))
    if result.get("resolution_error"):
        raise typer.Exit(code=1)


@app.command("doctor")
def doctor(limit: Limit = None, dry_run: DryRun = False) -> None:
    """Check CLI versions, MCP registration, knowledge base and Stata."""
    from p2c.install import doctor as installation_doctor
    result=installation_doctor(load_config(),limit=limit,dry_run=dry_run)
    typer.echo(json.dumps(result,ensure_ascii=False,indent=2))
    if not result["ok"]:raise typer.Exit(code=1)


@app.command("install")
def install(target: Annotated[str,typer.Option("--target")]="both",
            scope: Annotated[str,typer.Option("--scope")]="user",
            limit: Limit=None,dry_run: DryRun=False) -> None:
    """Register MCP through native CLI commands and install the query Skill."""
    from p2c.install import install as install_mcp
    if target not in {"claude","codex","both"} or scope not in {"user","project"}:
        raise typer.BadParameter("Use --target claude|codex|both and --scope user|project")
    result=install_mcp(load_config(),target=target,scope=scope,limit=limit,dry_run=dry_run)
    typer.echo(json.dumps(result,ensure_ascii=False,indent=2))
    if result.get("ok") is False and limit!=0:raise typer.Exit(code=1)


@stata_app.command("run")
def stata_run(
    do_path: Path, limit: Limit = None, dry_run: DryRun = False,
    timeout: Annotated[float | None, typer.Option("--timeout", min=0.001)] = None,
) -> None:
    """Run one do-file in its own directory and inspect its log."""
    from p2c.stata.runner import run_do

    config = load_config()
    result = run_do(do_path, exe=config.stata.exe, timeout=timeout or config.stata.timeout_seconds, limit=limit, dry_run=dry_run)
    typer.echo(json.dumps(result, ensure_ascii=False, indent=2))
    if result["status"] in {"failed", "timeout"}:
        raise typer.Exit(code=1)


@stata_app.command("setup")
def stata_setup(limit: Limit = None, dry_run: DryRun = False) -> None:
    """Install only missing registered dependencies into the project cache."""
    from p2c.stata.packages import setup_packages

    result = setup_packages(load_config(), limit=limit, dry_run=dry_run)
    typer.echo(json.dumps(result, ensure_ascii=False, indent=2))
    if result["status"] in {"failed", "timeout"}:
        raise typer.Exit(code=1)


@stata_app.command("render")
def stata_render(
    diag_id: str, specification: Path, output: Path,
    limit: Limit = None, dry_run: DryRun = False,
) -> None:
    """Render one registered diagnostic from explicit JSON roles/parameters."""
    from p2c.stata.render import render_do

    if limit == 0:
        typer.echo("Skipped")
        return
    spec = json.loads(specification.read_text(encoding="utf-8"))
    path = render_do(diag_id, spec, output, dry_run=dry_run)
    typer.echo(f"{'Would render' if dry_run else 'Rendered'}: {path}")


@stata_app.command("validate")
def stata_validate(limit: Limit = None, dry_run: DryRun = False) -> None:
    """Validate core diagnostics against fixed-seed fixtures and mpdta."""
    from p2c.stata.validation import run_validation

    result = run_validation(load_config(), limit=limit, dry_run=dry_run)
    typer.echo(json.dumps(result, ensure_ascii=False, indent=2))
    if result.get("failed"):
        raise typer.Exit(code=1)


@stata_app.command("demo")
def execution_demo(runtime: Annotated[str,typer.Option("--runtime")],
                   scenario: Annotated[str,typer.Option("--scenario")],
                   refresh: Annotated[bool,typer.Option("--refresh")]=False,
                   limit: Limit=None,dry_run: DryRun=False) -> None:
    """Run an isolated native Skill demo, from research idea through report.md."""
    from p2c.evaluation.execution import run_execution_demo
    result=run_execution_demo(load_config(),runtime=runtime,scenario=scenario,limit=limit,dry_run=dry_run,refresh=refresh)
    typer.echo(json.dumps(result,ensure_ascii=False,indent=2))
    if result.get("status") in {"failed","incomplete"}:raise typer.Exit(code=1)


def _placeholder(command: str, limit: int | None, dry_run: bool) -> None:
    message = f"{command}: placeholder for a later task (limit={limit}, dry_run={dry_run})."
    typer.echo(message)
    if not dry_run:
        raise typer.Exit(code=2)


@app.command()
def corpus(limit: Limit = None, dry_run: DryRun = False,
           provider: Annotated[str, typer.Option("--provider")] = "codex_cli",
           reextract_paper_ids: Annotated[list[str] | None, typer.Option("--reextract-paper-id")] = None,
           report_prefix: Annotated[str, typer.Option("--report-prefix")] = "T10",
           stop_on_provider_failure: Annotated[bool, typer.Option("--stop-on-provider-failure")] = False) -> None:
    """Expand the corpus with two workers, checkpoint reuse and paper admission."""
    from p2c.corpus import run_corpus
    result = run_corpus(load_config(), provider=provider, limit=limit, dry_run=dry_run,
                        reextract_paper_ids=reextract_paper_ids,report_prefix=report_prefix,
                        stop_on_provider_failure=stop_on_provider_failure)
    typer.echo(json.dumps({k:v for k,v in result.items() if k not in {"text","design","threats","admission"}}, ensure_ascii=False, indent=2))


@app.command()
def ccie(
    limit: Limit = None, dry_run: DryRun = False,
    inspect_only: Annotated[bool, typer.Option("--inspect-only", help="Download and profile before importing.")] = False,
) -> None:
    """Refresh CCIE cards and method rates, and generate local S3 candidates."""
    from p2c.ingest.ccie import run_import

    typer.echo(json.dumps(run_import(load_config(), limit=limit, dry_run=dry_run, inspect_only=inspect_only), ensure_ascii=False, indent=2))


@app.command(name="ingest-pairs")
def ingest_pairs(limit: Limit = None, dry_run: DryRun = False) -> None:
    """Merge verified S2 original/comment/reply PDFs, preserving human edits."""
    from p2c.ingest.pairs import run_pairs
    typer.echo(json.dumps(run_pairs(load_config(), limit=limit, dry_run=dry_run), ensure_ascii=False, indent=2))


@app.command()
def text(limit: Limit = None, dry_run: DryRun = False) -> None:
    """Convert manifest PDFs into page-preserving JSONL text."""
    from p2c.ingest.pdf2text import run_text

    result = run_text(load_config(), limit=limit, dry_run=dry_run)
    typer.echo(json.dumps(result, ensure_ascii=False, indent=2))
    if result.get("failed"):
        raise typer.Exit(code=1)


@app.command()
def extract(
    limit: Limit = None, dry_run: DryRun = False,
    paper_ids: Annotated[list[str] | None, typer.Option("--paper-id", help="Select a paper; repeat for an explicit pilot.")] = None,
) -> None:
    """Extract design cards for original/applied papers (T02)."""
    from p2c.extract.design import run_design

    result = run_design(load_config(), limit=limit, dry_run=dry_run, paper_ids=paper_ids)
    typer.echo(json.dumps(result, ensure_ascii=False, indent=2))
    if result.get("failed") or result.get("quality_failed"):
        raise typer.Exit(code=1)


@app.command()
def threats(
    limit: Limit = None, dry_run: DryRun = False,
    paper_ids: Annotated[list[str] | None, typer.Option("--paper-id")] = None,
) -> None:
    """Extract and aggregate three-run threat cards for a selected corpus."""
    from p2c.extract.threats import run_threats
    result = run_threats(load_config(), limit=limit, dry_run=dry_run, paper_ids=paper_ids)
    typer.echo(json.dumps({k:v for k,v in result.items() if k != "papers"}, ensure_ascii=False, indent=2))
    if (result.get("failed") or result.get("incomplete_papers") or result.get("quality_failed")
            or result.get("hard_gates_passed") is False):
        raise typer.Exit(code=1)


@app.command(name="threats-report")
def threats_report(limit: Limit = None, dry_run: DryRun = False) -> None:
    """Build the deterministic pilot report without model calls."""
    from p2c.extract.threat_report import build_report
    typer.echo(json.dumps(build_report(load_config(), limit=limit, dry_run=dry_run), ensure_ascii=False, indent=2))


@app.command()
def critique(limit: Limit = None, dry_run: DryRun = False) -> None:
    """Extract verified comment/reply pairs with source-specific evidence."""
    from p2c.extract.critique import run_critique
    result=run_critique(load_config(),limit=limit,dry_run=dry_run)
    typer.echo(json.dumps({k:v for k,v in result.items() if k!="pairs"},ensure_ascii=False,indent=2))
    if result.get("failed") or result.get("quality_failed"):
        raise typer.Exit(code=1)


@kb_app.command("build")
def kb_build(limit: Limit = None, dry_run: DryRun = False) -> None:
    """Validate cards, build cumulative rates, DuckDB and BM25 indexes."""
    from p2c.kb.build import build_kb
    typer.echo(json.dumps(build_kb(load_config(),limit=limit,dry_run=dry_run),ensure_ascii=False,indent=2))


@kb_app.command("stats")
def kb_statistics(limit: Limit = None, dry_run: DryRun = False) -> None:
    """Inspect local warehouse counts and source distributions."""
    from p2c.kb.build import kb_stats
    typer.echo(json.dumps(kb_stats(load_config(),limit=limit,dry_run=dry_run),ensure_ascii=False,indent=2))


@app.command()
def serve(limit: Limit = None, dry_run: DryRun = False) -> None:
    """Serve retrieval and registered Stata execution tools over MCP stdio."""
    from p2c.server.mcp_server import create_server,TOOL_NAMES
    if dry_run:
        typer.echo(json.dumps({"dry_run":True,"tools":list(TOOL_NAMES if limit is None else TOOL_NAMES[:limit])}));return
    create_server(load_config(),limit=limit).run(transport="stdio")


@app.command(name="eval")
def evaluate(mode: Annotated[str,typer.Option("--mode")]="retrieval",
             runtime: Annotated[str|None,typer.Option("--runtime")]=None,
             phase: Annotated[str,typer.Option("--phase",help="baseline, repaired, expanded, incremental, method_papers (retrieval only), design_suggestion, or design_suggestion_validation")]="repaired",
             cases_path: Annotated[Path|None,typer.Option("--cases-path")]=None,
             limit: Limit = None, dry_run: DryRun = False) -> None:
    """Generate review drafts or evaluate human-reviewed cases."""
    from p2c.evaluation.cases import make_cases
    from p2c.evaluation.runner import run_eval
    from p2c.evaluation.smoke import run_smoke
    try:
        if mode=="make-cases":result=make_cases(load_config(),limit=limit,dry_run=dry_run,output_path=cases_path)
        elif mode=="rescore":
            if phase in {'design_suggestion','design_suggestion_validation'}:
                from p2c.evaluation.design_runner import rescore_design_eval
                result=rescore_design_eval(load_config(),runtime=runtime or 'codex',cases_path=cases_path,limit=limit,dry_run=dry_run,phase=phase)
            else:
                from p2c.evaluation.rescore import rescore_saved
                result=rescore_saved(load_config(),phase=phase,runtime=runtime or 'codex',cases_path=cases_path,limit=limit,dry_run=dry_run)
        elif mode=="smoke":result=run_smoke(load_config(),runtime=runtime or "both",limit=limit,dry_run=dry_run)
        else:result=run_eval(load_config(),mode=mode,runtime=runtime,cases_path=cases_path,limit=limit,dry_run=dry_run,phase=phase)
    except ValueError as exc:raise typer.BadParameter(str(exc)) from exc
    typer.echo(json.dumps(result,ensure_ascii=False,indent=2))
    if mode=="smoke" and any(r["status"]!="completed" for r in result.get("outcomes",[])):
        raise typer.Exit(code=1)


if __name__ == "__main__":
    # Redirected Windows shells otherwise inherit GBK and reject PDF glyphs.
    import sys
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    app()

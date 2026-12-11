"""Thin MCP wrappers for evidence retrieval and template-based execution."""

from pathlib import Path

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from p2c.retrieval.common import load_store
from p2c.retrieval.a_same_question import search_same_question as search_a
from p2c.retrieval.b_isomorphic import search_isomorphic_threats as search_b
from p2c.retrieval.d_base_rate import get_base_rates as search_d
from p2c.retrieval.grep import grep_kb as grep
from p2c.retrieval.cards import get_card as full_card,list_taxonomy as taxonomy
from p2c.stata import execution

READ_ONLY_TOOLS=("search_same_question","search_isomorphic_threats","get_base_rates","grep_kb","list_taxonomy","get_card","list_diagnostics")
TOOL_NAMES=READ_ONLY_TOOLS+("render_do_files","run_stata","check_results")


def create_server(config, *, limit=None,store=None):
    if limit is not None and limit<0:raise ValueError("limit must be nonnegative")
    store=store or load_store(config)
    server=FastMCP("paper2case",instructions=(
        "DID/IV/SSIV evidence retrieval and validated Stata template execution. Apply as_of_year and exclude_paper_ids to card tools. "
        "Comment threats are labeled raised_by=comment. Generic cards supply methods, not field precedents. "
        "Cite only verified paper_text from get_card using its source PDF and physical page. "
        "CCIE snippets are unverified context. Repeat small-sample warnings verbatim. The server never calls an LLM. "
        "Execution tools write only in the supplied study directory and preserve data/ originals. "
        "Confirm the plan and variable mapping with the user before analysis. Passing diagnostics does not establish identification."))
    def search_same_question(x:str,y:str,x_jel:list[str]|None=None,y_jel:list[str]|None=None,
                             design:str|None=None,expansion_terms:list[str]|None=None,k:int=30,
                             as_of_year:int|None=None,exclude_paper_ids:list[str]|None=None)->dict:
        """A: same-question precedents; BM25 plus x/y JEL and design bonuses."""
        return search_a(store,x,y,x_jel=x_jel,y_jel=y_jel,design=design,expansion_terms=expansion_terms,
                        k=k,as_of_year=as_of_year,exclude_paper_ids=exclude_paper_ids)
    def search_isomorphic_threats(design:str,motif_ids:list[str]|None=None,threat_text:str="",
                                 query_fields:list[str]|None=None,cross_field_quota:float=.3,k:int=30,
                                 as_of_year:int|None=None,exclude_paper_ids:list[str]|None=None)->dict:
        """B: isomorphic mechanisms with 1-2 matching method cards and an instance-only cross-field quota."""
        return search_b(store,design,motif_ids=motif_ids,threat_text=threat_text,query_fields=query_fields,
                        cross_field_quota=cross_field_quota,k=k,as_of_year=as_of_year,exclude_paper_ids=exclude_paper_ids)
    def get_base_rates(design:str,motif_ids:list[str]|None=None,field:str|None=None,
                       as_of_year:int|None=None,exclude_paper_ids:list[str]|None=None)->dict:
        """D: cumulative descriptive frequencies; repeat returned small-sample warnings to the user."""
        return search_d(store,design,motif_ids=motif_ids,field=field,as_of_year=as_of_year,exclude_paper_ids=exclude_paper_ids)
    def grep_kb(pattern:str,card_types:list[str]|None=None,k:int=20,
                as_of_year:int|None=None,exclude_paper_ids:list[str]|None=None)->dict:
        """Regex fallback. card_types: design, threat, critique. Filters apply before matching."""
        return grep(store,pattern,card_types=card_types,k=k,as_of_year=as_of_year,exclude_paper_ids=exclude_paper_ids)
    def list_taxonomy(design:str|None=None,as_of_year:int|None=None,exclude_paper_ids:list[str]|None=None)->dict:
        """List static motif definitions including layer; SSIV includes IV and ANY motifs."""
        return taxonomy(store,design,as_of_year=as_of_year,exclude_paper_ids=exclude_paper_ids)
    def get_card(card_id:str,as_of_year:int|None=None,exclude_paper_ids:list[str]|None=None)->dict:
        """Full visible card, physical source PDF/page, factual provenance and visible linked critiques."""
        return full_card(store,card_id,as_of_year=as_of_year,exclude_paper_ids=exclude_paper_ids)
    def list_diagnostics(design:str,motif_ids:list[str]|None=None)->dict:
        """List registered diagnostic templates, roles, required parameters and implementation availability."""
        return execution.list_diagnostics(design,motif_ids)
    def render_do_files(plan_path:str,limit:int|None=None,dry_run:bool=False)->dict:
        """Validate plan.json against its sibling ledger and data/, then render registered do-files. No Stata is run."""
        return execution.render_do_files(plan_path,limit=limit,dry_run=dry_run)
    def run_stata(do_path:str,timeout:float=600,limit:int|None=None,dry_run:bool=False)->dict:
        """Run an unchanged generated do-file. Missing Stata returns a manual-run message; identical completed jobs resume."""
        return execution.run_stata(do_path,timeout,exe=config.stata.exe,limit=limit,dry_run=dry_run)
    def check_results(workdir:str,limit:int|None=None,dry_run:bool=False)->dict:
        """Apply Python pass rules to fingerprint-verified CSVs; update ledger status and write report.md."""
        return execution.check_results(workdir,limit=limit,dry_run=dry_run)
    functions=(search_same_question,search_isomorphic_threats,get_base_rates,grep_kb,list_taxonomy,get_card,
               list_diagnostics,render_do_files,run_stata,check_results)
    for fn in functions if limit is None else functions[:limit]:
        server.add_tool(fn,annotations=ToolAnnotations(readOnlyHint=fn.__name__ in READ_ONLY_TOOLS,
            destructiveHint=False,openWorldHint=fn.__name__=="run_stata"))
    return server

import asyncio
import json

import pyarrow as pa
import pyarrow.parquet as pq

from p2c.kb.build import build_kb
from p2c.retrieval.common import load_store
from p2c.retrieval.a_same_question import search_same_question
from p2c.server.mcp_server import create_server,TOOL_NAMES,READ_ONLY_TOOLS
from test_kb import corpus


def test_ccie_keywords_and_raw_jel_codes_are_searchable(corpus):
    path=corpus.paths.kb/"cards_design_ccie.parquet"
    table=pq.read_table(path);rows=table.to_pylist()
    rows[1]["title"]="Unique metadata test paper"
    pq.write_table(pa.Table.from_pylist(rows,schema=table.schema),path)
    corpus.paths.raw_ccie.mkdir()
    pq.write_table(pa.Table.from_pylist([{"paper_id":"rawid","title":"Unique metadata test paper",
        "year_of_release":2020.,"keywords":"quasarinstrument","jel_codes":"Z99"}]),
        corpus.paths.raw_ccie/"stage1_paper_metadata.parquet")
    build_kb(corpus);s=load_store(corpus)
    for term in ("quasarinstrument","Z99"):
        result=search_same_question(s,term,"")
        assert result["results"][0]["card_id"]=="D:ccie-dp2"


def test_server_builds_missing_database_lists_readonly_tools_and_filters_full_card(corpus):
    assert not corpus.paths.database.exists()
    server=create_server(corpus)
    assert corpus.paths.database.exists()
    async def check():
        tools=await server.list_tools()
        assert {t.name for t in tools}==set(TOOL_NAMES)
        assert {t.name for t in tools if t.annotations.readOnlyHint}==set(READ_ONLY_TOOLS)
        diagnostic=next(t for t in tools if t.name=="list_diagnostics")
        assert "design" in diagnostic.inputSchema["properties"]
        assert next(t for t in tools if t.name=="run_stata").annotations.openWorldHint
        listed=await server.call_tool("list_diagnostics",{"design":"SSIV","motif_ids":["SSIV-SHOCKS"]})
        if isinstance(listed,tuple):listed=listed[1]
        elif not isinstance(listed,dict):listed=json.loads(listed[0].text)
        assert "ssiv_shock_level" in {row["id"] for row in listed["templates"]}
        result=await server.call_tool("get_card",{"card_id":"C:comment2022","as_of_year":2022})
        if isinstance(result,dict):payload=result
        elif isinstance(result,tuple):payload=result[1]
        else:payload=json.loads(result[0].text)
        assert payload["card"] is None
    asyncio.run(check())


def test_no_ccie_build_and_server_still_offer_self_cards(corpus):
    (corpus.paths.kb/"cards_design_ccie.parquet").unlink()
    (corpus.paths.kb/"base_rates_method.parquet").unlink()
    result=build_kb(corpus)
    assert result["counts"]["design_cards"]==2 and result["counts"]["base_rates_method"]==0
    server=create_server(corpus)
    assert len(asyncio.run(server.list_tools()))==10

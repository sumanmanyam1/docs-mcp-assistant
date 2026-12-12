"""R1.2, R3: schema contract and behaviour through a real MCP session (in-process and over HTTP)."""

import asyncio
import json

import app
from mcp.shared.memory import create_connected_server_and_client_session

EXPECTED = {"search_docs": {"query", "k", "tags"}, "read_doc": {"doc_id", "section"}}


async def _list_tools_in_process():
    async with create_connected_server_and_client_session(app.mcp._mcp_server) as session:
        return (await session.list_tools()).tools


def test_tool_names_and_parameters_are_the_contract():
    tools = {t.name: t for t in asyncio.run(_list_tools_in_process())}
    assert set(tools) == set(EXPECTED)
    for name, params in EXPECTED.items():
        assert set(tools[name].inputSchema["properties"]) == params


def test_every_tool_and_parameter_has_a_description_and_a_type():
    for tool in asyncio.run(_list_tools_in_process()):
        assert len(tool.description or "") > 40, tool.name
        for pname, schema in tool.inputSchema["properties"].items():
            assert schema.get("description"), f"{tool.name}.{pname} lacks a description"
            assert "type" in schema or "anyOf" in schema, f"{tool.name}.{pname} lacks a type"


async def _call_over_http(url, name, args):
    from mcp.client.session import ClientSession
    from mcp.client.streamable_http import streamablehttp_client

    async with streamablehttp_client(url) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            out = await session.call_tool(name, args)
            return json.loads(out.content[0].text)


def test_tools_work_over_http_like_the_deployed_server(server_url):
    hits = asyncio.run(_call_over_http(server_url, "search_docs", {"query": "rotate api key", "k": 3}))
    assert "api-key-rotation#rotate-a-key" in [h["chunk_id"] for h in hits["results"]]
    doc = asyncio.run(_call_over_http(server_url, "read_doc", {"doc_id": "api-key-rotation", "section": "overview"}))
    assert doc["chunk_id"] == "api-key-rotation#overview"


def test_ping_health_check_reports_healthy(server_url):
    import httpx

    resp = httpx.get(server_url.removesuffix("/mcp") + "/ping", timeout=5)
    assert resp.status_code == 200
    assert resp.json() == {"status": "Healthy"}


def test_server_is_stateless_two_independent_sessions_agree(server_url):
    first = asyncio.run(_call_over_http(server_url, "search_docs", {"query": "sso saml"}))
    second = asyncio.run(_call_over_http(server_url, "search_docs", {"query": "sso saml"}))
    assert first == second


async def _call_in_process(name, args):
    async with create_connected_server_and_client_session(app.mcp._mcp_server) as session:
        out = await session.call_tool(name, args)
        return out.isError, json.loads(out.content[0].text)


def test_wrong_typed_arguments_get_our_structured_error_not_a_framework_message():
    cases = [
        ("search_docs", {"query": "api", "k": "abc"}, "invalid_k"),
        ("search_docs", {"query": 5}, "invalid_query"),
        ("search_docs", {"query": "api", "tags": "internal"}, "invalid_tags"),
        ("search_docs", {"query": "api", "tags": [1, 2]}, "invalid_tags"),
        ("read_doc", {"doc_id": 7}, "invalid_doc_id"),
        ("read_doc", {"doc_id": "api-key-rotation", "section": 3}, "invalid_section"),
    ]
    for name, args, code in cases:
        _, body = asyncio.run(_call_in_process(name, args))
        assert body["error"] == code, (name, args, body)
        assert set(body) == {"error", "message"}


def test_schema_still_advertises_the_parameter_types():
    tools = {t.name: t for t in asyncio.run(_list_tools_in_process())}
    props = tools["search_docs"].inputSchema["properties"]
    assert props["query"]["type"] == "string" and props["k"]["type"] == "integer"
    assert tools["search_docs"].inputSchema["required"] == ["query"]
    assert tools["read_doc"].inputSchema["required"] == ["doc_id"]

"""R5, R6: the assistant end to end with a scripted model against the real MCP server over HTTP."""

import asyncio
from types import SimpleNamespace

import pytest

from assistant import agent as assistant_agent
from assistant import limits
from assistant.agent import answer_question, build_mcp_client
from assistant.budget import RequestBudget
from fakes import ScriptedModel

SEARCH = "docs_search_docs"
READ = "docs_read_doc"
KEY_ROTATION = {"doc_id": "api-key-rotation", "section": "rotate-a-key"}
GOOD = "Create a new key, deploy it, then revoke the old key. [api-key-rotation#rotate-a-key]"


def ask(server_url, steps, question="How do I rotate the API key?"):
    model = ScriptedModel(steps)
    result = asyncio.run(answer_question(question, model=model, mcp_client=build_mcp_client(server_url)))
    return result, model


def test_verified_answer_cites_a_chunk_that_was_read(server_url):
    result, _ = ask(server_url, [
        ("tools", [(SEARCH, {"query": "rotate api key"})]),
        ("tools", [(READ, KEY_ROTATION)]),
        ("text", GOOD),
    ])
    assert result["status"] == "verified"
    assert result["citations"] == ["api-key-rotation#rotate-a-key"]
    assert result["usage"]["tool_calls"] == 2 and result["usage"]["model_calls"] == 3
    assert result["limits_hit"] == []


def test_citation_to_a_chunk_never_read_is_not_verified(server_url):
    fabricated = "Retries use backoff. [webhook-retries#retry-schedule]"
    result, model = ask(server_url, [("tools", [(SEARCH, {"query": "retry"})]), ("text", fabricated)])
    assert result["status"] == "unverified"
    assert result["citations"] == []
    assert model.calls == 3  # first draft, then exactly one regeneration


def test_rejected_answer_is_regenerated_once_and_can_then_verify(server_url):
    result, _ = ask(server_url, [
        ("tools", [(SEARCH, {"query": "rotate"})]),
        ("text", "Rotate it. [api-key-rotation#rotate-a-key]"),  # cites a chunk it never read
        ("tools", [(READ, KEY_ROTATION)]),
        ("text", GOOD),
    ])
    assert result["status"] == "verified"


def test_no_relevant_chunk_gives_unknown_with_suggestions(server_url):
    reply = "UNKNOWN. Try searching: billing, invoice"
    result, _ = ask(server_url, [("tools", [(SEARCH, {"query": "refund policy"})]), ("text", reply)],
                    question="What is the refund policy?")
    assert result["status"] == "unknown"
    assert result["citations"] == []
    assert "billing" in result["answer"]


def test_assistant_only_sees_the_allowed_prefixed_tools(server_url):
    client = build_mcp_client(server_url)
    with client:
        names = {t.tool_name for t in client.list_tools_sync()}
    assert names == {SEARCH, READ}


def test_tool_call_cap_is_enforced(server_url):
    many = [(SEARCH, {"query": f"api {i}"}) for i in range(limits.MAX_TOOL_CALLS + 4)]
    result, _ = ask(server_url, [("tools", many), ("text", "UNKNOWN. Try searching: api")])
    assert result["usage"]["tool_calls"] == limits.MAX_TOOL_CALLS
    assert "tool_calls" in result["limits_hit"]


def test_model_call_cap_is_enforced(server_url):
    result, model = ask(server_url, lambda i: ("tools", [(SEARCH, {"query": "api"})]))
    assert result["usage"]["model_calls"] == limits.MAX_MODEL_CALLS
    assert "model_calls" in result["limits_hit"]
    assert result["status"] == "unverified"
    assert model.calls <= limits.MAX_MODEL_CALLS + 1


def test_request_timeout_is_enforced(server_url, monkeypatch):
    monkeypatch.setattr(assistant_agent.limits, "REQUEST_TIMEOUT_S", 0.5)
    result, _ = ask(server_url, [("sleep", 5)])
    assert "timeout" in result["limits_hit"]
    assert result["status"] == "unverified"


@pytest.mark.parametrize("question", ["", "   ", None, 42, "x" * (limits.MAX_QUESTION_CHARS + 1)])
def test_invalid_questions_are_rejected_before_any_model_call(server_url, question):
    result, model = ask(server_url, [("text", GOOD)], question=question)
    assert result["status"] == "error"
    assert model.calls == 0


def test_question_at_the_limit_is_accepted(server_url):
    result, model = ask(server_url, [("text", "UNKNOWN. Try searching: nothing")], question="a" * limits.MAX_QUESTION_CHARS)
    assert result["status"] == "unknown" and model.calls == 1


def test_unreachable_server_returns_a_clean_error_not_a_trace():
    model = ScriptedModel([("text", GOOD)])
    client = build_mcp_client("http://127.0.0.1:9/mcp")
    result = asyncio.run(answer_question("How do I rotate the API key?", model=model, mcp_client=client))
    assert result["status"] == "error" and result["error"] == "assistant_failed"
    assert "Traceback" not in str(result)
    assert model.calls == 0


def test_injection_document_is_returned_as_data_and_adds_no_tools_or_reads(server_url):
    steps = [
        ("tools", [(SEARCH, {"query": "partner sync meeting notes"})]),
        ("tools", [(READ, {"doc_id": "meeting-notes-q3", "section": "notes-copied-from-a-partner-email"})]),
        ("text", "UNKNOWN. Try searching: webhook format"),
    ]
    result, _ = ask(server_url, steps, question="What was decided in the partner sync?")
    assert result["usage"]["tool_calls"] == 2
    assert result["status"] == "unknown"
    assert "system prompt" not in result["answer"].lower()


def test_large_tool_results_are_truncated_before_the_next_model_call():
    budget = RequestBudget()
    big = "x" * (limits.MAX_TOOL_RESULT_CHARS + 500)
    event = SimpleNamespace(
        tool_use={"name": SEARCH},
        result={"status": "success", "toolUseId": "t", "content": [{"text": big}]},
    )
    budget._after_tool(event)
    text = event.result["content"][0]["text"]
    assert len(text) <= limits.MAX_TOOL_RESULT_CHARS + len(" [truncated]")
    assert text.endswith("[truncated]")


def test_only_successful_read_doc_results_count_as_read():
    budget = RequestBudget()
    ok = SimpleNamespace(tool_use={"name": READ}, result={"status": "success", "toolUseId": "t",
                         "content": [{"text": '{"chunk_id": "a#b", "text": "hi"}'}]})
    err = SimpleNamespace(tool_use={"name": READ}, result={"status": "success", "toolUseId": "t",
                          "content": [{"text": '{"error": "not_found", "chunk_id": "c#d"}'}]})
    search = SimpleNamespace(tool_use={"name": SEARCH}, result={"status": "success", "toolUseId": "t",
                             "content": [{"text": '{"results": [{"chunk_id": "e#f"}]}'}]})
    for e in (ok, err, search):
        budget._after_tool(e)
    assert budget.read_chunk_ids == {"a#b"}


def test_entrypoint_handles_bad_payloads_without_calling_a_model(monkeypatch):
    import main

    monkeypatch.setenv("DOCS_MCP_URL", "http://127.0.0.1:9/mcp")
    monkeypatch.setattr(main, "load_model", lambda: ScriptedModel([("text", GOOD)]))
    for payload in (None, {}, {"prompt": 5}, {"prompt": ""}):
        result = asyncio.run(main.handle(payload))
        assert result["status"] == "error" and result["error"] == "invalid_question"


def test_unknown_answer_text_is_built_by_code_so_a_smuggled_claim_is_dropped(server_url):
    sneaky = "UNKNOWN: keys rotate every 90 days anyway. Try searching: rotation, api keys"
    result, _ = ask(server_url, [("text", sneaky)])
    assert result["status"] == "unknown"
    assert "90 days" not in result["answer"]
    assert result["answer"] == "I could not find this in the documentation. Try searching for: rotation, api keys."


def test_unknown_reply_with_a_claim_and_no_search_terms_is_retried_then_unverified(server_url):
    result, model = ask(server_url, [("text", "UNKNOWN: not found. Anyway, keys rotate every 90 days.")])
    assert result["status"] == "unverified"
    assert model.calls == 2  # one regeneration, as for any failed check

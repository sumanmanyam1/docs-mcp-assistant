"""R1: tool behaviour, limits and structured errors. Calls the tool functions directly."""

import app
import limits


def test_search_returns_ranked_hits_with_required_fields():
    out = app.search_docs("rotate API key", 3)
    hits = out["results"]
    assert 1 <= len(hits) <= 3
    assert "api-key-rotation#rotate-a-key" in [h["chunk_id"] for h in hits[:2]]
    assert set(hits[0]) == {"chunk_id", "title", "score", "snippet"}
    assert [h["score"] for h in hits] == sorted((h["score"] for h in hits), reverse=True)


def test_search_never_returns_more_than_k():
    assert len(app.search_docs("api", 2)["results"]) == 2
    assert len(app.search_docs("api", 10)["results"]) <= 10


def test_search_tag_filter_restricts_documents():
    out = app.search_docs("deploy", 10, tags=["internal"])
    assert out["results"]
    for hit in out["results"]:
        doc_id = hit["chunk_id"].split("#")[0]
        assert "internal" in {t for c in app.INDEX.sections(doc_id) for t in c.tags}
    assert app.search_docs("webhook", 10, tags=["no-such-tag"])["results"] == []


def test_search_snippet_is_bounded():
    for hit in app.search_docs("webhook retries", 10)["results"]:
        assert len(hit["snippet"]) <= limits.SNIPPET_CHARS + 6


def test_search_rejects_bad_input_with_structured_errors():
    assert app.search_docs("", 3)["error"] == "invalid_query"
    assert app.search_docs("   ", 3)["error"] == "invalid_query"
    assert app.search_docs("the of a", 3)["error"] == "invalid_query"  # only stopwords
    assert app.search_docs("x" * (limits.MAX_QUERY_CHARS + 1), 3)["error"] == "query_too_long"
    assert app.search_docs("api", 0)["error"] == "invalid_k"
    assert app.search_docs("api", limits.MAX_K + 1)["error"] == "invalid_k"
    assert app.search_docs("api", True)["error"] == "invalid_k"
    assert app.search_docs("api", 3, tags=["t"] * (limits.MAX_TAGS + 1))["error"] == "invalid_tags"


def test_read_doc_without_section_lists_sections():
    out = app.read_doc("api-key-rotation")
    assert out["title"] == "Rotating API keys"
    assert "rotate-a-key" in {s["section"] for s in out["sections"]}


def test_read_doc_returns_section_text():
    out = app.read_doc("api-key-rotation", "rotate-a-key")
    assert out["chunk_id"] == "api-key-rotation#rotate-a-key"
    assert "Revoke" in out["text"]
    assert out["truncated"] is False


def test_read_doc_truncates_to_the_size_limit(monkeypatch):
    long_text = "word " * 5000
    chunk = app.INDEX.get_chunk("api-key-rotation", "rotate-a-key")
    monkeypatch.setitem(app.INDEX._by_id, chunk.chunk_id, type(chunk)(**{**chunk.__dict__, "text": long_text}))
    out = app.read_doc("api-key-rotation", "rotate-a-key")
    assert len(out["text"]) == limits.MAX_READ_CHARS
    assert out["truncated"] is True


def test_read_doc_errors_are_structured():
    assert app.read_doc("missing-doc")["error"] == "not_found"
    assert app.read_doc("api-key-rotation", "missing-section")["error"] == "not_found"
    assert app.read_doc("")["error"] == "invalid_doc_id"
    assert app.read_doc("x" * (limits.MAX_ID_CHARS + 1))["error"] == "id_too_long"
    assert app.read_doc("api-key-rotation", "x" * (limits.MAX_ID_CHARS + 1))["error"] == "id_too_long"


def test_every_chunk_id_is_unique_and_readable():
    ids = [c.chunk_id for c in app.INDEX.chunks]
    assert len(ids) == len(set(ids))
    for chunk in app.INDEX.chunks:
        assert "error" not in app.read_doc(chunk.doc_id, chunk.section)


def test_corpus_has_at_least_40_documents_with_front_matter():
    docs = {c.doc_id for c in app.INDEX.chunks}
    assert len(docs) >= 40
    assert all(c.title and c.tags and c.updated for c in app.INDEX.chunks)

"""Local demo UI (app/web): off by default, and its routes return exactly what the MCP tools return."""

from pathlib import Path

import httpx
from starlette.applications import Starlette
from starlette.routing import Route
from starlette.testclient import TestClient

import app

INDEX_HTML = Path(app.WEB_DIR) / "index.html"


def client() -> TestClient:
    return TestClient(Starlette(routes=[Route(path, handler) for path, handler in app.UI_ROUTES]))


def test_ui_is_off_unless_serve_ui_is_set(server_url):
    base = server_url.removesuffix("/mcp")
    assert httpx.get(f"{base}/ui", timeout=5).status_code == 404
    assert httpx.get(f"{base}/ui/api/search", params={"q": "sso"}, timeout=5).status_code == 404


def test_page_is_served():
    resp = client().get("/ui")
    assert resp.status_code == 200 and "Docs Explorer" in resp.text


def test_search_matches_the_search_docs_tool():
    resp = client().get("/ui/api/search", params={"q": "rotate api key", "k": 3})
    assert resp.status_code == 200
    assert resp.json() == app.search_docs("rotate api key", 3)


def test_search_with_tags_and_validation_errors():
    c = client()
    tagged = c.get("/ui/api/search", params=[("q", "key"), ("tag", "security")]).json()
    assert tagged == app.search_docs("key", tags=["security"])
    assert c.get("/ui/api/search", params={"q": ""}).json()["error"] == "invalid_query"
    bad_k = c.get("/ui/api/search", params={"q": "sso", "k": "lots"})
    assert bad_k.status_code == 400 and bad_k.json()["error"] == "invalid_k"


def test_read_matches_the_read_doc_tool():
    c = client()
    assert c.get("/ui/api/read", params={"doc_id": "api-key-rotation"}).json() == app.read_doc("api-key-rotation")
    section = c.get("/ui/api/read", params={"doc_id": "api-key-rotation", "section": "overview"}).json()
    assert section["chunk_id"] == "api-key-rotation#overview"
    assert c.get("/ui/api/read", params={"doc_id": "nope"}).status_code == 400


def test_meta_lists_every_document_and_tag():
    meta = client().get("/ui/api/meta").json()
    assert meta["sections"] == len(app.INDEX.chunks)
    assert {d["doc_id"] for d in meta["docs"]} == {c.doc_id for c in app.INDEX.chunks}
    assert sum(d["sections"] for d in meta["docs"]) == meta["sections"]
    assert all(t["count"] > 0 for t in meta["tags"])


def test_page_never_injects_raw_html_from_documents():
    html = INDEX_HTML.read_text()
    assert "dangerouslySetInnerHTML" not in html and ".innerHTML" not in html

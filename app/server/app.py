"""MCP server exposing search and read tools over the Markdown corpus.

Run locally:  python app.py            (serves http://127.0.0.1:8000/mcp)
              MCP_TRANSPORT=stdio python app.py
The same tool functions serve every mode (R3.3). The server keeps no state between
requests (stateless_http=True), so any request may reach any instance (R3.2).
"""

import os
from collections import Counter
from pathlib import Path
from typing import Annotated

from mcp.server.fastmcp import FastMCP
from pydantic import Field, SkipValidation
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse

import limits
from index import Index, tokenize, words

CORPUS_DIR = Path(os.environ.get("CORPUS_DIR", Path(__file__).parent / "corpus"))
INDEX = Index(CORPUS_DIR)

mcp = FastMCP(
    "docs",
    host=os.environ.get("HOST", "127.0.0.1"),
    port=int(os.environ.get("PORT", "8000")),
    stateless_http=True,
)


@mcp.custom_route("/ping", methods=["GET"])
async def ping(request: Request) -> JSONResponse:
    """Health check recommended by AgentCore Runtime (decisions.md D10)."""
    return JSONResponse({"status": "Healthy"})


@mcp.tool()
def search_docs(
    query: Annotated[str, SkipValidation, Field(description="Keywords describing what you look for, at most 500 characters.")],
    k: Annotated[int, SkipValidation, Field(description="How many results to return, from 1 to 10.")] = limits.DEFAULT_K,
    tags: Annotated[
        list[str] | None,
        SkipValidation,
        Field(description="Only search documents carrying at least one of these tags. Omit to search everything."),
    ] = None,
) -> dict:
    """Search the documentation by keywords and return the best matching sections.

    Use this first to find which section answers a question. Each hit has a chunk_id
    (use it to cite and to call read_doc), the document title, a relevance score and a
    short snippet. Snippets are previews only: call read_doc before relying on a hit.
    """
    if not isinstance(query, str) or not query.strip():
        return limits.error("invalid_query", "query must be a non-empty string")
    if len(query) > limits.MAX_QUERY_CHARS:
        return limits.error("query_too_long", f"query exceeds {limits.MAX_QUERY_CHARS} characters")
    if not isinstance(k, int) or isinstance(k, bool) or not 1 <= k <= limits.MAX_K:
        return limits.error("invalid_k", f"k must be an integer from 1 to {limits.MAX_K}")
    if tags is not None and (
        not isinstance(tags, list) or len(tags) > limits.MAX_TAGS or not all(isinstance(t, str) for t in tags)
    ):
        return limits.error("invalid_tags", f"tags must be a list of at most {limits.MAX_TAGS} strings")
    terms = tokenize(query)
    if not terms:
        return limits.error("invalid_query", "query contains no searchable words")

    query_words = words(query)
    hits = INDEX.search(query, k, tags)
    return {
        "results": [
            {
                "chunk_id": c.chunk_id,
                "title": c.title,
                "score": round(score, 3),
                "snippet": limits.snippet(c.text, query_words),
            }
            for c, score in hits
        ]
    }


@mcp.tool()
def read_doc(
    doc_id: Annotated[str, SkipValidation, Field(description='Document id: the part of a chunk_id before the "#".')],
    section: Annotated[
        str | None,
        SkipValidation,
        Field(description='Section id: the part of a chunk_id after the "#". Omit to get the table of contents.'),
    ] = None,
) -> dict:
    """Read one section of a document, or list the sections of a document.

    Without `section` it returns the table of contents (section ids and titles). With
    `section` it returns the text of that section, cut at 4000 characters (`truncated`
    tells you when). Ids come from search_docs: chunk_id is "<doc_id>#<section>".
    """
    if not isinstance(doc_id, str) or not doc_id.strip():
        return limits.error("invalid_doc_id", "doc_id must be a non-empty string")
    if section is not None and not isinstance(section, str):
        return limits.error("invalid_section", "section must be a string")
    if len(doc_id) > limits.MAX_ID_CHARS or (section is not None and len(section) > limits.MAX_ID_CHARS):
        return limits.error("id_too_long", f"ids are at most {limits.MAX_ID_CHARS} characters")
    if not INDEX.has_doc(doc_id):
        return limits.error("not_found", f"no document with id '{doc_id}'")

    if section is None:
        return {
            "doc_id": doc_id,
            "title": INDEX.sections(doc_id)[0].title,
            "sections": [{"section": c.section, "title": c.section_title} for c in INDEX.sections(doc_id)],
        }

    chunk = INDEX.get_chunk(doc_id, section)
    if chunk is None:
        return limits.error("not_found", f"document '{doc_id}' has no section '{section}'")
    text = chunk.text[: limits.MAX_READ_CHARS]
    return {
        "chunk_id": chunk.chunk_id,
        "title": chunk.title,
        "section_title": chunk.section_title,
        "updated": chunk.updated,
        "text": text,
        "truncated": len(text) < len(chunk.text),
    }


# ---------------------------------------------------------------------------
# Optional local demo UI (app/web/index.html). Off unless SERVE_UI=1, so the deployed
# runtime exposes only /mcp and /ping. The routes call the same tool functions, so the
# page shows exactly what the assistant would see.
# ---------------------------------------------------------------------------
WEB_DIR = Path(__file__).resolve().parent.parent / "web"


def _ui_json(result: dict) -> JSONResponse:
    return JSONResponse(result, status_code=400 if "error" in result else 200)


async def ui_page(request: Request) -> FileResponse:
    return FileResponse(WEB_DIR / "index.html", media_type="text/html")


async def ui_meta(request: Request) -> JSONResponse:
    docs: dict[str, dict] = {}
    for c in INDEX.chunks:
        d = docs.setdefault(
            c.doc_id, {"doc_id": c.doc_id, "title": c.title, "tags": list(c.tags), "updated": c.updated, "sections": 0}
        )
        d["sections"] += 1
    tags = Counter(t for d in docs.values() for t in d["tags"])
    return JSONResponse(
        {
            "docs": sorted(docs.values(), key=lambda d: d["title"].lower()),
            "tags": [{"tag": t, "count": n} for t, n in sorted(tags.items())],
            "sections": len(INDEX.chunks),
            "limits": {"max_k": limits.MAX_K, "max_query_chars": limits.MAX_QUERY_CHARS},
        }
    )


async def ui_search(request: Request) -> JSONResponse:
    params = request.query_params
    raw_k = params.get("k", str(limits.DEFAULT_K))
    k: int | str = int(raw_k) if raw_k.lstrip("-").isdigit() else raw_k
    return _ui_json(search_docs(params.get("q", ""), k, params.getlist("tag") or None))


async def ui_read(request: Request) -> JSONResponse:
    params = request.query_params
    return _ui_json(read_doc(params.get("doc_id", ""), params.get("section") or None))


UI_ROUTES = [("/ui", ui_page), ("/ui/api/meta", ui_meta), ("/ui/api/search", ui_search), ("/ui/api/read", ui_read)]

if os.environ.get("SERVE_UI") == "1":
    for _path, _handler in UI_ROUTES:
        mcp.custom_route(_path, methods=["GET"])(_handler)


if __name__ == "__main__":
    mcp.run(transport=os.environ.get("MCP_TRANSPORT", "streamable-http"))

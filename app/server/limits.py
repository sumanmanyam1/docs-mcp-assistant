"""Input and output bounds for the MCP tools (R1.3, R1.4, R6)."""

MAX_K = 10
DEFAULT_K = 5
MAX_QUERY_CHARS = 500
MAX_ID_CHARS = 100
MAX_TAGS = 10
SNIPPET_CHARS = 200
MAX_READ_CHARS = 4000


def error(code: str, message: str) -> dict:
    """Structured error result returned to the caller instead of an exception."""
    return {"error": code, "message": message}


def snippet(text: str, terms: list[str]) -> str:
    flat = " ".join(text.split())
    lowered = flat.lower()
    positions = [p for p in (lowered.find(t) for t in terms) if p >= 0]
    start = max(0, min(positions) - 40) if positions else 0
    out = flat[start : start + SNIPPET_CHARS]
    return ("..." if start else "") + out + ("..." if start + SNIPPET_CHARS < len(flat) else "")

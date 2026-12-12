# ADR-005: Deviations from the core-tier design
**Date**: 2026-12-08 (imported 2026-12-10)  **Status**: Accepted  **Source**: docs/decisions.md D8
- `list_sources` not implemented (SHOULD tier). Assistant allow-list is `search_docs` and `read_doc`.
- No tag-based visibility (R4.3, SHOULD tier). `tags` on `search_docs` is a caller filter, not access control.
- Server uses `FastMCP` from `mcp` 1.30; design mentions `MCPServer` (mcp 2.x).
- Wrong-typed arguments pass through `SkipValidation` to our own validation. Missing required arguments are rejected by the framework.
- Parameter descriptions use `Annotated[..., Field(description=...)]` because FastMCP ignores docstring `Args:`.
- Removed the scaffold's unused `agentMemory` resource from `agentcore/agentcore.json` (2026-12-10), and deleted the unused scaffold folder `app/agent/memory/` and `app/agent/parse.py` (2026-12-12). The design is stateless per request (R3.2, ADR-004). Re-adding memory would be a new decision that conflicts with ADR-004.

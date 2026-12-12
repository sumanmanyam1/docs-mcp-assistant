# ADR-004: One MCP client per request
**Date**: 2026-12-08 (imported 2026-12-10)  **Status**: Accepted  **Source**: docs/decisions.md D7
## Decision
Create, open and close the MCP client session inside each request. No shared mutable state, so any runtime instance can serve any request.
## Consequences
One connection setup per request.

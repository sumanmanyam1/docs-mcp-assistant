# ADR-001: Citations must point to sections the assistant read
**Date**: 2026-12-08 (imported 2026-12-10)  **Status**: Accepted  **Source**: docs/decisions.md D1
## Context
Requirement R5.2: every citation must match a chunk id returned by a tool call. A search hit carries only a 200-character snippet.
## Decision
Accept only chunk ids returned by a successful `read_doc` call. A snippet is too short to support a claim.
## Options considered
1. Accept any chunk id from any tool call, search hits included.
2. Accept only ids from `read_doc` (chosen).
## Consequences
The model spends one tool call per cited section, within the cap of 8 tool calls.
## Evidence
`tests/test_assistant.py` (citation-never-read and failed-read cases).
## Plain summary
The assistant can only cite sections it opened, not ones it saw in a search preview.

# ADR-002: Deterministic verifier, regenerate once, then mark unverified
**Date**: 2026-12-08 (imported 2026-12-10)  **Status**: Accepted  **Source**: docs/decisions.md D4, D5
## Context
R5.4 allows a deterministic checker, a sub-agent, or both. The core tier requires a deterministic one.
## Decision
A sentence passes only if it carries a citation and every citation was read in this request. On failure, regenerate once. After a second failure, return the text with `status: "unverified"` and empty `citations`. "UNKNOWN" replies must follow `UNKNOWN. Try searching: term, term` with no citations; the returned text is built by code from the terms.
## Options considered
Regex plus registry of read chunk ids (chosen); sub-agent that judges support.
## Consequences
Proves a citation exists and was read. It does not prove the sentence is supported by the section. A 3-word search term is a very small channel for hiding a claim.
## Review trigger
Add a sub-agent layer (bonus B1) if support-checking is needed.
## Evidence
`tests/test_verifier.py` (18 cases), `tests/test_assistant.py`.

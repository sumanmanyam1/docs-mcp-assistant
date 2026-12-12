# ADR-003: Own BM25 index, chunked by `##` heading
**Date**: 2026-12-08 (imported 2026-12-10)  **Status**: Accepted  **Source**: docs/decisions.md D6
## Decision
Chunk documents by `##` heading and rank with an in-house BM25 (no embedding service), with a short English stop-word list and a small suffix stemmer.
## Consequences
Stop-word list is short and English-only. The stemmer is crude and can merge unrelated words or miss irregular forms.
## Evidence
`eval/recall.py`, `docs/search-quality.md` (target recall@5 of 0.8).

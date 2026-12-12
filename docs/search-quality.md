# Search quality (R2)

## Method
`eval/search_set.json` holds 15 questions, each with the chunk id(s) that answer it. `eval/recall.py` runs `search_docs` with k=5 and counts a question as found when any expected chunk is in the top 5. Target: recall@5 of at least 0.8.

Reproduce: `cd assis && uv run --project app/agent python eval/recall.py` (also asserted by `tests/test_search_quality.py`).

## Result
recall@5 = **1.00** (19 of 19) on the 46-document, 183-chunk corpus, after adding stemming (see Experiments).

## Caveats
- The author of the labels also wrote the corpus, so the questions use the same vocabulary as the documents. Expect a lower score on questions written by someone else.
- The Core tier asks for 15 questions; this set has 19. Each question moves recall by about 5 percentage points.
- `search_docs` p95 latency is asserted under 300 ms in `tests/test_search_quality.py`.

## Experiments
1. **Stemming.** Before: the index compared exact words, so the query "retry" did not find the "retries" document. Four questions using other word forms were added to the set (15 to 19). Before the change: recall@5 = 0.95 (18 of 19); the miss was "Why do my webhooks keep retrying?". After adding a small suffix stemmer (`index.stem`, applied to documents and queries): recall@5 = 1.00 (19 of 19).
   Side effect: for "How do I rotate the API key?" the `overview` section now ranks first and the how-to section `rotate-a-key` second (before: the reverse). Both are in the right document and in the top 2.

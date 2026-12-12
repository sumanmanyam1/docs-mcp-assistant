"""R2: recall@5 on the labelled set; NFR: search latency."""

import json
import sys
import time
from pathlib import Path

import app

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "eval"))
import recall  # noqa: E402


def test_labelled_set_has_at_least_15_questions_with_existing_chunks():
    items = json.loads((Path(recall.__file__).parent / "search_set.json").read_text())
    assert len(items) >= 15
    known = {c.chunk_id for c in app.INDEX.chunks}
    for item in items:
        assert set(item["expected"]) <= known, item


def test_recall_at_5_meets_target():
    score, misses = recall.recall_at_5()
    assert score >= recall.TARGET, misses


def test_search_p95_latency_under_300ms():
    queries = ["rotate api key", "webhook retries", "incident severity", "billing overage", "sso saml"] * 40
    times = []
    for q in queries:
        start = time.perf_counter()
        app.search_docs(q, 5)
        times.append(time.perf_counter() - start)
    times.sort()
    assert times[int(len(times) * 0.95)] < 0.3


def test_word_forms_match_each_other():
    from index import stem

    assert stem("retries") == stem("retry") == stem("retrying") == stem("retried")
    assert stem("rotate") == stem("rotated") == stem("rotating")
    assert stem("keys") == stem("key")
    assert stem("process") == stem("processes")
    assert stem("access") == "access"  # a double s is not a plural


def test_query_in_another_word_form_still_finds_the_document():
    def top(query):
        return [h["chunk_id"].split("#")[0] for h in app.search_docs(query, 5)["results"]]

    assert "webhook-retries" in top("retry")
    assert "webhook-retries" in top("retries")
    assert "webhook-retries" in top("webhooks keep retrying")
    assert "api-key-rotation" in top("rotated keys")

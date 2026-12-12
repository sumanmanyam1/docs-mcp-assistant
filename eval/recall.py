"""Compute recall@5 of the search index on the labelled set. Exit 1 below the target."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app" / "server"))

import app  # noqa: E402

TARGET = 0.8


def recall_at_5() -> tuple[float, list[dict]]:
    questions = json.loads((Path(__file__).parent / "search_set.json").read_text())
    misses = []
    for item in questions:
        ids = [h["chunk_id"] for h in app.search_docs(item["question"], 5)["results"]]
        if not set(ids) & set(item["expected"]):
            misses.append({"question": item["question"], "expected": item["expected"], "got": ids})
    return 1 - len(misses) / len(questions), misses


if __name__ == "__main__":
    score, misses = recall_at_5()
    print(f"recall@5 = {score:.2f} (target {TARGET})")
    for m in misses:
        print("MISS", m)
    sys.exit(0 if score >= TARGET else 1)

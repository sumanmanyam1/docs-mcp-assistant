"""Corpus loading, chunking and BM25 ranking. Plain Python, no external services."""

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import yaml

_TOKEN = re.compile(r"[a-z0-9]+")
_STOPWORDS = frozenset(
    "a an and are as at be by do does for from how i in is it of on or the to what when where which who with you your".split()
)
_FRONT_MATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.DOTALL)
_HEADING = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)

K1 = 1.5
B = 0.75


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    doc_id: str
    title: str
    section: str
    section_title: str
    tags: tuple[str, ...]
    text: str
    updated: str


def stem(word: str) -> str:
    """Reduce a word to a rough root so 'retry', 'retries' and 'retrying' match.

    A few suffix rules, applied the same way to documents and queries, so only
    consistency matters, not linguistic accuracy.
    """
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith("ied"):
        return word[:-3] + "y"
    for suffix in ("ing", "ed", "es", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3 and not word.endswith("ss"):
            word = word[: -len(suffix)]
            break
    if len(word) > 3 and word.endswith("e"):
        word = word[:-1]
    return word


def words(text: str) -> list[str]:
    """Lower-case words without stop words, not stemmed (used to place snippets)."""
    return [t for t in _TOKEN.findall(text.lower()) if t not in _STOPWORDS]


def tokenize(text: str) -> list[str]:
    """Stemmed search terms."""
    return [stem(t) for t in words(text)]


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "section"


def _parse_document(path: Path) -> list[Chunk]:
    raw = path.read_text(encoding="utf-8")
    match = _FRONT_MATTER.match(raw)
    if not match:
        raise ValueError(f"{path.name}: missing front matter")
    meta = yaml.safe_load(match.group(1)) or {}
    for key in ("title", "tags", "updated"):
        if key not in meta:
            raise ValueError(f"{path.name}: front matter lacks '{key}'")
    body = raw[match.end():]
    doc_id = path.stem
    tags = tuple(str(t) for t in meta["tags"])
    updated = str(meta["updated"])

    headings = list(_HEADING.finditer(body))
    sections: list[tuple[str, str]] = []
    intro = body[: headings[0].start()] if headings else body
    if intro.strip():
        sections.append(("Overview", intro))
    for i, h in enumerate(headings):
        end = headings[i + 1].start() if i + 1 < len(headings) else len(body)
        sections.append((h.group(1), body[h.end():end]))

    chunks: list[Chunk] = []
    seen: Counter[str] = Counter()
    for section_title, text in sections:
        slug = slugify(section_title)
        seen[slug] += 1
        if seen[slug] > 1:
            slug = f"{slug}-{seen[slug]}"
        chunks.append(
            Chunk(
                chunk_id=f"{doc_id}#{slug}",
                doc_id=doc_id,
                title=str(meta["title"]),
                section=slug,
                section_title=section_title,
                tags=tags,
                text=text.strip(),
                updated=updated,
            )
        )
    return chunks


class Index:
    """BM25 index over section-sized chunks, built once at start-up."""

    def __init__(self, corpus_dir: Path):
        files = sorted(Path(corpus_dir).glob("*.md"))
        if not files:
            raise ValueError(f"no Markdown files in {corpus_dir}")
        self.chunks: list[Chunk] = []
        for f in files:
            self.chunks.extend(_parse_document(f))
        self._by_id = {c.chunk_id: c for c in self.chunks}
        self._doc_ids = {c.doc_id for c in self.chunks}

        # Title and section title count toward ranking, so headings help recall.
        self._tf = [Counter(tokenize(f"{c.title} {c.section_title} {c.text}")) for c in self.chunks]
        self._len = [sum(tf.values()) for tf in self._tf]
        self._avg_len = sum(self._len) / len(self._len)
        df: Counter[str] = Counter()
        for tf in self._tf:
            df.update(tf.keys())
        n = len(self.chunks)
        self._idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}

    def has_doc(self, doc_id: str) -> bool:
        return doc_id in self._doc_ids

    def get_chunk(self, doc_id: str, section: str) -> Chunk | None:
        return self._by_id.get(f"{doc_id}#{section}")

    def sections(self, doc_id: str) -> list[Chunk]:
        return [c for c in self.chunks if c.doc_id == doc_id]

    def search(self, query: str, k: int, tags: list[str] | None = None) -> list[tuple[Chunk, float]]:
        terms = tokenize(query)
        if not terms:
            return []
        wanted = set(tags) if tags else None
        scored: list[tuple[Chunk, float]] = []
        for i, chunk in enumerate(self.chunks):
            if wanted and not wanted.intersection(chunk.tags):
                continue
            tf = self._tf[i]
            score = 0.0
            for term in terms:
                f = tf.get(term, 0)
                if not f:
                    continue
                norm = f + K1 * (1 - B + B * self._len[i] / self._avg_len)
                score += self._idf[term] * f * (K1 + 1) / norm
            if score > 0:
                scored.append((chunk, score))
        scored.sort(key=lambda pair: (-pair[1], pair[0].chunk_id))
        return scored[:k]

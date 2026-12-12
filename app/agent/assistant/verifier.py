"""Deterministic citation checker (R5.2, R5.4). Pure functions, no model involved."""

import re
from dataclasses import dataclass, field

CITATION = re.compile(r"\[([a-z0-9][a-z0-9-]*#[a-z0-9][a-z0-9-]*)\]")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
# Abbreviations whose full stop does not end a sentence. "etc." is handled separately.
_MID_SENTENCE_ABBREVIATIONS = frozenset({"e.g.", "i.e.", "vs.", "approx.", "incl."})
_LEADING_CITATIONS = re.compile(r"^(?:\s*\[[a-z0-9][a-z0-9-]*#[a-z0-9][a-z0-9-]*\])+")
_WORDS = re.compile(r"[A-Za-z0-9]")
UNKNOWN_MARKER = "UNKNOWN"
_TRY_SEARCHING = re.compile(r"try\s+searching(?:\s+for)?\s*:?\s*(.*)", re.IGNORECASE | re.DOTALL)
_TERM_SPLIT = re.compile(r"[,;\n]|\s+or\s+|\s+and\s+", re.IGNORECASE)
_TERM = re.compile(r"[A-Za-z0-9][A-Za-z0-9 -]{0,29}")
MAX_SUGGESTIONS = 5
MAX_TERM_WORDS = 3


@dataclass
class Verdict:
    ok: bool
    unknown: bool = False
    citations: list[str] = field(default_factory=list)
    unbacked: list[str] = field(default_factory=list)  # cited ids that no tool call read
    uncited: list[str] = field(default_factory=list)  # sentences that carry no citation
    suggestions: list[str] = field(default_factory=list)  # search terms of a valid UNKNOWN reply
    malformed_unknown: bool = False

    def feedback(self) -> str:
        parts = []
        if self.malformed_unknown:
            parts.append("An UNKNOWN reply must have exactly this form: "
                         "UNKNOWN. Try searching: term one, term two, term three "
                         "(keywords of at most 3 words, no sentences, no citations).")
        if self.unbacked:
            parts.append(f"These citations point to sections you did not read: {', '.join(self.unbacked)}.")
        if self.uncited:
            parts.append("These sentences have no citation: " + " | ".join(s[:80] for s in self.uncited[:3]))
        if not self.citations:
            parts.append("The answer has no citation at all.")
        return " ".join(parts)


def extract_citations(answer: str) -> list[str]:
    """Citation ids in order of first appearance, without duplicates."""
    return list(dict.fromkeys(CITATION.findall(answer)))


def _split_sentences(line: str) -> list[str]:
    """Split after . ! ? and whitespace, except after an abbreviation such as 'e.g.'."""
    parts: list[str] = []
    start = 0
    for match in _SENTENCE_END.finditer(line):
        words = line[start:match.start()].split()
        last = words[-1].lstrip("(\"'[").lower() if words else ""
        next_char = line[match.end():match.end() + 1]
        if last in _MID_SENTENCE_ABBREVIATIONS or (last == "etc." and next_char.islower()):
            continue
        parts.append(line[start:match.start()])
        start = match.end()
    parts.append(line[start:])
    return parts


def _claims(answer: str) -> list[str]:
    """Split into sentences; a unit made only of citations joins the previous sentence."""
    units: list[str] = []
    for line in answer.splitlines():
        for sentence in _split_sentences(line.strip()):
            sentence = sentence.strip().lstrip("-*0123456789. ").strip()
            # Citations written after the full stop belong to the sentence before it.
            lead = _LEADING_CITATIONS.match(sentence)
            if lead and units:
                units[-1] += " " + lead.group(0).strip()
                sentence = sentence[lead.end():].strip()
            if _WORDS.search(CITATION.sub("", sentence)):
                units.append(sentence)
    return units


def parse_suggestions(text: str) -> list[str]:
    """Search terms after 'Try searching'. Only short keyword phrases survive, so an
    UNKNOWN reply cannot carry a claim in its suggestions."""
    match = _TRY_SEARCHING.search(text)
    if not match:
        return []
    terms: list[str] = []
    for raw in _TERM_SPLIT.split(match.group(1)):
        term = " ".join(raw.strip(" \t\"'`\u201c\u201d\u2018\u2019.!?").split())
        if _TERM.fullmatch(term) and len(term.split()) <= MAX_TERM_WORDS and term.lower() not in terms:
            terms.append(term.lower())
    return terms[:MAX_SUGGESTIONS]


def unknown_reply(suggestions: list[str]) -> str:
    """The text returned for an unknown answer. Built by code, never copied from the model."""
    return "I could not find this in the documentation. Try searching for: " + ", ".join(suggestions) + "."


def verify(answer: str, read_ids: set[str]) -> Verdict:
    """Accept an answer only if every sentence is cited and every citation was read.

    An UNKNOWN reply is accepted only with no citations and at least one valid search term.
    """
    text = answer.strip()
    citations = extract_citations(text)
    if text.upper().startswith(UNKNOWN_MARKER) and not citations:
        suggestions = parse_suggestions(text)
        if suggestions:
            return Verdict(ok=False, unknown=True, suggestions=suggestions)
        return Verdict(ok=False, malformed_unknown=True)

    unbacked = [c for c in citations if c not in read_ids]
    uncited = [s for s in _claims(text) if not CITATION.search(s)]
    ok = bool(citations) and not unbacked and not uncited
    return Verdict(ok=ok, citations=citations, unbacked=unbacked, uncited=uncited)

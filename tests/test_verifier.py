"""R5.2, R5.4: the deterministic citation checker."""

from assistant.verifier import extract_citations, verify

READ = {"api-key-rotation#rotate-a-key", "rate-limits#handling-429"}


def test_fully_cited_answer_with_read_chunks_is_ok():
    answer = "Create a new key, then revoke the old one. [api-key-rotation#rotate-a-key]"
    v = verify(answer, READ)
    assert v.ok and v.citations == ["api-key-rotation#rotate-a-key"]


def test_citation_to_unread_chunk_is_rejected():
    v = verify("Wait and retry. [webhook-retries#retry-schedule]", READ)
    assert not v.ok and v.unbacked == ["webhook-retries#retry-schedule"]


def test_citation_to_nonexistent_chunk_is_rejected():
    v = verify("Something. [made-up#thing]", READ)
    assert not v.ok and v.unbacked == ["made-up#thing"]


def test_answer_without_any_citation_is_rejected():
    v = verify("Rotate your keys every 90 days.", READ)
    assert not v.ok and v.uncited


def test_every_sentence_needs_a_citation():
    answer = "Create a new key. [api-key-rotation#rotate-a-key] Then do something unrelated."
    v = verify(answer, READ)
    assert not v.ok and v.uncited == ["Then do something unrelated."]


def test_citation_placed_after_the_period_still_counts():
    v = verify("Create a new key then revoke the old one. [api-key-rotation#rotate-a-key]", READ)
    assert v.ok


def test_bullet_lists_are_checked_per_line():
    answer = "- Retry after the wait. [rate-limits#handling-429]\n- Use backoff."
    v = verify(answer, READ)
    assert not v.ok and v.uncited == ["Use backoff."]


def test_unknown_reply_without_citations_is_unknown_not_verified():
    v = verify("UNKNOWN. Try searching: refund", READ)
    assert v.unknown and not v.ok and v.suggestions == ["refund"]


def test_unknown_marker_with_citations_gets_no_shortcut():
    v = verify("UNKNOWN: but see [made-up#thing]", READ)
    assert not v.unknown and not v.ok


def test_empty_answer_is_not_ok():
    assert not verify("", READ).ok


def test_extract_citations_dedupes_in_order():
    text = "A [a#b] B [c#d] C [a#b]"
    assert extract_citations(text) == ["a#b", "c#d"]


def test_each_sentence_followed_by_its_citation_is_ok():
    answer = "Create a new key. [api-key-rotation#rotate-a-key] Wait and retry. [rate-limits#handling-429]"
    assert verify(answer, READ).ok


def test_second_sentence_without_citation_is_caught_even_after_a_cited_first():
    answer = "Wait and retry. [rate-limits#handling-429] Also email the founder."
    v = verify(answer, READ)
    assert not v.ok and v.uncited == ["Also email the founder."]


def test_unknown_with_a_claim_but_no_search_terms_is_malformed_not_unknown():
    v = verify("UNKNOWN: not found. Anyway, keys rotate every 90 days.", READ)
    assert not v.unknown and not v.ok and v.malformed_unknown


def test_bare_unknown_without_suggestions_is_malformed():
    assert verify("UNKNOWN", READ).malformed_unknown


def test_suggestions_accept_quotes_commas_and_or():
    v = verify("UNKNOWN. Try searching for 'billing' or \"refund policy\", invoices.", READ)
    assert v.unknown and v.suggestions == ["billing", "refund policy", "invoices"]


def test_sentences_and_long_phrases_are_not_accepted_as_suggestions():
    claim = "keys rotate every 90 days"  # 5 words
    v = verify(f"UNKNOWN. Try searching: {claim}", READ)
    assert v.malformed_unknown
    v = verify(f"UNKNOWN. Try searching: {claim}, billing", READ)
    assert v.unknown and v.suggestions == ["billing"]


def test_suggestions_are_capped_and_deduplicated():
    v = verify("UNKNOWN. Try searching: a1, b1, c1, d1, e1, f1, a1", READ)
    assert v.suggestions == ["a1", "b1", "c1", "d1", "e1"]


def test_eg_does_not_end_a_sentence():
    answer = "Limits depend on your plan, e.g. 60 per minute on Starter. [rate-limits#handling-429]"
    assert verify(answer, READ).ok


def test_other_abbreviations_do_not_end_a_sentence():
    for text in (
        "Use a secret store, i.e. a vault, for keys. [rate-limits#handling-429]",
        "Retry later (e.g. after the wait) to be safe. [rate-limits#handling-429]",
        "Backoff beats a fixed delay vs. immediate retry. [rate-limits#handling-429]",
        "Wait, then retry, etc. and keep going. [rate-limits#handling-429]",
    ):
        assert verify(text, READ).ok, text


def test_an_uncited_sentence_after_an_abbreviation_sentence_is_still_caught():
    answer = "Limits vary, e.g. 60 per minute. [rate-limits#handling-429] Also email the founder."
    v = verify(answer, READ)
    assert not v.ok and v.uncited == ["Also email the founder."]


def test_etc_at_the_end_of_a_sentence_still_ends_it():
    v = verify("Use keys, tokens, etc. Then rotate them. [rate-limits#handling-429]", READ)
    assert not v.ok and v.uncited == ["Use keys, tokens, etc."]

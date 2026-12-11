import pytest

from p2c.extract.evidence import normalize_quote, verify_evidence
from p2c.schemas import Evidence


def test_normalization_hyphenation_ligatures_curly_quotes_and_whitespace():
    page = 'We examine “pre-\ntreatment” trends and ﬁrm-level out\u00adcomes.\n'
    quote = 'We examine "pre-treatment" trends and firm-level outcomes.'
    assert normalize_quote(page) == normalize_quote(quote)
    evidence, audit = verify_evidence(Evidence(quote=quote, page=2), {2: page})
    assert evidence.verified and audit["score"] == 100
    assert evidence.quote == quote and evidence.page == 2


def test_matches_neighbour_but_never_searches_the_whole_document():
    quote = "The instrument predicts treatment at the first stage."
    evidence = Evidence(quote=quote, page=2)
    result, audit = verify_evidence(evidence, {1: quote, 2: "Some different text."})
    assert result.verified and audit["matched_page"] == 1
    result, audit = verify_evidence(evidence, {2: "Some different text.", 4: quote})
    assert not result.verified
    result, _ = verify_evidence(Evidence(quote=quote, page=3), {2: quote})
    assert not result.verified  # A nonexistent cited page remains invalid.


def test_ccie_snippets_are_excluded_from_verification_denominator():
    result, audit = verify_evidence(Evidence(quote="Claim", origin="ccie_snippet"), {1: "Claim"})
    assert not result.verified and not audit["included"]


def test_wrong_quote_is_not_verified_and_threshold_is_validated():
    result, audit = verify_evidence(Evidence(quote="A wholly fabricated causal claim.", page=1), {1: "Unrelated findings."})
    assert not result.verified and audit["score"] < 90
    with pytest.raises(ValueError):
        verify_evidence(Evidence(quote="Quote", page=1), {}, min_ratio=101)



def test_unique_exact_passage_can_relocate_with_original_audit():
    from p2c.extract.evidence import verify_with_relocation
    quote = "We use settler mortality to identify the effect of institutions on income."
    evidence = Evidence(quote=quote, page=13)
    result, audit = verify_with_relocation(evidence, {13: "Other paragraph", 15: quote})
    assert result.page == 15 and result.verified
    assert audit["original_cited_page"] == 13 and audit["original_check"]["verified"] is False
    assert audit["relocation_policy"] == "unique_normalized_exact_match" and evidence.page == 13


@pytest.mark.parametrize("pages,quote", [
    ({1: "Same short quote", 5: "Same short quote"}, "Same short quote"),
    ({1: "A distant sentence which is only a paraphrase of the supplied evidence."}, "The instrument predicts treatment for these countries and identifies the effect."),
    ({1: "An exact but rather short phrase."}, "An exact but rather short phrase."),
])
def test_relocation_rejects_ambiguous_or_nonexact_passages(pages, quote):
    from p2c.extract.evidence import verify_with_relocation
    result, audit = verify_with_relocation(Evidence(quote=quote, page=10), pages)
    assert not result.verified and result.page == 10 and not audit["relocated"]


def test_relocation_rejects_long_duplicate_passages():
    from p2c.extract.evidence import verify_with_relocation
    q = "We compare changes across treated and untreated countries using fixed effects."
    result, audit = verify_with_relocation(Evidence(quote=q, page=10), {1:q, 5:q})
    assert not result.verified and audit["exact_match_pages"] == [1, 5]

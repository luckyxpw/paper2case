"""Pure quote verification against the cited PDF page and its neighbours."""

import re
import unicodedata

from rapidfuzz.fuzz import partial_ratio

from p2c.schemas import Evidence


def normalize_quote(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).replace("\u00ad", "")
    text = text.translate(str.maketrans({**{c: '"' for c in '“”„«»'}, **{c: "'" for c in '‘’‚'}, **{c: "-" for c in '‐‑‒–—―−'}}))
    text = re.sub(r"(?<=\w)-\s*\n\s*(?=\w)", "", text)
    text = re.sub(r"(?<=\w)-(?=\w)", "", text)
    return " ".join(text.split())


def reading_views(value: str | list[str]) -> list[str]:
    return value if isinstance(value, list) else [value]


def verify_evidence(evidence: Evidence, pages: dict[int, str | list[str]], *, min_ratio: float = 90) -> tuple[Evidence, dict]:
    if not 0 <= min_ratio <= 100:
        raise ValueError("min_ratio must be between 0 and 100")
    if evidence.origin != "paper_text":
        return evidence.model_copy(update={"verified": False}), {"included": False, "origin": evidence.origin}
    quote = normalize_quote(evidence.quote)
    candidates = []
    for number in (evidence.page, evidence.page-1, evidence.page+1):
        for view_index, text in enumerate(reading_views(pages.get(number, ""))):
            page = normalize_quote(text)
            # partial_ratio alone gives 100 for a long quote against its short
            # prefix on a truncated page. Require enough visible source text.
            enough_text = len(page) >= len(quote) * min_ratio / 100
            candidates.append((partial_ratio(quote, page) if quote and page and enough_text else 0.0, number, view_index))
    score, number, view_index = max(candidates, key=lambda item: item[0])
    # A nonexistent cited page is not a valid page citation, even if its neighbour matches.
    verified = evidence.page in pages and score >= min_ratio
    result = evidence.model_copy(update={"verified": verified})
    return result, {"included": True, "quote": evidence.quote, "cited_page": evidence.page,
                    "matched_page": number if score else None, "score": round(score, 3), "verified": verified,
                    "reading_order": "pdf_native" if view_index else "layout_sort"}


EVIDENCE_VERIFIER_VERSION = 3


def verify_with_relocation(evidence: Evidence, pages: dict[int, str | list[str]], *, min_ratio: float = 90) -> tuple[Evidence, dict]:
    """Correct page metadata only for a unique, long, normalized exact passage.

    The ordinary cited-page +/-1 verification rule is unchanged. The caller
    supplies only text actually sent to the model (no damaged/reference pages).
    Short, paraphrased, absent or multiply located passages cannot be relocated.
    """
    result, audit = verify_evidence(evidence, pages, min_ratio=min_ratio)
    if result.verified or evidence.origin != "paper_text":
        return result, audit
    quote = normalize_quote(evidence.quote)
    candidates = [number for number, text in pages.items() if any(quote and quote in normalize_quote(view) for view in reading_views(text))]
    if len(quote) < 40 or len(quote.split()) < 6 or len(candidates) != 1:
        return result, audit | {"relocated": False, "exact_match_pages": sorted(candidates)}
    original = audit
    corrected = evidence.model_copy(update={"page": candidates[0], "verified": False})
    result, audit = verify_evidence(corrected, pages, min_ratio=min_ratio)
    return result, audit | {
        "relocated": True, "original_cited_page": evidence.page,
        "relocation_policy": "unique_normalized_exact_match",
        "original_check": original, "exact_match_pages": candidates,
    }


def visible_pages(pages: list[dict], max_chars: int) -> dict[int, str | list[str]]:
    from p2c.ingest.pdf2text import prompt_page_text, visible_glyphs
    visible = {}
    remaining = max_chars
    for page in pages:
        text = prompt_page_text(page)
        if text.strip() and remaining > 0:
            primary = text[:remaining]
            views = [primary]
            if len(primary) == len(text):
                # Each alternative has its own bibliography removed at import.
                # Recheck the visible-glyph bound before accepting cached views.
                views.extend(view for view in page.get("verification_texts", [])
                             if not (visible_glyphs(view)-visible_glyphs(primary)))
            visible[page["page"]] = views if len(views) > 1 else primary
            remaining -= len(primary)
    return visible

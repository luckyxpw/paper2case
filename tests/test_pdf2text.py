import json
from pathlib import Path

import pymupdf
import pytest

from p2c.config import AppConfig, PathsConfig
from p2c.ingest.candidates import PAPER_COLUMNS, replace_csv_if_changed
from p2c.ingest.pdf2text import convert_paper, mark_references, prompt_page_text, read_pages, run_text


@pytest.fixture
def pipeline_config(tmp_path):
    root = tmp_path
    config = AppConfig(paths=PathsConfig(
        taxonomy=root / "specs/threat_taxonomy_v1.yaml", manifest=root / "data/manifest",
        text=root / "data/text", reports=root / "reports", raw_pdfs=root / "data/raw/pdfs",
        prompts=root / "prompts", kb=root / "kb", llm_cache=root / "cache/llm",
    ))
    config.paths.raw_pdfs.mkdir(parents=True)
    return config


def make_pdf(path: Path, texts: list[str]):
    with pymupdf.open() as doc:
        for text in texts:
            page = doc.new_page()
            page.insert_text((60, 60), text)
        doc.save(path)


def row(paper_id="example2020", role="applied"):
    return dict.fromkeys(PAPER_COLUMNS, "") | {
        "paper_id": paper_id, "role": role, "design": "DID", "title": "Example paper",
        "year": "2020", "pdf_path": f"data/raw/pdfs/{paper_id}.pdf",
    }


def test_reference_spans_preserve_mixed_pages_appendices_and_tables():
    texts = ["Main result.\nV. REFERENCES\nAuthor 2020.\n", "More citations.\n", "Appendix A: Details\nRobustness.\n",
             "LITERATURE CITED\nAnother author.\n", "Table 1\nActual data.\n"]
    pages = mark_references(texts)
    assert [p["text"] for p in pages] == texts
    assert [p["is_reference"] for p in pages] == [True, True, False, True, False]
    assert prompt_page_text(pages[0]) == "Main result.\n"
    assert prompt_page_text(pages[1]) == ""
    assert "Robustness" in prompt_page_text(pages[2])
    assert "Actual data" in prompt_page_text(pages[4])


def test_inline_appendix_mentions_do_not_end_references():
    pages = mark_references(["References\nCitation.\n", "Appendix B derives a closed-form solution.\n"])
    assert prompt_page_text(pages[1]) == ""


def test_conversion_keeps_physical_pages_and_resumes_without_rewriting(pipeline_config):
    config = pipeline_config
    item = row()
    make_pdf(config.paths.raw_pdfs / "example2020.pdf", ["Main body.\nReferences\nAuthor 2020.", "Appendix A: Details\nExtra result."])
    result = convert_paper(item, config)
    target = config.paths.text / "example2020.jsonl"
    pages = read_pages(target)
    assert result["pages"] == 2 and pages[1]["page"] == 2
    assert "Author 2020" in pages[0]["text"]
    assert "Author 2020" not in prompt_page_text(pages[0])
    before = target.stat().st_mtime_ns
    assert convert_paper(item, config)["status"] == "skipped"
    assert target.stat().st_mtime_ns == before
    with (config.paths.raw_pdfs / "example2020.pdf").open("ab") as handle:
        handle.write(b"\n")
    regenerated = convert_paper(item, config)
    assert regenerated["status"] == "converted" and regenerated["pdf_sha256"] != result["pdf_sha256"]
    assert len(list((config.paths.llm_cache.parent / "text_backups").glob("*.bak"))) == 2


def test_empty_pdf_pages_are_reported_not_fabricated(pipeline_config):
    config = pipeline_config
    make_pdf(config.paths.raw_pdfs / "example2020.pdf", [""])
    with pytest.raises(ValueError, match="no readable text layer"):
        convert_paper(row(), config)


def test_image_only_pdf_is_flagged_for_ocr(pipeline_config):
    config = pipeline_config
    with pymupdf.open() as document:
        page = document.new_page()
        image = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 10, 10), False)
        image.clear_with(255)
        page.insert_image(pymupdf.Rect(30, 30, 300, 300), pixmap=image)
        document.save(config.paths.raw_pdfs / "example2020.pdf")
    with pytest.raises(ValueError, match="does not perform OCR"):
        convert_paper(row(), config)


def test_text_dry_run_limit_and_missing_pdf_report(pipeline_config):
    config = pipeline_config
    replace_csv_if_changed(config.paths.manifest / "papers_v1.csv", PAPER_COLUMNS, [row(), row("second2020", "method")])
    assert run_text(config, limit=1, dry_run=True)["paper_ids"] == ["example2020"]
    assert not config.paths.text.exists() and not config.paths.reports.exists()
    result = run_text(config, limit=1)
    assert result["failed"] == 1 and result["papers"][0]["paper_id"] == "example2020"
    assert json.loads((config.paths.reports / "T02_text_audit.json").read_text(encoding="utf-8"))["failed"] == 1



def test_garbled_covers_are_excluded_from_model_and_evidence(pipeline_config):
    from p2c.extract.design import build_user_text
    from p2c.extract.evidence import verify_evidence
    from p2c.schemas import Evidence
    config = pipeline_config
    corrupt = '\n'.join(['#$ !"%& !#() 2333 '] * 40)
    body = "We compare outcomes between countries. This sentence is readable prose."
    make_pdf(config.paths.raw_pdfs / "example2020.pdf", [corrupt, corrupt, body, body])
    result = convert_paper(row(), config)
    assert result["excluded_pages"] == [1, 2]
    pages = read_pages(config.paths.text / "example2020.jsonl")
    user, stats = build_user_text(row(), pages, 10000)
    assert "[Page 1]" not in user and "[Page 3]" in user
    assert stats["excluded_pages"] == [1, 2] and pages[0]["text"]
    visible = {p["page"]: prompt_page_text(p) for p in pages if prompt_page_text(p)}
    verified, _ = verify_evidence(Evidence(quote=corrupt[:50], page=1), visible)
    assert not verified.verified
    assert verify_evidence(Evidence(quote=body, page=3), visible)[0].verified


def test_numeric_tables_and_normal_prose_are_not_garbled():
    from p2c.ingest.pdf2text import page_quality
    assert not page_quality("We estimate the model with county fixed effects. " * 30)["garbled"]
    assert not page_quality("100 200 3.50 400 5.60 600 700 8.90\n" * 30)["garbled"]
    assert not page_quality("Appendix table")["garbled"]


def test_shifted_alphabetic_text_and_majority_rejection(pipeline_config):
    from p2c.ingest.pdf2text import page_quality
    shifted = "wkh uhvxow ri wkh dqdo\u007cvlv lv frqvlvwhqw zlwk wkh hvwlpdwhv " * 8
    quality = page_quality(shifted)
    assert quality["latin_letter_ratio"] > .9
    assert quality["common_english_word_ratio"] < .10
    assert quality["shifted_text"] and quality["garbled"]
    make_pdf(pipeline_config.paths.raw_pdfs / "example2020.pdf", [shifted, shifted, "The results are clear."])
    result = convert_paper(row(), pipeline_config)
    assert result["status"] == "quality_rejected"
    assert result["garbled_pages"] == [1, 2]
    pages = read_pages(pipeline_config.paths.text / "example2020.jsonl")
    assert all(not prompt_page_text(p) for p in pages)
    assert convert_paper(row(), pipeline_config)["status"] == "quality_rejected"


def test_roman_numbered_post_reference_tables_are_retained():
    pages = mark_references(["References\nAuthor 2000.\n", "TABLE I\nSensitivity checks.\n", "Table notes continue.\n"])
    assert prompt_page_text(pages[0]) == ""
    assert "Sensitivity checks" in prompt_page_text(pages[1])
    assert "notes continue" in prompt_page_text(pages[2])


def test_two_column_native_order_verifies_without_changing_model_text(pipeline_config):
    from p2c.extract.evidence import verify_evidence, visible_pages
    from p2c.schemas import Evidence
    left = "The exclusion restriction is often\ndebatable in empirical applications.\nWe therefore allow small direct effects."
    right = "The second column describes inference.\nWe report confidence sets for effects.\nThe data are observed in a panel."
    path=pipeline_config.paths.raw_pdfs/"example2020.pdf"
    with pymupdf.open() as doc:
        page=doc.new_page()
        page.insert_text((40,80),left,fontsize=10)
        page.insert_text((320,80),right,fontsize=10)
        original=page.get_text(sort=True)
        doc.save(path)
    convert_paper(row(),pipeline_config)
    pages=read_pages(pipeline_config.paths.text/"example2020.jsonl")
    assert pages[0]['text']==original
    quote=Evidence(quote="The exclusion restriction is often debatable in empirical applications.",page=1)
    assert not verify_evidence(quote,{1:original})[0].verified
    verified,audit=verify_evidence(quote,visible_pages(pages,10000))
    assert verified.verified and audit['reading_order']=='pdf_native'
    limited=visible_pages(pages,30)
    assert isinstance(limited[1],str) and len(limited[1])==30
    assert not verify_evidence(quote,limited)[0].verified


def test_reading_orders_are_not_concatenated_into_fabricated_passages():
    from p2c.extract.evidence import verify_evidence
    from p2c.schemas import Evidence
    quote=Evidence(quote='oranges bananas',page=1)
    assert not verify_evidence(quote,{1:['apples oranges','bananas pears']})[0].verified


def test_alternative_order_cannot_restore_removed_references():
    from p2c.extract.evidence import visible_pages
    text='Main body.\nReferences\nAn excluded citation.'
    page={'page':1,'text':text,'reference_spans':[[11,len(text)]],
          'verification_texts':['An excluded citation.']}
    assert visible_pages([page],1000)=={1:'Main body.\n'}


def test_font_control_codes_do_not_count_as_new_printable_text():
    from p2c.ingest.pdf2text import visible_glyphs
    assert visible_glyphs('The estimate\x02 is positive.')==visible_glyphs('The estimate is positive.')
    assert visible_glyphs('uhvxow')!=visible_glyphs('result')


def test_mixed_reference_page_retains_verified_body_reading_order():
    from p2c.extract.evidence import visible_pages,verify_evidence
    from p2c.schemas import Evidence
    body='Left first.\nRight first.\nLeft second.\nRight second.\n'
    text=body+'References\nAn excluded citation.'
    page={'page':1,'text':text,'reference_spans':[[len(body),len(text)]],
          'verification_texts':['Left first.\nLeft second.\nRight first.\nRight second.\n']}
    pages=visible_pages([page],1000)
    assert verify_evidence(Evidence(quote='Left first. Left second.',page=1),pages)[0].verified
    assert not verify_evidence(Evidence(quote='An excluded citation.',page=1),pages)[0].verified

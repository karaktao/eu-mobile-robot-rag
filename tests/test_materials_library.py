from datetime import date

from rag_app.config import Settings
from rag_app.corpus import material_row
from rag_app.coverage import reference_gap
from rag_app.retrieval import Retriever
from rag_app.schemas import Clause
from rag_app.service import AnswerService, reviewed_standard_lookup


def test_ocr_number_is_only_a_source_location(monkeypatch):
    row = {
        "record_id": "iso-3691-4-2023:p23:1",
        "source_type": "standard",
        "designation": "ISO 3691-4:2023",
        "language": "en",
        "title": "Emergency stop",
        "text": "Emergency stop requirements",
        "clause_id": None,
        "clause_hint": "4.8.1",
        "pdf_page": 23,
        "source_snapshot": ".local/originals/iso-3691-4-2023.pdf",
        "retrieval_role": "reference",
        "review_status": "pending",
    }
    clause = Clause.model_validate(material_row(row))
    retriever = Retriever([clause], 5)
    monkeypatch.setattr("rag_app.service.get_retriever", lambda *_: retriever)
    service = AnswerService(Settings("full", "api", "", 5))
    question = "What does ISO 3691-4:2023 §4.8.1 say?"
    result = service.answer(question)
    assert result.draft.status == "insufficient_evidence"
    assert not result.draft.claims
    assert result.evidence[0].hit.method == "related"
    assert result.evidence[0].clause.location == "PDF p. 23"
    assert not retriever.retrieve(question.replace("2023", "2020"))


def test_training_does_not_match_an_iso_edition():
    gap = reference_gap("What PL does EN ISO 13849-1:2023 require?", [], date(2026, 12, 13))
    assert "training slides" in gap.missing_information[0]
    assert "ISO 13849-1:2023" in gap.missing_information[0]


def test_reviewed_iso_lookup_requires_both_pages():
    def page(number):
        return Clause(
            act_id="ISO 3691-4:2023", scope_tag="standard", clause_id="4.8.2.1", title="Personnel detection",
            context=[], text=f"Reviewed content on {number}", language="en", source_snapshot="local.pdf",
            record_id=f"review:{number}", pdf_page=number, retrieval_role="reviewed_standard",
            review_status="reviewed",
        )

    question = "Quote ISO 3691-4:2023 clause 4.8.2.1"
    first, second = page(24), page(25)
    assert reviewed_standard_lookup(question, [first]) is None
    result = reviewed_standard_lookup(question, [second, first])
    assert [item.clause.pdf_page for item in result.evidence] == [24, 25]
    assert [claim.evidence_ids for claim in result.draft.claims] == [["S1"], ["S2"]]
    assert reviewed_standard_lookup(question.replace("2023", "2020"), [first, second]) is None
    assert reviewed_standard_lookup(question + " and 4.8.2.2", [first, second]) is None
    table_lookup = reviewed_standard_lookup(question + " performance level", [first, second])
    assert table_lookup.draft.status == "insufficient_evidence"
    assert table_lookup.evidence


def test_table_navigation_respects_item_ranges_and_edition():
    from rag_app.retrieval import table_pages
    iso = {"ISO 3691-4:2023"}
    assert table_pages("table 3 item 15", iso) == [32]
    assert table_pages("table a.1 case 10b", iso) == [51]
    assert table_pages("table a.2 case 6a", iso) == [54]
    assert table_pages("table 3 item 30", iso) == []
    assert table_pages("table 3", {"ISO 3691-4:2020"}) == []


def test_non_english_query_is_not_searched():
    service = AnswerService(Settings("extended", "ollama", "qwen3:4b", 5))
    assert service.retrieve("查询 2006/42/EC") == []
    answer = service.answer("查询 2006/42/EC")
    assert not answer.evidence and "English" in answer.draft.missing_information[0]


def test_review_catalogue_and_text_hashes_agree():
    from rag_app.review_hashes import TEXT_HASHES
    from rag_app.service import REVIEWED_PAGES
    assert set(TEXT_HASHES) == {
        f"iso-3691-4-2023:reviewed:{section}:p{page}"
        for section, pages in REVIEWED_PAGES["ISO 3691-4:2023"].items() for page in pages
    }


def test_full_local_reviews_when_available():
    import pytest
    from rag_app.corpus import CORPUS, load_corpus
    from rag_app.service import REVIEWED_PAGES
    if not (CORPUS / ".local/materials.jsonl").is_file():
        pytest.skip("Optional materials archive not installed")
    clauses = load_corpus("full")
    for section, pages in REVIEWED_PAGES["ISO 3691-4:2023"].items():
        query = f"ISO 3691-4:2023 §{section}"
        answer = reviewed_standard_lookup(query, clauses)
        assert answer and answer.draft.status == "answered"
        assert tuple(e.clause.pdf_page for e in answer.evidence) == pages
        partial = [c for c in clauses if c.pdf_page != pages[-1]]
        assert reviewed_standard_lookup(query, partial) is None
        assert reviewed_standard_lookup(query + " and IEC 62619", clauses) is None
    hazard = reviewed_standard_lookup("ISO 3691-4 §4.8.2.2", clauses)
    assert hazard.evidence[0].clause.text.count("A.1 and A.2") == 2
    assert "according to 4.7." in reviewed_standard_lookup("ISO 3691-4 §4.3", clauses).evidence[0].clause.text

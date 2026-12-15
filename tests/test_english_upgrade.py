"""Regression cases for the English-only retrieval and evidence boundary."""
from datetime import date

import pytest

from rag_app.config import Settings
from rag_app.corpus import CORPUS, eligible_language, load_corpus
from rag_app.coverage import reference_gap
from rag_app.references import requested_acts
from rag_app.retrieval import table_pages
from rag_app.service import AnswerService, REVIEWED_PAGES, reviewed_standard_lookup


@pytest.fixture(scope="module")
def english():
    return AnswerService(Settings("extended", "ollama", "", 5))


@pytest.fixture(scope="module")
def library():
    if not (CORPUS / ".local/materials.jsonl").exists():
        pytest.skip("Optional English library not installed")
    return load_corpus("full")


@pytest.mark.parametrize("edition", [":2020", "：2020", " (2020 edition)", "-2020", " edition 2020", " /2020"])
def test_explicit_edition_is_preserved(edition):
    assert requested_acts("ISO 3691-4" + edition + " clause 4.2") == {"ISO 3691-4:2020"}


@pytest.mark.parametrize("template", [
    "ISO 3691-4:2023 §{} and §99",
    "ISO 3691-4:2023 clause {} and 9.99",
    "ISO 3691-4:2023 clause {}. Supply our serial number.",
    "Does our truck pass ISO 3691-4:2023 clause {}?",
    "Is our AGV compliant with ISO 3691-4:2023 clause {}?",
    "ISO 3691-4 (2020 edition) clause {}",
    "Quote ISO 3691-4:2023 clauses {} through 6.1",
])
def test_unresolved_request_is_never_complete(library, template):
    for section in REVIEWED_PAGES["ISO 3691-4:2023"]:
        result = reviewed_standard_lookup(template.format(section), library)
        assert not result or result.draft.status == "insufficient_evidence"


def test_retrieval_corpus_has_no_translation_or_french_tail(library):
    assert all(c.language != "zh" for c in library)
    assert not eligible_language({"language": "en-fr", "pdf_page": 40})
    for clause in library:
        if clause.language == "en-fr":
            assert clause.pdf_page <= {"IEC 62443-4-2:2019": 94, "IEC 62443-3-2:2020": 33,
                                       "IEC 62619:2022": 38}[clause.act_id]


@pytest.mark.parametrize("phrase", ["table 3 item 24", "table 3 is item 24", "item 24 in table 3"])
def test_table_word_order(phrase):
    assert table_pages(phrase, {"ISO 3691-4"}) == [34]


@pytest.mark.parametrize("rating", ["48~96 V DC", "48/96 V DC", "48…96 V DC", "48-96 VDC",
                                    "48 V DC to 96 V DC", "48 through 96 V DC"])
def test_interval_is_not_a_single_rating(english, rating):
    draft = english.answer(f"Does 2014/35/EU apply to this battery rated {rating}?").draft
    assert draft.status == "needs_product_info" and not draft.claims


def test_separate_products(english):
    draft = english.answer("Does 2014/35/EU apply to my controller? Its rating is unknown. "
                           "A separate bench supply is rated 24 V DC.").draft
    assert draft.status == "needs_product_info" and not draft.claims


@pytest.mark.parametrize(("rating", "result"), [
    ("0.23 kV AC", "within"), ("74 V DC", "outside"), ("1.6 kV DC", "outside")])
def test_compare_stated_voltage(english, rating, result):
    draft = english.answer(f"Is {rating} within the voltage limits in Article 1 of 2014/35/EU?").draft
    assert draft.status == "answered" and f"is {result}" in draft.claims[0].text


def test_meter_exclusion_needs_correct_evidence(english):
    answer = english.answer("Does 2014/35/EU apply to a 230 V AC electricity meter? Check Annex II.")
    citations = {e.id: e.clause.clause_id for e in answer.evidence}
    assert answer.draft.status == "answered"
    assert any("electricity meters" in c.text and citations[c.evidence_ids[0]] == "Annex II"
               for c in answer.draft.claims)


@pytest.mark.parametrize(("day", "blocked"), [
    ("21/01/2027", True), ("21.01.2027", True), ("2027/01/21", True), ("01/21/2027", True),
    ("19/01/2027", False), ("19.01.2027", False), ("2027/01/19", False), ("01/19/2027", False),
    ("02/03/2026", True), ("31/02/2026", True)])
def test_numeric_date_handling(english, day, blocked):
    question = f"Can I rely only on 2006/42/EC when placing machinery on the market on {day}?"
    assert bool(reference_gap(question, english.retriever.by_key.values(), date(2026, 12, 13))) == blocked


def test_complete_product_statement_follows_question(english):
    draft = english.answer("Does Directive 2014/35/EU apply to our charger? "
                           "Its rated input is 230 V AC and its rated output is 24 V DC.").draft
    assert draft.status == "needs_product_info"
    assert "input rating of 230 V AC is within" in draft.claims[0].text
    assert "output rating of 24 V DC is outside" in draft.claims[1].text


def test_unanswered_second_act_cannot_be_marked_complete():
    class OneSource:
        def generate(self, messages, evidence_ids):
            import json
            return json.dumps({"passage_ids": evidence_ids[:1]})

    service = AnswerService(Settings("extended", "ollama", "", 5), OneSource())
    draft = service.answer("Compare 2014/30/EU Article 6 with 2014/35/EU Article 3.").draft
    assert draft.claims and draft.status == "insufficient_evidence"


def test_exact_sources_can_be_compared_without_a_model(library):
    service = AnswerService(Settings("full", "api", "", 5))
    answer = service.answer("Compare ISO 3691-4:2023 §4.8.1 with 2006/42/EC Annex I 1.2.4.3.")
    assert answer.draft.status == "insufficient_evidence"
    refs = {ref for claim in answer.draft.claims for ref in claim.evidence_ids}
    assert {e.clause.act_id for e in answer.evidence if e.id in refs} == {"ISO 3691-4:2023", "2006/42/EC"}


def test_missing_vector_service_falls_back_to_bm25(monkeypatch, english):
    import httpx

    class Offline:
        def scores(self, text):
            raise httpx.ConnectError("offline")

    monkeypatch.setattr(english.retriever, "semantic", Offline())
    monkeypatch.setattr(english.retriever, "mode", "Hybrid")
    assert english.retrieve("Where does 2006/42/EC address moving parts?")
    assert "BM25" in english.retriever.mode


def test_exact_search_ignores_embeddings(english, monkeypatch):
    class Reject:
        def scores(self, text):
            pytest.fail("Explicit provisions should bypass the embedding model")

    monkeypatch.setattr(english.retriever, "semantic", Reject())
    assert english.retrieve("2006/42/EC Annex I 1.2.4.3")[0].method == "exact"


def test_unsupported_product_and_range_are_not_silent(library):
    service = AnswerService(Settings("full", "api", "", 5))
    for question in ("Does our robot pass ISO 3691-4:2023 clause 4.8.1?",
                     "Under ISO 3691-4:2023 clause 4.2, what is our serial number?",
                     "Quote ISO 3691-4:2023 clauses 4.2 through 4.9 in full."):
        response = service.answer(question)
        assert response.draft.status == "insufficient_evidence"
        assert not response.draft.claims
        assert response.evidence and response.draft.missing_information


def test_multi_topic_legal_headings_survive_full_index(library):
    service = AnswerService(Settings("full", "ollama", "", 5))
    query = "Compare emergency stop and travelling function requirements for a mobile robot."
    answer = service.answer(query)
    assert answer.draft.status == "answered"
    assert {"Annex I 1.2.4.3", "Annex I 3.3.3"} <= {e.clause.clause_id for e in answer.evidence}
    assert "placement date" in answer.draft.message

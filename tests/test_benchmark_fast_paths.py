import json

import pytest

from rag_app.config import ROOT, Settings
from rag_app.service import AnswerService


class UnexpectedModel:
    def generate(self, messages, evidence_ids):
        pytest.fail("The explicit provision lookup should not call the model.")


def benchmark_case(case_id):
    with (ROOT / "eval" / "questions.jsonl").open(encoding="utf-8") as questions:
        return next(row for row in map(json.loads, questions) if row["id"] == case_id)


@pytest.mark.parametrize(("case_id", "key_phrases"), [
    ("Q03", (
        "removal of the plug is sufficient",
        "the plug remains removed",
        "any energy remaining or stored",
        "special steps must be taken to ensure operator safety",
    )),
    ("Q06", (
        "all hazards of an electrical nature",
        "The safety objectives set out",
        "governed solely by this Directive",
        "between 50 and 1 000 V for alternating current",
        "between 75 and 1 500 V for direct current",
        "other than the equipment and phenomena listed in Annex II",
    )),
])
def test_slow_benchmark_questions_use_original_paragraphs_without_model(case_id, key_phrases):
    case = benchmark_case(case_id)
    service = AnswerService(Settings("extended", "ollama", "qwen3:4b", 5), UnexpectedModel())

    answer = service.answer(case["question"])

    assert answer.draft.status == case["expected_status"]
    assert not answer.draft.missing_information
    assert set(case["required_clause_keys"]) <= {item.clause.key for item in answer.evidence}
    text = " ".join(claim.text for claim in answer.draft.claims)
    assert all(phrase in text for phrase in key_phrases)
    by_id = {item.id: item.clause for item in answer.evidence}
    for claim in answer.draft.claims:
        assert any(claim.text in by_id[ref].text for ref in claim.evidence_ids)


@pytest.mark.parametrize(("question", "unresolved_part", "retained_phrase"), [
    ("When is unplugging sufficient under Annex I 1.2.6, and how should remaining energy be handled under Annex I 1.6.3?",
     "When is unplugging sufficient under Annex I 1.2.6", "any energy remaining or stored"),
    (benchmark_case("Q06")["question"] + " What instructions must accompany a device?",
     "What instructions must accompany a device?", "governed solely by this Directive"),
])
def test_fast_path_does_not_replace_other_subquestions(question, unresolved_part, retained_phrase):
    class EvidenceGapModel:
        def generate(self, messages, evidence_ids):
            assert json.loads(messages[-1]["content"])["question"] == unresolved_part
            return '{"passage_ids":[]}'

    service = AnswerService(Settings("extended", "ollama", "qwen3:4b", 5), EvidenceGapModel())
    answer = service.answer(question)

    assert answer.draft.status == "insufficient_evidence"
    assert any(unresolved_part in message for message in answer.draft.missing_information)
    assert any(retained_phrase in claim.text for claim in answer.draft.claims)

import json
from datetime import date

import httpx
import pytest

from rag_app.config import ROOT, Settings
from rag_app.corpus import load_corpus
from rag_app.coverage import reference_gap
from rag_app.providers import ApiProvider, OllamaProvider
from rag_app.schemas import GenerationError
from rag_app.service import AnswerService, get_retriever, select_evidence


def test_corpus_profiles_and_same_name_clauses():
    core = load_corpus("machinery")
    extended = load_corpus("extended")
    assert len({clause.key for clause in core}) == 61
    assert len({clause.key for clause in extended}) == 75
    assert {clause.act_id for clause in extended if clause.clause_id == "Annex I 1"} == {
        "2014/30/EU", "2014/35/EU"
    }


def test_exact_references_resolve_to_named_act():
    retriever = get_retriever("extended", 5)
    hit = retriever.retrieve("What is the requirement in 2014/30/EU Annex I §1?")[0]
    assert (hit.method, hit.clause.act_id, hit.clause.clause_id) == ("exact", "2014/30/EU", "Annex I 1")
    hit = retriever.retrieve("2006/42/EC Annex I 3.3.3")[0]
    assert (hit.method, hit.clause.clause_id) == ("exact", "Annex I 3.3.3")


@pytest.mark.parametrize(("question", "clause_id"), [
    ("Does resetting an emergency stop restart machinery?", "Annex I 1.2.4.3"),
    ("What happens on absence or failure of a component of a protective device?", "Annex I 1.4.3"),
])
def test_english_safety_terms_find_provisions(question, clause_id):
    hit = get_retriever("extended", 5).retrieve(question)[0]
    assert (hit.clause.act_id, hit.clause.clause_id) == ("2006/42/EC", clause_id)


def test_voltage_scope_includes_explicit_exclusions_reference():
    retriever = get_retriever("extended", 5)
    hits = retriever.retrieve(
        "What AC and DC voltage ranges does Directive 2014/35/EU Article 1 specify and where can I check the exclusions?"
    )
    assert any(hit.clause.act_id == "2014/35/EU" and hit.clause.clause_id == "Annex II" for hit in hits)


def test_multi_act_question_keeps_same_numbered_clauses_in_their_own_act():
    retriever = get_retriever("extended", 5)
    hits = select_evidence(retriever.retrieve(
        "What does 2006/42/EC Annex I 1.5.1 require, and what is in 2014/35/EU Article 1?"
    ))
    assert {(hit.clause.act_id, hit.clause.clause_id) for hit in hits[:3]} == {
        ("2006/42/EC", "Annex I 1.5.1"), ("2014/35/EU", "Article 1"), ("2014/35/EU", "Annex II"),
    }


def model_response(reference="S1P1"):
    return json.dumps({
        "passage_ids": [reference],
    })


class FakeProvider:
    def __init__(self, content):
        self.content = content
        self.calls = 0

    def generate(self, messages, evidence_ids):
        self.calls += 1
        assert messages[0]["role"] == "system"
        return self.content


def test_service_resolves_valid_evidence_and_rejects_bad_reference():
    settings = Settings("extended", "ollama", "qwen3:4b", 5)
    question = "What does 2006/42/EC Annex I 3.3.3 require?"
    response = AnswerService(settings, FakeProvider(model_response())).answer(question)
    assert response.evidence[0].clause.clause_id == "Annex I 3.3.3"
    assert response.draft.claims[0].evidence_ids == ["S1"]
    assert response.draft.claims[0].text in response.evidence[0].clause.text
    with pytest.raises(GenerationError, match="unknown source passage identifier"):
        AnswerService(settings, FakeProvider(model_response("S99P1"))).answer(question)


def test_missing_law_does_not_call_model():
    provider = FakeProvider(model_response())
    settings = Settings("extended", "ollama", "qwen3:4b", 5)
    result = AnswerService(settings, provider).answer("What does Regulation (EU) 2023/1230 say?")
    assert result.draft.status == "insufficient_evidence"
    assert "2023/1230" in result.draft.missing_information[0]
    assert "https://eur-lex.europa.eu/eli/reg/2023/1230/en" in result.draft.missing_information[0]
    assert result.evidence == []
    assert provider.calls == 0


@pytest.mark.parametrize(("question", "expected"), [
    ("hello", "Hello!"),
    ("Please introduce yourself.", "I help you find"),
    ("Hi, how do I use this?", "I help you find"),
    ("Thank you!", "You're welcome"),
])
def test_basic_guidance_bypasses_regulatory_retrieval(question, expected, monkeypatch):
    settings = Settings("extended", "ollama", "qwen3:4b", 5)
    provider = FakeProvider(model_response())
    service = AnswerService(settings, provider)
    monkeypatch.setattr(service.retriever, "retrieve", lambda _: pytest.fail("Guidance must skip retrieval."))
    result = service.answer(question)
    assert result.draft.status == "guidance"
    assert expected in result.draft.message
    assert not result.draft.claims and not result.evidence and not result.candidates
    assert provider.calls == 0


def test_greeting_before_regulatory_question_uses_source():
    settings = Settings("extended", "ollama", "qwen3:4b", 5)
    answer = AnswerService(settings).answer(
        "Hello, under Directive 2006/42/EC Annex VII A, for how long must the technical file be available?"
    )
    assert answer.draft.status == "answered"
    assert "at least 10 years" in answer.draft.claims[0].text
    assert answer.evidence[0].clause.clause_id == "Annex VII A"


@pytest.mark.parametrize(("question", "expected"), [
    ("For a new warehouse AMR placed on the EU market on 1 March 2027, can the manufacturer rely on Directive 2006/42/EC Article 5?", "20 January 2027"),
    ("What machinery law applies to a new AMR sold in the EU in March 2027?", "20 January 2027"),
    ("What does Article 99 of Directive 2006/42/EC say about an AMR?", "article 99"),
    ("What does Article 1 say about scope?", "Specify the act"),
    ("What does Article 2 of Directive 2014/53/EU say?", "2014/53/EU"),
    ("Under ISO 3691-4, what maximum vehicle speed is permitted?", "ISO 3691-4"),
    ("Compare Directive 2006/42/EC Article 5 with 2023/1230 Article 54.", "2023/1230"),
])
def test_unsupported_and_ambiguous_questions_stop_before_generation(question, expected):
    provider = FakeProvider(model_response())
    settings = Settings("extended", "ollama", "qwen3:4b", 5)
    result = AnswerService(settings, provider).answer(question)
    assert result.draft.status == "insufficient_evidence"
    assert expected in result.draft.missing_information[0]
    assert result.draft.claims == []
    assert provider.calls == 0


def test_changeover_does_not_block_pre_changeover_historical_question():
    clauses = load_corpus("extended")
    question = "Could the manufacturer rely on Directive 2006/42/EC Article 5 for machinery placed on the market on 19 January 2027?"
    assert reference_gap(question, clauses, date(2026, 12, 4)) is None
    assert reference_gap(question.replace("19 January", "20 January"), clauses, date(2026, 12, 4))


@pytest.mark.parametrize(("rating", "result"), [
    ("48 V DC", "outside"), ("75 V DC", "within"), ("1 500 V DC", "within"),
    ("1.6 kV DC", "outside"), ("50 VAC", "within"), ("1,001 V AC", "outside"),
])
def test_low_voltage_scope_uses_deterministic_boundaries(rating, result):
    provider = FakeProvider(model_response())
    service = AnswerService(Settings("extended", "ollama", "qwen3:4b", 5), provider)
    answer = service.answer(
        f"A separately marketed charger is rated {rating} only. Is it in the voltage scope of 2014/35/EU Article 1?"
    )
    assert answer.draft.status == "answered"
    assert result in answer.draft.claims[0].text
    assert provider.calls == 0


def test_unknown_voltage_cannot_be_classified_outside_scope():
    provider = FakeProvider(model_response())
    service = AnswerService(Settings("extended", "ollama", "qwen3:4b", 5), provider)
    answer = service.answer(
        "Does Directive 2014/35/EU cover a separately marketed charger if its rated AC and DC voltages and any Annex II exclusion are unknown?"
    )
    assert answer.draft.status == "needs_product_info"
    assert answer.draft.claims == []
    assert provider.calls == 0


def test_voltage_range_is_not_treated_as_its_upper_endpoint():
    provider = FakeProvider(model_response())
    service = AnswerService(Settings("extended", "ollama", "qwen3:4b", 5), provider)
    answer = service.answer("Is this charger marked 48–96 V DC in the scope of 2014/35/EU Article 1?")
    assert answer.draft.status == "needs_product_info"
    assert not answer.draft.claims
    assert provider.calls == 0


@pytest.mark.parametrize("rating", ["input rated 230 V AC and output rated 48 V DC", "230 VAC input and 48 VDC output"])
def test_input_and_output_are_compared_separately(rating):
    provider = FakeProvider(model_response())
    service = AnswerService(Settings("extended", "ollama", "qwen3:4b", 5), provider)
    answer = service.answer(
        f"My separately marketed charger has {rating}. Is it outside Directive 2014/35/EU based on the output?"
    )
    assert answer.draft.status == "needs_product_info"
    text = " ".join(claim.text for claim in answer.draft.claims)
    assert "input rating of 230 V AC is within" in text
    assert "output rating of 48 V DC is outside" in text
    assert "output rating alone does not establish" in text
    assert "Annex II exclusion" in answer.draft.missing_information[0]
    assert provider.calls == 0


def test_output_only_does_not_determine_charger_scope():
    service = AnswerService(Settings("extended", "ollama", "qwen3:4b", 5), FakeProvider(model_response()))
    answer = service.answer("Is this charger outside 2014/35/EU because its output is 24 V DC?")
    assert answer.draft.status == "needs_product_info"
    assert "output rating of 24 V DC is outside" in answer.draft.claims[0].text
    assert "input voltage" in answer.draft.missing_information[0]


@pytest.mark.parametrize(("description", "expected"), [
    ("intended for explosive atmospheres", "answered"),
    ("not designed for an explosive atmosphere", "needs_product_info"),
    ("that might be intended for an explosive atmosphere", "needs_product_info"),
])
def test_lvd_exclusion_requires_a_stated_use_and_annex_ii(description, expected):
    provider = FakeProvider(model_response())
    service = AnswerService(Settings("extended", "ollama", "qwen3:4b", 5), provider)
    answer = service.answer(f"Does 2014/35/EU apply to this electrical device rated 820 V DC {description}?")
    assert answer.draft.status == expected
    assert "820 V DC is within" in answer.draft.claims[0].text
    cited = {item.id: item.clause.clause_id for item in answer.evidence}
    if expected == "answered":
        assert "That exclusion applies" in answer.draft.claims[1].text
        assert cited[answer.draft.claims[1].evidence_ids[0]] == "Annex II"
    else:
        assert len(answer.draft.claims) == 1
        assert answer.draft.missing_information
    assert provider.calls == 0


@pytest.mark.parametrize(("question", "expected"), [
    ("Under Article 1 of 2014/35/EU and Article 6 of 2014/30/EU, what are their respective requirements?",
     {("2014/35/EU", "Article 1"), ("2014/30/EU", "Article 6")}),
    ("What do Article 6 of 2014/30/EU and Article 1 of 2014/35/EU say?",
     {("2014/35/EU", "Article 1"), ("2014/30/EU", "Article 6")}),
    ("Under Directive 2006/42/EC Annex VII, Part A, what is the retention period?",
     {("2006/42/EC", "Annex VII A")}),
    ("If someone unlocks an e-stop, may the device itself start moving again?",
     {("2006/42/EC", "Annex I 1.2.4.3")}),
    ("In what order should a machine designer apply inherent safety, guards and warnings about remaining risks?",
     {("2006/42/EC", "Annex I 1.1.2")}),
])
def test_regression_evidence_survives_selection(question, expected):
    hits = select_evidence(get_retriever("extended", 5).retrieve(question))
    assert expected <= {(hit.clause.act_id, hit.clause.clause_id) for hit in hits}


def test_cross_reference_answer_uses_the_retention_provision():
    provider = FakeProvider(model_response())
    service = AnswerService(Settings("extended", "ollama", "qwen3:4b", 5), provider)
    answer = service.answer(
        "Directive 2006/42/EC Article 5 requires a technical file. For how many years must that file be made available to authorities?"
    )
    claim = answer.draft.claims[0]
    source = next(item.clause for item in answer.evidence if item.id in claim.evidence_ids)
    assert source.clause_id == "Annex VII A"
    assert "at least 10 years" in claim.text and "last unit produced" in claim.text
    assert provider.calls == 0


def test_travelling_exception_and_automatic_stop_are_preserved():
    provider = FakeProvider(model_response())
    service = AnswerService(Settings("extended", "ollama", "qwen3:4b", 5), provider)
    answer = service.answer(
        "For a remote-controlled warehouse AMR, when the validation signal times out, what must happen? Does the ordinary machinery stopping requirement in section 1.2.4 apply to travelling?"
    )
    text = " ".join(claim.text for claim in answer.draft.claims)
    assert "automatically and immediately" in text
    assert "Section 1.2.4 does not apply to the travelling function" in text
    assert provider.calls == 0


@pytest.mark.parametrize("question", [
    "How do the emergency stop rules and travelling function requirements differ for a warehouse AMR?",
    "Compare the emergency-stop rules with the stopping requirements for travel on a warehouse AMR.",
    "For a warehouse AMR, what distinguishes the travel function from the general e-stop rules?",
])
def test_travel_and_emergency_stop_comparison_includes_safeguards_and_reset(question):
    provider = FakeProvider(model_response())
    service = AnswerService(Settings("extended", "ollama", "qwen3:4b", 5), provider)
    answer = service.answer(question)
    text = " ".join(claim.text for claim in answer.draft.claims)
    assert answer.draft.status == "answered"
    assert "Section 1.2.4 does not apply to the travelling function" in text
    assert "The following exceptions apply:" in text
    assert "must not restart the machinery but only permit restarting" in text
    assert "back-up to other safeguarding measures" in text
    assert provider.calls == 0


def test_travel_and_emergency_stop_comparison_reports_missing_evidence():
    provider = FakeProvider(model_response())
    service = AnswerService(Settings("extended", "ollama", "qwen3:4b", 5), provider)
    question = "How do the emergency stop rules and travelling function requirements differ for a warehouse AMR?"
    candidates = [hit for hit in service.retrieve(question) if hit.clause.clause_id != "Annex I 1.2.4.3"]
    answer = service.answer(question, candidates=candidates)
    assert answer.draft.status == "insufficient_evidence"
    assert any("Section 1.2.4 does not apply to the travelling function" in claim.text for claim in answer.draft.claims)
    assert any("restarts the machinery" in item for item in answer.draft.missing_information)
    assert any("other safeguards" in item for item in answer.draft.missing_information)
    assert provider.calls == 0


def test_fixed_installation_link_survives_small_retrieval_limit():
    hits = get_retriever("extended", 1).retrieve("2014/30/EU Article 19(1)")
    assert [(hit.clause.clause_id, hit.method) for hit in hits] == [
        ("Article 19(1)", "exact"), ("Annex I 2", "related"),
    ]


def test_targeted_emergency_stop_addresses_restart_and_guarding():
    provider = FakeProvider(model_response())
    service = AnswerService(Settings("extended", "ollama", "qwen3:4b", 5), provider)
    answer = service.answer("Will unlocking the emergency stop restart the machine, or are safeguards still required?")
    assert answer.draft.status == "answered"
    assert len(answer.draft.claims) == 2
    assert "must not restart" in answer.draft.claims[0].text
    assert "back-up to other safeguarding measures" in answer.draft.claims[1].text
    assert provider.calls == 0


def test_compound_question_reports_an_uncovered_part_without_dropping_the_answer():
    class FocusProvider:
        def __init__(self):
            self.questions = []

        def generate(self, messages, evidence_ids):
            request = json.loads(messages[-1]["content"])
            self.questions.append(request["question"])
            assert request["context"] == question
            return model_response() if len(self.questions) == 1 else '{"passage_ids":[]}'

    question = "What does Article 16 of Directive 2006/42/EC require, and what is in its Article 7?"
    provider = FocusProvider()
    answer = AnswerService(Settings("extended", "ollama", "qwen3:4b", 5), provider).answer(question)
    assert provider.questions == [
        "What does Article 16 of Directive 2006/42/EC require", "what is in its Article 7?",
    ]
    assert answer.draft.status == "insufficient_evidence"
    assert len(answer.draft.claims) == 1
    assert "what is in its Article 7" in answer.draft.missing_information[0]


def test_direct_lookup_scopes_model_input_to_its_named_provision():
    class ScopedProvider:
        def generate(self, messages, evidence_ids):
            payload = json.loads(messages[-1]["content"])
            assert {item["clause"] for item in payload["passages"]} == {"Article 7"}
            return model_response("S1P2")

    answer = AnswerService(Settings("extended", "ollama", "qwen3:4b", 5), ScopedProvider()).answer(
        "Under 2006/42/EC Article 7(2), which essential requirements does a harmonised standard cover?"
    )
    assert "covered by such a harmonised standard" in answer.draft.claims[0].text


def test_model_cannot_publish_generated_prose_with_valid_passage_id():
    response = json.loads(model_response())
    response["claims"] = [{"text": "An unrelated, fabricated legal assertion.", "evidence_ids": ["S1"]}]
    service = AnswerService(Settings("extended", "ollama", "qwen3:4b", 5), FakeProvider(json.dumps(response)))
    with pytest.raises(GenerationError, match="invalid source selection"):
        service.answer("What does 2006/42/EC Article 16 say?")


def test_invalid_app_configuration_is_reported_without_traceback(monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("TOP_K", "bad")
    app = AppTest.from_file(ROOT / "app.py", default_timeout=15).run()
    assert not app.exception
    assert "TOP_K must be an integer" in app.error[0].value


@pytest.mark.parametrize("backend", ["api", "ollama"])
def test_provider_http_contract(backend, monkeypatch):
    client = httpx.Client

    def handle(request):
        body = json.loads(request.content)
        assert not body["stream"]
        if backend == "api":
            assert request.url.path == "/v1/chat/completions"
            assert request.headers["authorization"] == "Bearer fixture-key"
            schema = body["response_format"]["json_schema"]["schema"]
            assert schema["type"] == "object"
            assert schema["properties"]["passage_ids"]["items"]["enum"] == ["S1P1"]
            return httpx.Response(200, json={"choices": [{"message": {"content": model_response()}}]})
        assert request.url.host == "127.0.0.1"
        assert request.url.path == "/api/chat"
        assert body["format"]["type"] == "object"
        return httpx.Response(200, json={"message": {"content": model_response()}})

    monkeypatch.setattr(httpx, "Client", lambda **kwargs: client(
        transport=httpx.MockTransport(handle), **kwargs
    ))
    monkeypatch.setenv("API_BASE_URL", "https://example.test/v1")
    monkeypatch.setenv("API_KEY", "fixture-key")
    monkeypatch.setenv("API_JSON_MODE", "schema")
    provider = ApiProvider("test") if backend == "api" else OllamaProvider("qwen3:4b")
    assert json.loads(provider.generate([], ["S1P1"]))["passage_ids"] == ["S1P1"]

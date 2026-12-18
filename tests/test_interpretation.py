import json
from unittest.mock import Mock

from rag_app.cloud import search
from rag_app.interpretation import interpret
from rag_app.schemas import GenerationError

QUESTION = "What standards must be met before robots can be put into the European market?"


def test_market_partial_and_numeric_checks():
    draft, hits, _ = search(QUESTION)
    assert hits[0].clause.clause_id == "Article 5"
    assert hits[3].clause.clause_id == "Article 7"
    call = Mock(side_effect=[
        json.dumps(dict(direct=[
            dict(text="The applicable requirements must be met.", sources=["S1"]),
            dict(text="Use standard 999999.", sources=["S1"]),
            dict(text="An unlisted source.", sources=["S99"])],
            interpretation=[dict(text="Article 7 addresses presumption of conformity.", sources=["S4"]),
                            dict(text="This robot is approved.", sources=["S4"])],
            clarify=["Which operating environment?", "Unverified."])),
        json.dumps(dict(keep=[0, 1], complete=False, safe_together=True, clarify=[0],
                        support={"0":{"S1":"relevant essential health and safety requirements"},
                                 "1":{"S4":"Member States shall regard machinery"}}))])
    result = interpret(QUESTION, draft, hits, call)
    assert result.partial and len(result.direct) == len(result.interpretation) == 1
    assert result.interpretation[0].sources == ["S4"]
    assert result.clarify == ["Which operating environment?"]
    assert len(json.loads(call.call_args.args[0][1]["content"])["points"]) == 3


def test_missing_and_service_failure():
    draft, hits, _ = search(QUESTION)
    chat = Mock(side_effect=GenerationError("HTTP 401 secret"))
    out = interpret(QUESTION, draft, hits, chat)
    assert out.partial and "Rule-based" in out.notice and "secret" not in out.notice
    assert out.direct and out.interpretation and out.clarify
    assert not interpret(QUESTION, draft, hits[:2], chat).direct
    q = "What does Article 51 of Regulation (EU) 2023/1230 require?"
    d, h, _ = search(q)
    out = interpret(q, d, h, chat)
    assert not out.direct and out.clarify and chat.call_count == 2


def test_product_gap_is_preserved():
    question = ("Does Directive 2014/35/EU cover a separately marketed charger if its rated AC "
                "and DC voltages and any Annex II exclusion are unknown?")
    d, h, _ = search(question)
    assert d.status == "needs_product_info"
    call = Mock(side_effect=[
        json.dumps(dict(direct=[dict(text="Coverage depends on rated voltage.", sources=["S1", "S2"])],
                        interpretation=[], clarify=[])),
        json.dumps(dict(keep=[0], complete=False, safe_together=True, clarify=[],
                        support={"0":{"S1":"Electrical equipment for use","S2":"with a voltage rating"}}))])
    result = interpret(question, d, h, call)
    assert result.direct and result.partial and result.clarify == d.missing_information


def test_unsafe_partial_is_withheld():
    d, h, _ = search(QUESTION)
    call = Mock(side_effect=[
        json.dumps(dict(direct=[dict(text="Any product can be approved.", sources=["S1"])],
                        interpretation=[], clarify=[])),
        json.dumps(dict(keep=[0], complete=False, safe_together=False, clarify=[], support={}))])
    assert not interpret(QUESTION, d, h, call).direct


def test_invalid_model_output_never_becomes_a_model_answer():
    draft, hits, _ = search(QUESTION)
    for output in ("not JSON", '{"direct": "invented"}'):
        result = interpret(QUESTION, draft, hits, Mock(return_value=output))
        assert result.direct and "Rule-based" in result.notice
        assert not interpret(QUESTION, draft, hits[:1], Mock(return_value=output)).direct


def test_rephrased_and_out_of_scope_questions():
    for q, term in [
        ("Who must act under Article 5 before machinery enters the market?", "manufacturer"),
        ("How should a risk assessment account for reasonably foreseeable misuse?", "misuse"),
        ("What are the rated voltage ranges for 2014/35/EU Article 1?", "1,500"),
    ]:
        d, h, _ = search(q)
        result = interpret(q, d, h, None)
        assert any(term in p.text.lower() for p in result.direct), q
    d, h, _ = search(QUESTION)
    result = interpret("What is my robot's approval number?", None, h, None)
    assert not result.direct
    result = interpret("Who must act before placing partly completed machinery on the market?", None, h, None)
    assert not result.direct


def test_unattended_machine_synonyms():
    d, h, _ = search("How must an unattended machine alert people if it malfunctions?")
    assert h[0].clause.clause_id == "Annex I 1.7.1.2"


def test_quotes_must_match_the_cited_evidence():
    d, h, _ = search(QUESTION)
    for spans in ({"S4":"Before placing machinery on the market"},
                  {"S1":"fictional approval for all robots"}, {}):
        call = Mock(side_effect=[
            json.dumps(dict(direct=[dict(text="Any product can be approved.", sources=["S1"])],
                            interpretation=[], clarify=[])),
            json.dumps(dict(keep=[0], complete=True, safe_together=True, clarify=[], support={"0":spans}))])
        r = interpret(QUESTION, d, h, call)
        assert "citation" in r.notice and "Rule-based" in r.notice
        assert all("approved" not in p.text for p in r.direct)


def test_exclusion_qualifiers_and_legal_locators():
    from rag_app.answer_checks import references_match, scope_matches
    ref = [{"act":"2014/35/EU","provision":"Annex II","text":"Electrical parts for goods and passenger lifts"}]
    assert not scope_matches("Goods and passenger lifts are excluded.", ref)
    assert scope_matches("Electrical parts for goods and passenger lifts are excluded.", ref)
    assert not scope_matches("All specialised ship equipment is excluded.", ref)
    assert not references_match("Article 2 excludes lifts.", ref)
    assert not references_match("Annex I sets out exclusions.", ref)
    assert not scope_matches("Each duty has an annex.", ref)


def test_incomplete_reviewed_drafts():
    from rag_app.answer_checks import coverage_gap
    from rag_app.interpretation import Point
    for locator, question, answer in [
        ("Annex I General Principles", "How does risk assessment work?", "Consider intended use and misuse."),
        ("Annex I 1.5.1", "How are electrical hazards assessed?", "Machinery rules govern conformity."),
        ("Annex VII A", "How long is retention?", "Keep files for 10 years.")]:
        assert coverage_gap(question, [Point(text=answer, sources=["S1"])],
                            {"S1":dict(act="2006/42/EC", provision=locator)})

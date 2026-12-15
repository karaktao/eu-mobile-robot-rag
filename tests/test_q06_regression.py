from streamlit.testing.v1 import AppTest

from rag_app.config import ROOT
from rag_app.corpus import load_corpus
from rag_app.schemas import Answer, Claim, Draft, Evidence, Hit
from rag_app.service import AnswerService


def test_voltage_scope_result_links_to_the_complete_exclusions(monkeypatch):
    provisions = {
        clause.clause_id: clause for clause in load_corpus("extended")
        if clause.act_id == "2014/35/EU"
    }
    scope = provisions["Article 1"]
    exclusions = provisions["Annex II"]
    quote = next(line for line in scope.text.splitlines() if "voltage rating" in line)
    answer = Answer(
        draft=Draft(
            status="answered", claims=[Claim(text=quote, evidence_ids=["S1"])],
            missing_information=[],
        ),
        candidates=[],
        evidence=[Evidence("S1", Hit(scope, "exact")), Evidence("S2", Hit(exclusions, "related"))],
    )
    monkeypatch.setattr(AnswerService, "answer", lambda self, question: answer)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    app.button(key="example_Q06").click().run()

    assert not app.exception
    assert app.session_state["source_choice"] == "S1"
    result = next(node.value for node in app.get("html") if 'class="rag-answer-copy"' in node.value)
    assert quote in result
    assert "Electrical equipment for radiology and medical purposes" not in result

    app.button(key="related_0_S2").click().run()

    assert not app.exception
    assert app.session_state["source_choice"] == "S2"
    source = next(node.value for node in app.get("html") if 'class="rag-source-text"' in node.value)
    assert "Electrical equipment for radiology and medical purposes" in source

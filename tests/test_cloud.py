import json
from unittest.mock import patch

import pytest
from streamlit.testing.v1 import AppTest

from rag_app import cloud
from rag_app.config import ROOT
from rag_app.schemas import GenerationError


def test_public_questions(monkeypatch):
    monkeypatch.delenv("OPENCODE_API_KEY", raising=False)
    with patch.object(cloud, "response_json", side_effect=AssertionError("Unexpected network call")):
        app = AppTest.from_file(str(ROOT / "cloud_app.py"), default_timeout=45).run()
        app.radio[0].set_value("Sources only").run()
        for case in map(json.loads, (ROOT / "eval/questions.jsonl").read_text(encoding="utf-8-sig").splitlines()):
            app.button(key=case["id"]).click().run()
            assert not app.exception and not app.error
            q, draft, hits, mode = app.session_state.result
            assert q == case["question"]
            assert set(case["required_clause_keys"]) <= {h.clause.key for h in hits}
            if case["id"] in {"Q09", "Q10"}:
                assert draft.status == case["expected_status"]
            if case["id"] == "Q04":
                assert draft.claims
            print(case["id"], mode, len(hits))


def test_optional_selection(monkeypatch):
    monkeypatch.setenv("OPENCODE_API_KEY", "test-only")
    with patch.object(cloud, "response_json", return_value={"answers": {"p0": {"value": True}}}):
        assert json.loads(cloud.Selector(True).generate([{"content": "test"}], ["A"])) == {"passage_ids": ["A"]}
    with patch.object(cloud, "response_json", return_value={"answers": {"p0": "wrong"}}):
        with pytest.raises(GenerationError):
            cloud.Selector(True).generate([{"content": "test"}], ["A"])
    with patch.object(cloud, "response_json", side_effect=GenerationError("Model service returned HTTP 401.")):
        q = json.loads((ROOT / "eval/questions.jsonl").read_text(encoding="utf-8-sig").splitlines()[1])["question"]
        draft, hits, mode = cloud.search(q, True)
        assert draft is None and hits and "HTTP 401" in mode


def test_jev_probabilities_and_compound_query(monkeypatch):
    monkeypatch.setenv("OPENCODE_API_KEY", "test-only")

    def fake(url, payload, headers, **kwargs):
        return {"answers": {key: {"noul": 0.99 if key == "p0" else 0.02}
                            for key in payload["questions"]}}

    with patch.object(cloud, "response_json", side_effect=fake) as api:
        q = json.loads((ROOT / "eval/questions.jsonl").read_text(encoding="utf-8-sig").splitlines()[7])["question"]
        draft, hits, mode = cloud.search(q, True)
        assert mode == "OpenCode Go" and draft and hits and api.call_count == 2
    with patch.object(cloud, "response_json", return_value={"answers": {"p0": {"noul": 1.1}}}):
        with pytest.raises(GenerationError):
            cloud.Selector(True).generate([{"content": "test"}], ["A"])


def test_summary_ui(monkeypatch):
    monkeypatch.setenv("OPENCODE_API_KEY", "test-only")
    sentence = "Keep the technical file available for at least 10 years after manufacture, from the last unit for series production."
    replies = iter([{"direct": [{"text": sentence, "sources": ["S1"]}], "interpretation": [], "clarify": []},
                    {"keep": [0], "complete": True, "safe_together": True, "clarify": [],
                     "support":{"0":{"S1":"at least 10 years following"}}}])

    def fake(url, payload, headers, **kw):
        assert url.endswith("/chat/completions") and headers["x-opencode-session"]
        return {"choices": [{"message": {"content": json.dumps(next(replies))}}]}

    with patch.object(cloud, "response_json", side_effect=fake) as api:
        app = AppTest.from_file(str(ROOT / "cloud_app.py"), default_timeout=45).run()
        app.radio[0].set_value("Answer & interpretation").run()
        app.button(key="Q04").click().run()
        assert not app.exception and api.call_count == 2
        assert app.session_state.interpretation.direct and not app.session_state.interpretation.notice
        app.run()
        assert api.call_count == 2
        app.button(key="Q10").click().run()
        assert not app.exception and not bool(app.session_state.interpretation.direct)


def test_local_key_and_result_switch(monkeypatch):
    monkeypatch.setenv("OPENCODE_API_KEY", "configured-test")
    with patch.object(cloud, "response_json", side_effect=GenerationError("HTTP 401")) as api:
        app = AppTest.from_file(str(ROOT / "cloud_app.py"), default_timeout=45).run()
        assert not app.text_input
        assert all("OpenCode Go settings" not in item.label for item in app.expander)
        app.button(key="market").click().run()
        assert not app.exception and api.call_args.args[2]["Authorization"] == "Bearer configured-test"
        assert "401" in app.session_state.interpretation.notice and not app.text_input
        app.radio[0].set_value("Sources only").run()
        assert not any(h.value == "Direct answer" for h in app.subheader)
        app.radio[0].set_value("Answer & interpretation").run()
        assert any(h.value == "Direct answer" for h in app.subheader)
        assert api.call_count == 1


def test_public_answers_without_provider(monkeypatch):
    monkeypatch.delenv("OPENCODE_API_KEY", raising=False)
    app = AppTest.from_file(str(ROOT / "cloud_app.py"), default_timeout=45).run()
    cases = (ROOT / "eval/questions.jsonl").read_text(encoding="utf-8-sig").splitlines()
    for row in map(json.loads, cases):
        app.button(key=row["id"]).click().run()
        assert not app.exception
        result = app.session_state.interpretation
        _, _, hits, _ = app.session_state.result
        if row["expected_status"] == "insufficient_evidence":
            assert result.clarify and not result.direct
            continue
        assert result.direct and result.interpretation and "Rule-based" in result.notice
        keys = {hits[int(ref[1:])-1].clause.key for point in result.direct + result.interpretation
                for ref in point.sources}
        assert set(row["required_clause_keys"]) <= keys
        assert bool(result.clarify) == (row["expected_status"] == "needs_product_info")


def test_consecutive_answers_and_provider_errors(monkeypatch):
    monkeypatch.setenv("OPENCODE_API_KEY", "test-only")
    from rag_app.interpretation import Proposal, Review
    reply = {"choices": [{"message": {"content": "ok"}}]}
    with patch.object(cloud, "response_json", return_value=reply) as api:
        for i in range(20):
            for schema in (Proposal, Review):
                assert cloud.chat([], schema, session_id=str(i % 2)) == "ok"
        assert api.call_count == 40

    failures = [GenerationError("HTTP 401"), GenerationError("HTTP 429")]
    with patch.object(cloud, "response_json", side_effect=failures) as api:
        app = AppTest.from_file(str(ROOT / "cloud_app.py"), default_timeout=45).run()
        for code in ("401", "429"):
            app.button(key="Q01").click().run()
            assert not app.exception
            assert code in app.session_state.interpretation.notice
            assert app.session_state.interpretation.direct
        assert api.call_count == 2

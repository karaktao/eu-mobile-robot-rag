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
    monkeypatch.setattr(cloud, "_calls", cloud.deque())
    with patch.object(cloud, "response_json", return_value={"answers": {"p0": {"value": True}}}):
        assert json.loads(cloud.Selector(True).generate([{"content": "test"}], ["A"])) == {"passage_ids": ["A"]}
    with patch.object(cloud, "response_json", return_value={"answers": {"p0": "wrong"}}):
        with pytest.raises(GenerationError):
            cloud.Selector(True).generate([{"content": "test"}], ["A"])
    with patch.object(cloud, "response_json", side_effect=GenerationError("401")):
        q = json.loads((ROOT / "eval/questions.jsonl").read_text(encoding="utf-8-sig").splitlines()[1])["question"]
        draft, hits, mode = cloud.search(q, True)
        assert draft is None and hits and "unavailable" in mode
    with pytest.raises(GenerationError):
        cloud.reserve_call()

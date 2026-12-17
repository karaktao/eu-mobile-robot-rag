import json
from types import SimpleNamespace

import pytest

from rag_app.grounded import synthesize
from rag_app.schemas import Claim, Draft, GenerationError


def run(text="Keep the file available for at least 10 years.", ids=(1,), supported=True,
        role="evidence", status="answered", missing=None, complete=True):
    clause = SimpleNamespace(retrieval_role=role, act_id="test", clause_id="A",
                             version_date=None, version="1")
    draft = Draft(status=status, missing_information=missing or [],
                  claims=[Claim(text="The file must be available for at least 10 years.", evidence_ids=["S1"])])

    def chat(messages, schema):
        if role != "evidence" or status != "answered" or missing:
            pytest.fail("Ineligible evidence sent to generator")
        if text == "timeout":
            raise GenerationError("private error details")
        if text == "invalid":
            return "{}"
        if schema.__name__ == "Review":
            return json.dumps(dict(supported=supported, complete=complete))
        return json.dumps({"sentences": [{"text": text, "passages": ids}]})

    return synthesize("How long?", draft, {"S1": clause}, chat)


def test_supported():
    assert run() == ([("Keep the file available for at least 10 years.", ["S1"])], "")


@pytest.mark.parametrize("kwargs", [
    dict(text="Keep the file for 5 years."), dict(ids=[2]), dict(ids=[True]), dict(ids=[]),
    dict(supported=False), dict(complete=False), dict(text="invalid"), dict(text="timeout"),
    dict(role="reference"), dict(status="insufficient_evidence"), dict(status="needs_product_info"),
    dict(missing=["edition"]), dict(text="Follow [S99] instead."),
])
def test_withhold(kwargs):
    rows, notice = run(**kwargs)
    assert not rows and "private" not in notice

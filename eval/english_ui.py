"""Run the paired English prompts in Streamlit. Store results only in a private location."""
import argparse
import html
import json
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from rag_app.config import ROOT
from rag_app.providers import OllamaProvider


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--question", action="append", help="Repeat to select specific IDs.")
    args = parser.parse_args()
    questions = dict(line.split("|", 1) for line in Path(__file__).with_suffix(".txt")
                     .read_text(encoding="utf-8-sig").splitlines())
    if args.question:
        questions = {key: questions[key] for key in args.question}
    original = OllamaProvider.generate
    calls = []

    def logged(provider, messages, evidence_ids):
        calls.append(provider.model)
        return original(provider, messages, evidence_ids)

    env = {"CORPUS_PROFILE": "full", "LLM_BACKEND": "ollama", "LLM_MODEL": "qwen3:4b",
           "TOP_K": "5", "RAG_SEARCH": "hybrid"}
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with (patch.dict("os.environ", env), patch.object(OllamaProvider, "generate", logged),
          args.output.open("x", encoding="utf-8") as out):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=300).run()
        for key, question in questions.items():
            calls.clear()
            start = perf_counter()
            app.text_input[0].set_value(question)
            next(b for b in app.button if b.label == "Search").click().run()
            assert not app.exception and not app.error, (key, app.exception, app.error)
            profile, answer = app.session_state["response"]
            assert profile == "full" and app.session_state["submitted_question"] == question
            evidence = {e.id: e.clause for e in answer.evidence}
            visible = " ".join(html.unescape(str(x.proto.body)) for x in app.get("html"))
            for claim in answer.draft.claims:
                assert claim.text in visible and set(claim.evidence_ids) <= evidence.keys(), key
            row = dict(id=key, question=question, profile=profile, calls=calls,
                       seconds=round(perf_counter() - start, 3), **answer.draft.model_dump(),
                       sources={k: [c.act_id, c.location, c.title, c.key] for k, c in evidence.items()})
            print(json.dumps(row, ensure_ascii=False), file=out, flush=True)
            print(key, answer.draft.status, row["seconds"], flush=True)


if __name__ == "__main__":
    main()

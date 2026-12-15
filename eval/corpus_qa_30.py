"""Submit the 30 corpus QA cases through the Streamlit search form."""

import argparse
import json
import os
from pathlib import Path
from time import perf_counter

from streamlit.testing.v1 import AppTest

from rag_app.config import ROOT, Settings
from rag_app.corpus import load_corpus
from rag_app.prompts import PROMPT_VERSION


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="A new JSONL output file.")
    parser.add_argument("--english-only", action="store_true", help="Skip the four Chinese probes.")
    parser.add_argument("--question", action="append", help="Case ID. Repeat to select more than one.")
    parser.add_argument("--model", default="qwen3:4b")
    args = parser.parse_args()
    os.environ.update(CORPUS_PROFILE="extended", LLM_BACKEND="ollama", LLM_MODEL=args.model, TOP_K="5")
    settings = Settings.from_env()
    dataset = ROOT / "eval" / "corpus-qa-30.jsonl"
    cases = [json.loads(line) for line in dataset.read_text(encoding="utf-8-sig").splitlines()]
    if args.question:
        by_id = {case["id"]: case for case in cases}
        cases = [by_id[case_id] for case_id in args.question]
    cases = [case for case in cases if case["group"] != "zh"]
    clauses = {clause.key: clause for clause in load_corpus(settings.profile)}
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=270).run()
    with args.output.open("x", encoding="utf-8") as output:
        for case in cases:
            row = {
                **case,
                "reference_urls": [str(clauses[key].source_url) for key in case["required_clause_keys"]],
                "profile": settings.profile,
                "backend": settings.backend,
                "model": settings.model,
                "top_k": settings.top_k,
                "prompt_version": PROMPT_VERSION,
            }
            start = perf_counter()
            app.text_input(key="question_text").set_value(case["question"])
            next(button for button in app.button if button.label == "Search").click().run()
            row["ui_headings"] = [node.value for node in app.subheader]
            row["ui_errors"] = [node.value for node in [*app.error, *app.exception]]
            if not row["ui_errors"]:
                assert app.session_state["submitted_question"] == case["question"]
                profile, answer = app.session_state["response"]
                assert profile == settings.profile
                row["draft"] = answer.draft.model_dump(mode="json")
                row["candidates"] = [
                    {"key": hit.clause.key, "method": hit.method} for hit in answer.candidates
                ]
                row["evidence"] = {
                    item.id: {"key": item.clause.key, "url": str(item.clause.source_url)}
                    for item in answer.evidence
                }
                row["ui_source_buttons"] = [
                    button.key for button in app.button if button.key and button.key.startswith("cite_")
                ]
            row["seconds"] = round(perf_counter() - start, 3)
            output.write(json.dumps(row, ensure_ascii=False) + "\n")
            output.flush()
            status = row.get("draft", {}).get("status", "UI error")
            print(f"{case['id']}  {status}  {row['seconds']}s", flush=True)


if __name__ == "__main__":
    main()

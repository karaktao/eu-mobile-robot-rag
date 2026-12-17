"""Replay public evidence. Use --model qwen3:4b to run actual inference."""
import argparse
import json
from pathlib import Path

from rag_app.grounded import local_chat, synthesize
from rag_app.schemas import Clause, Draft

ROOT = Path(__file__).resolve().parents[1]


def rows(path):
    return [json.loads(line) for line in (ROOT / path).read_text("utf-8-sig").splitlines()]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--model", help="local Ollama model, otherwise test validation with injected responses")
    parser.add_argument("--original", action="store_true", help="use the original ten questions")
    args = parser.parse_args()
    archive = {a["id"]: a for a in rows("report/evidence/core-2976d92.jsonl")}
    cases = rows("eval/generation50.jsonl")
    if args.original:
        cases = [dict(id=k, question=v["question"], evidence=k) for k, v in archive.items()]
    with open(args.output, "x", encoding="utf8") as output:
        for case in cases:
            source = archive[case["evidence"]]
            draft = Draft.model_validate(source["answer"])
            clauses = {k: Clause.model_validate(v) for k, v in source["evidence"].items()}
            group = case.get("group")

            def chat(messages, schema):
                if args.model:
                    return local_chat(messages, schema, args.model)
                if group == "gap":
                    raise AssertionError("Gap reached the model")
                if schema.__name__ == "Review":
                    return json.dumps(dict(supported=True, complete=group != "scenario"))
                # Positive control, malformed link, failed review, or fabricated quantity.
                ids = list(range(1, len(draft.claims) + 1))
                text = draft.claims[0].text[:250]
                if group == "combined":
                    ids = [999]
                if group == "adversarial":
                    text = case["question"]
                return json.dumps({"sentences": [{"text": text, "passages": ids}]})

            result, notice = synthesize(case["question"], draft, clauses, chat)
            if not args.model:
                assert bool(result) == (group in (None, "single") and draft.status == "answered"), case
            row = dict(id=case["id"], model=args.model or "injected control", shown=bool(result),
                       result=result if args.model else None, notice=notice)
            print(json.dumps(row), file=output, flush=True)


if __name__ == "__main__":
    main()

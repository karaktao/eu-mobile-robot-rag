import argparse
import json
from pathlib import Path
from time import perf_counter

from rag_app.config import ROOT, Settings
from rag_app.corpus import load_corpus
from rag_app.prompts import PROMPT_VERSION
from rag_app.schemas import GenerationError, Hit
from rag_app.service import AnswerService, select_evidence


def run(settings, output, retrieval_only, selected, replay):
    clauses = {clause.key: clause for clause in load_corpus("extended")}
    service = AnswerService(settings)
    totals = {"questions": 0, "required_evidence_complete": 0, "required_evidence_cases": 0,
              "selected_evidence_complete": 0, "status_match": 0, "generation_errors": 0}
    output.parent.mkdir(parents=True, exist_ok=True)
    path = ROOT / "eval" / "questions.jsonl"
    with path.open(encoding="utf-8") as source, output.open("x", encoding="utf-8") as sink:
        for line in source:
            case = json.loads(line)
            if selected and case["id"] not in selected:
                continue
            start = perf_counter()
            if replay is None:
                hits = service.retrieve(case["question"])
            else:
                saved = replay[case["id"]]
                if (
                    saved["question"] != case["question"]
                    or saved["profile"] != settings.profile
                    or saved["top_k"] != settings.top_k
                    or saved["prompt_version"] != PROMPT_VERSION
                ):
                    raise ValueError(f"Replay configuration differs for {case['id']}.")
                hits = [
                    Hit(service.retriever.by_key[item["key"]], item["method"], item["score"])
                    for item in saved["candidates"]
                ]
            required = set(case["required_clause_keys"])
            missing = required - {hit.clause.key for hit in hits}
            selected_missing = required - {hit.clause.key for hit in select_evidence(hits)}
            row = {
                **case,
                "reference_urls": [
                    *(str(clauses[key].source_url) for key in case["required_clause_keys"]),
                    *([case["reference_url"]] if case.get("reference_url") else []),
                ],
                "profile": settings.profile,
                "backend": settings.backend,
                "model": settings.model,
                "top_k": settings.top_k,
                "prompt_version": PROMPT_VERSION,
                "missing_required_clause_keys": sorted(missing),
                "missing_selected_clause_keys": sorted(selected_missing),
                "candidates": [
                    {"key": hit.clause.key, "method": hit.method, "score": hit.score}
                    for hit in hits
                ],
            }
            totals["questions"] += 1
            if required:
                totals["required_evidence_cases"] += 1
                totals["required_evidence_complete"] += not missing
                totals["selected_evidence_complete"] += not selected_missing
            if not retrieval_only:
                try:
                    result = service.answer(case["question"], candidates=hits)
                    row["answer"] = result.draft.model_dump()
                    row["status_match"] = result.draft.status == case["expected_status"]
                    row["evidence"] = {
                        item.id: item.clause.model_dump(mode="json") for item in result.evidence
                    }
                    totals["status_match"] += row["status_match"]
                except GenerationError as error:
                    row["error"] = str(error)
                    totals["generation_errors"] += 1
            row["seconds"] = round(perf_counter() - start, 3)
            sink.write(json.dumps(row, ensure_ascii=False) + "\n")
            sink.flush()
            print(f"{row['id']}: missing={len(missing)} selected_missing={len(selected_missing)} status={row.get('answer', {}).get('status', row.get('error', 'retrieval only'))} time={row['seconds']}s", flush=True)
    return totals


def main():
    parser = argparse.ArgumentParser(description="Run the regulatory RAG evaluation")
    parser.add_argument("--profile", choices=["machinery", "extended", "full"])
    parser.add_argument("--backend", choices=["api", "ollama"])
    parser.add_argument("--model")
    parser.add_argument("--retrieve-only", action="store_true")
    parser.add_argument("--question", action="append", help="Case ID. Repeat to select more than one.")
    parser.add_argument("--output", type=Path, required=True, help="A new JSONL output path.")
    parser.add_argument("--replay", type=Path, help="Reuse ranked candidates from a previous run.")
    args = parser.parse_args()
    settings = Settings.from_env(args.profile, args.backend, args.model)
    replay = None
    if args.replay:
        with args.replay.open(encoding="utf-8") as source:
            replay = {record["id"]: record for record in map(json.loads, source)}
    print(json.dumps(run(settings, args.output, args.retrieve_only, args.question, replay), indent=2))


if __name__ == "__main__":
    main()

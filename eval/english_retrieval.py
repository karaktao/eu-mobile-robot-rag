"""Compare the two rankings against fixed source and page targets, without generation."""
from pathlib import Path
import json
import os

from rag_app.corpus import load_corpus
from rag_app.retrieval import Retriever


def main():
    records = load_corpus("full")
    cases = Path(__file__).with_suffix(".txt").read_text(encoding="utf-8-sig").splitlines()
    output = {}
    for mode in ["bm25", "hybrid"]:
        os.environ["RAG_SEARCH"] = mode
        engine = Retriever(records, 5)
        rows = []
        for line in cases:
            act, ref, question = line.split("|")
            hits = engine.retrieve(question)[:5]
            if mode == "hybrid" and engine.mode != "Hybrid":
                raise RuntimeError("Run python -m rag_app.semantic with local Ollama available")
            rank = next((i for i, h in enumerate(hits, 1)
                         if h.clause.act_id == act and ref in {h.clause.clause_id, f"p{h.clause.pdf_page}"}), None)
            rows.append(dict(question=question, act=act, target=ref, rank=rank,
                             results=[h.clause.key for h in hits]))
        output[mode] = rows
        print(mode, "N", len(rows), "first", sum(r["rank"] == 1 for r in rows),
              "top5", sum(bool(r["rank"]) for r in rows),
              "MRR@5", round(sum(1/r["rank"] for r in rows if r["rank"])/len(rows), 3), flush=True)
    Path("runs").mkdir(exist_ok=True)
    Path("runs/english_retrieval.json").write_text(json.dumps(output, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()

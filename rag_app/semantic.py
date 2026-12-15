"""Build or update an English semantic index using local Ollama only."""
from functools import lru_cache
import hashlib
from pathlib import Path
import tempfile

import httpx
import numpy as np

from .corpus import CORPUS, load_corpus

MODEL = "all-minilm:22m"
URL = "http://127.0.0.1:11434/api"
INDEX = CORPUS / ".local" / "english-v1.npz"


def model_digest():
    response = httpx.get(URL + "/tags", trust_env=False, timeout=3)
    response.raise_for_status()
    return next((m["digest"] for m in response.json()["models"] if m["name"] == MODEL), None)


def encode(texts):
    response = httpx.post(URL + "/embed", trust_env=False, timeout=120,
                          json={"model": MODEL, "input": texts, "keep_alive": "30m"})
    response.raise_for_status()
    vectors = np.asarray(response.json()["embeddings"], dtype=np.float32)
    if vectors.shape != (len(texts), 384) or not np.isfinite(vectors).all():
        raise ValueError("Invalid local embedding response")
    return vectors / np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-8)


def windows(clauses):
    for i, c in enumerate(clauses):
        words = c.text.split()
        for start in range(0, len(words), 110):
            content = f"{c.act_id} {c.clause_id} {c.title} " + " ".join(words[start:start+138])
            yield i, hashlib.sha256(content.encode()).hexdigest(), content
            if start + 138 >= len(words):
                break


def build():
    clauses = load_corpus("full")
    digest = model_digest()
    if not digest:
        raise ValueError(f"Run ollama pull {MODEL}")
    cached = {}
    if INDEX.exists():
        with np.load(INDEX, allow_pickle=False) as data:
            if str(data["digest"]) == digest:
                cached.update(zip(data["keys"].tolist(), data["vectors"], strict=True))
    texts = {key: text for _, key, text in windows(clauses)}
    todo = [key for key in texts if key not in cached]
    for start in range(0, len(todo), 24):
        keys = todo[start:start+24]
        cached.update(zip(keys, encode([texts[k] for k in keys]), strict=True))
        if start % 240 == 0:
            print(start, "/", len(todo), flush=True)
    if digest != model_digest():
        raise ValueError("Embedding model changed during indexing")
    with tempfile.NamedTemporaryFile(dir=INDEX.parent, delete=False) as tmp:
        np.savez(tmp, digest=digest, keys=list(texts), vectors=np.stack([cached[k] for k in texts]))
    Path(tmp.name).replace(INDEX)
    print(f"{len(clauses)} records, {len(texts)} vectors, {len(todo)} new embeddings")


class SemanticIndex:
    def __init__(self, clauses):
        with np.load(INDEX, allow_pickle=False) as data:
            self.digest = str(data["digest"])
            lookup = dict(zip(data["keys"].tolist(), data["vectors"], strict=True))
        rows = []
        for i, key, _ in windows(clauses):
            if key not in lookup:
                raise ValueError("Stale semantic index")
            rows.append((i, lookup[key]))
        self.owners = np.asarray([i for i, _ in rows])
        self.matrix = np.stack([v for _, v in rows])
        if self.matrix.shape != (len(rows), 384) or not np.isfinite(self.matrix).all():
            raise ValueError("Invalid semantic index")
        self.keys = [c.key for c in clauses]

    @lru_cache(maxsize=256)
    def scores(self, query):
        if model_digest() != self.digest:
            raise ValueError("Embedding model mismatch")
        scores = np.full(len(self.keys), -1.0, dtype=np.float32)
        np.maximum.at(scores, self.owners, self.matrix @ encode([query])[0])
        return dict(zip(self.keys, scores.tolist(), strict=True))


if __name__ == "__main__":
    build()

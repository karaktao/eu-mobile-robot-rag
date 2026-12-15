import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

ROOT = Path(__file__).resolve().parents[1]
Profile = Literal["machinery", "extended", "full"]
PROFILES = ("machinery", "extended", "full")
Backend = Literal["api", "ollama"]


@dataclass(frozen=True)
class Settings:
    profile: Profile
    backend: Backend
    model: str
    top_k: int

    @classmethod
    def from_env(cls, profile=None, backend=None, model=None):
        default = "full" if (ROOT / "corpus/.local/materials.jsonl").is_file() else "extended"
        profile = profile or os.getenv("CORPUS_PROFILE", default)
        backend = backend or os.getenv("LLM_BACKEND", "ollama")
        if profile not in PROFILES:
            raise ValueError(f"Unknown corpus profile: {profile}")
        if backend not in ("api", "ollama"):
            raise ValueError(f"Unknown model backend: {backend}")
        model = model or os.getenv("LLM_MODEL") or ("qwen3:4b" if backend == "ollama" else "")
        raw_top_k = os.getenv("TOP_K", "5")
        try:
            top_k = int(raw_top_k)
        except ValueError as error:
            raise ValueError("TOP_K must be an integer between 1 and 8.") from error
        if not 1 <= top_k <= 8:
            raise ValueError("TOP_K must be between 1 and 8.")
        return cls(profile, backend, model, top_k)

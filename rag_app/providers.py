import json
import os
from typing import Protocol

import httpx

from .config import Settings
from .schemas import GenerationError, PassageSelection


class Provider(Protocol):
    def generate(self, messages: list[dict[str, str]], evidence_ids: list[str]) -> str: ...


def answer_schema(evidence_ids: list[str]):
    schema = PassageSelection.model_json_schema()
    schema["properties"]["passage_ids"]["items"]["enum"] = evidence_ids
    return schema


def response_json(url, payload, headers=None, *, local=False, timeout=120):
    try:
        with httpx.Client(timeout=timeout, trust_env=not local) as client:
            response = client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as error:
        raise GenerationError(f"Model service returned HTTP {error.response.status_code}.") from error
    except (httpx.RequestError, ValueError) as error:
        raise GenerationError(f"Model service request failed ({type(error).__name__}).") from error


def get_content(data, *path) -> str:
    try:
        for key in path:
            data = data[key]
        if isinstance(data, str) and data.strip():
            return data
    except (KeyError, IndexError, TypeError):
        pass
    raise GenerationError("Model service returned no answer content.")


class ApiProvider:
    def __init__(self, model: str):
        self.model = model
        self.base_url = os.getenv("API_BASE_URL", "").rstrip("/")
        self.api_key = os.getenv("API_KEY") or os.getenv("OPENAI_API_KEY")
        self.mode = os.getenv("API_JSON_MODE", "schema")
        if not (self.model and self.base_url and self.api_key):
            raise ValueError("API mode requires LLM_MODEL, API_BASE_URL, and API_KEY.")
        if self.mode not in ("schema", "object"):
            raise ValueError("API_JSON_MODE must be schema or object.")

    def generate(self, messages, evidence_ids):
        schema = answer_schema(evidence_ids)
        if self.mode == "schema":
            response_format = {
                "type": "json_schema",
                "json_schema": {"name": "regulatory_answer", "strict": True, "schema": schema},
            }
        else:
            response_format = {"type": "json_object"}
            messages = [
                *messages,
                {"role": "user", "content": f"Return only a JSON object following this schema: {json.dumps(schema)}"},
            ]
        data = response_json(
            f"{self.base_url}/chat/completions",
            {"model": self.model, "messages": messages, "response_format": response_format, "stream": False},
            {"Authorization": f"Bearer {self.api_key}"},
        )
        return get_content(data, "choices", 0, "message", "content")


class OllamaProvider:
    def __init__(self, model: str):
        if model.lower().endswith(("-cloud", ":cloud")):
            raise ValueError("Ollama mode requires a locally installed model tag.")
        self.model = model

    def generate(self, messages, evidence_ids):
        data = response_json(
            "http://127.0.0.1:11434/api/chat",
            {
                "model": self.model,
                "messages": messages,
                "format": answer_schema(evidence_ids),
                "stream": False,
                "think": False,
                "options": {"temperature": 0, "num_ctx": 12288, "num_predict": 160},
            },
            local=True,
            timeout=240,
        )
        return get_content(data, "message", "content")


def make_provider(settings: Settings) -> Provider:
    if settings.backend == "api":
        return ApiProvider(settings.model)
    return OllamaProvider(settings.model)

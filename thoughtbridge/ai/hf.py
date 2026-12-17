"""Hugging Face Inference API adapter (AI Mode, optional).

Used only when HF_API_TOKEN / THOUGHTBRIDGE_HF_TOKEN is set. All calls are
best-effort with graceful fallback; failures are reported clearly, never
silently swallowed.
"""

from __future__ import annotations

import os
from typing import List, Optional

from .base import LLMProvider, ProviderResult
from .prompts import (
    clarification_prompt,
    composition_prompt,
    intent_extraction_prompt,
)


class HuggingFaceInference(LLMProvider):
    """Calls the Hugging Face Inference API."""

    def __init__(self, token: Optional[str] = None, model: str = "", base_url: str = "") -> None:
        self._token = token or os.environ.get("HF_API_TOKEN") or os.environ.get("THOUGHTBRIDGE_HF_TOKEN")
        self._model = model or os.environ.get(
            "THOUGHTBRIDGE_HF_MODEL", "HuggingFaceH4/zephyr-7b-beta"
        )
        self._base_url = base_url or os.environ.get(
            "THOUGHTBRIDGE_HF_BASE_URL",
            "https://api-inference.huggingface.co/models",
        )

    @property
    def name(self) -> str:
        return "huggingface-inference"

    @property
    def model(self) -> str:
        return self._model

    def is_available(self) -> bool:
        return bool(self._token)

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self._token}"} if self._token else {}

    def _post(self, payload: dict) -> ProviderResult:
        try:
            import urllib.request
            import json as _json

            url = f"{self._base_url}/{self._model}"
            data = _json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                url, data=data, headers={**self._headers(), "Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                body = resp.read().decode("utf-8")
                try:
                    parsed = _json.loads(body)
                    if isinstance(parsed, list) and parsed:
                        text = parsed[0].get("generated_text") or str(parsed)
                    elif isinstance(parsed, dict):
                        text = parsed.get("generated_text") or str(parsed)
                    else:
                        text = str(parsed)
                    return ProviderResult(text=text, provider=self.name, model=self._model)
                except Exception as exc:  # noqa: BLE001
                    return ProviderResult(text="", provider=self.name, model=self._model, error=str(exc))
        except Exception as exc:  # noqa: BLE001
            return ProviderResult(text="", provider=self.name, model=self._model, error=str(exc))

    def extract_intent(self, text: str, language: str) -> ProviderResult:
        return self._post(
            {"inputs": intent_extraction_prompt(text, language), "parameters": {"max_new_tokens": 400}}
        )

    def generate_clarification_questions(self, text: str, language: str) -> ProviderResult:
        return self._post(
            {
                "inputs": clarification_prompt(text, language),
                "parameters": {"max_new_tokens": 250},
            }
        )

    def compose_prompt(self, text: str, answers: List[str], language: str) -> ProviderResult:
        return self._post(
            {
                "inputs": composition_prompt(text, answers, language),
                "parameters": {"max_new_tokens": 500},
            }
        )

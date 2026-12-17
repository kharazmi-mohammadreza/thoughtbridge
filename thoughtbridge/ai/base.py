"""Provider protocol contract for AI Mode.

Any new LLM provider implements this interface so the rest of the app stays
provider-agnostic.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List


@dataclass
class ProviderResult:
    text: str
    provider: str
    model: str
    error: str = ""


class LLMProvider(ABC):
    """Abstract provider contract."""

    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @property
    @abstractmethod
    def model(self) -> str:
        ...

    @abstractmethod
    def is_available(self) -> bool:
        """True when credentials/endpoint are configured and reachable."""

    @abstractmethod
    def extract_intent(self, text: str, language: str) -> ProviderResult:
        """Deeper intent extraction (AI Mode)."""

    @abstractmethod
    def generate_clarification_questions(
        self, text: str, language: str
    ) -> ProviderResult:
        """Conversational follow-up questions (AI Mode)."""

    @abstractmethod
    def compose_prompt(
        self, text: str, answers: List[str], language: str
    ) -> ProviderResult:
        """Generate the structured prompt (AI Mode)."""

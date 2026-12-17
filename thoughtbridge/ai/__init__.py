"""AI (LLM-powered) pipeline package.

Provider integration is modular: additional providers can be added later by
subclassing the protocol in base.py. Nothing is used unless a token is
configured via environment variables.
"""

from .base import LLMProvider, ProviderResult
from .hf import HuggingFaceInference

__all__ = ["LLMProvider", "ProviderResult", "HuggingFaceInference"]

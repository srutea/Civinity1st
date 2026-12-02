import os

from .base import AIProvider
from .providers import GeminiAIProvider, MockAIProvider

_PROVIDERS = {
    "mock": MockAIProvider,
    "gemini": GeminiAIProvider,
}


def get_ai_provider(provider_name: str | None = None) -> AIProvider:
    """Resolve the active AI verification provider from argument or AI_PROVIDER env."""
    key = (provider_name or os.getenv("AI_PROVIDER", "mock")).strip().lower()
    provider_cls = _PROVIDERS.get(key)
    if provider_cls is None:
        supported = ", ".join(sorted(_PROVIDERS))
        raise ValueError(f"Unsupported AI_PROVIDER '{key}'. Supported: {supported}")
    return provider_cls()

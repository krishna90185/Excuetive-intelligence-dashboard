"""The language model writes explanations. It never calculates a figure."""

import logging
import re
from functools import lru_cache

from app.core.config import get_settings

log = logging.getLogger(__name__)


class NullLLM:
    """Used when no key is configured."""

    available = False

    def generate(self, prompt: str) -> str | None:
        return None


class GeminiLLM:
    available = True

    def __init__(self, api_key: str, model: str):
        from google import genai
        from google.genai import types

        self.model = model
        self.client = genai.Client(api_key=api_key,
                                   http_options=types.HttpOptions(timeout=10_000))

    def generate(self, prompt: str) -> str | None:
        try:
            response = self.client.models.generate_content(model=self.model, contents=prompt)
        except Exception as error:  # quota, network or model errors must not break the dashboard
            log.warning("Gemini request failed: %s", type(error).__name__)
            return None
        return (response.text or "").strip() or None


@lru_cache
def get_llm() -> NullLLM | GeminiLLM:
    settings = get_settings()
    if not settings.gemini_api_key:
        return NullLLM()
    return GeminiLLM(settings.gemini_api_key, settings.gemini_model or "gemini-flash-latest")


def _numbers(text: str) -> set[float]:
    return {float(n) for n in re.findall(r"\d+(?:\.\d+)?", re.sub(r"(?<=\d),(?=\d)", "", text))}


def grounded(reply: str, facts: str) -> bool:
    """True when the reply states no number that the facts do not."""
    return _numbers(reply) <= _numbers(facts)

"""Utility helpers for AI‑powered domain name suggestions."""

import os
from itertools import cycle

try:
    import openai  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    openai = None

DEFAULT_PREFIXES = ["my", "get", "try", "the"]
DEFAULT_SUFFIXES = ["hub", "app", "ly", "site"]
DEFAULT_EXTENSIONS = [".com"]

def _call_openai(prompt: str, max_items: int) -> list[str]:
    """Attempt to call the OpenAI API to retrieve a list of suggestions.

    Returns an empty list if the OpenAI package or API key is not available or
    if the API call fails for any reason.
    """
    if not (openai and os.getenv("OPENAI_API_KEY")):
        return []
    try:  # pragma: no cover - network call is not tested
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=100,
            n=1,
        )
        text = response.choices[0].message.get("content", "")
        items = [w.strip() for w in text.splitlines() if w.strip()]
        return items[:max_items]
    except Exception:
        return []

def generate_ai_suggestions(
    base_word: str,
    max_suggestions: int = 10,
    prefixes: list[str] | None = None,
    suffixes: list[str] | None = None,
    extensions: list[str] | None = None,
) -> list[str]:
    """Generate domain name suggestions.

    The function combines prefixes, a mandatory ``base_word``, suffixes and
    extensions.  If ``prefixes`` or ``suffixes`` are not supplied, the function
    attempts to generate them using the OpenAI API.  When the API is
    unavailable, deterministic fallback lists are used instead.  Suggestions are
    cycled through the provided lists until ``max_suggestions`` items are
    produced.
    """
    if not base_word or not base_word.strip():
        raise ValueError("base_word must be provided")

    base_word = base_word.strip()

    # Determine prefixes
    if prefixes is None:
        prompt = f"Suggest short prefixes to pair with the word '{base_word}'."
        prefixes = _call_openai(prompt, max_suggestions)
        if not prefixes:
            prefixes = DEFAULT_PREFIXES
    elif len(prefixes) == 0:
        prefixes = [""]

    # Determine suffixes
    if suffixes is None:
        prompt = f"Suggest short suffixes to pair with the word '{base_word}'."
        suffixes = _call_openai(prompt, max_suggestions)
        if not suffixes:
            suffixes = DEFAULT_SUFFIXES
    elif len(suffixes) == 0:
        suffixes = [""]

    extensions = extensions or DEFAULT_EXTENSIONS

    prefix_cycle = cycle(prefixes)
    suffix_cycle = cycle(suffixes)
    extension_cycle = cycle(extensions)

    suggestions: list[str] = []
    for _ in range(max_suggestions):
        pre = next(prefix_cycle)
        suf = next(suffix_cycle)
        ext = next(extension_cycle)
        suggestions.append(f"{pre}{base_word}{suf}{ext}")

    return suggestions

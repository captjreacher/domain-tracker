"""Utility helpers for AI-powered domain name suggestions."""

from __future__ import annotations

import os
from itertools import cycle
from typing import Iterable, List

try:
    import openai  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    openai = None

DEFAULT_PREFIXES = ["my", "get", "try", "the"]
DEFAULT_SUFFIXES = ["hub", "app", "ly", "site"]
DEFAULT_EXTENSIONS = [".com"]

DEFAULT_SYNONYM_MAP: dict[str, list[str]] = {
    "vibe": ["mood", "energy", "groove", "feel"],
    "shop": ["store", "market", "boutique", "emporium"],
    "tech": ["technology", "digital", "compute", "dev"],
    "data": ["analytics", "insights", "info", "stats"],
    "health": ["wellness", "fitness", "vital", "care"],
    "learn": ["study", "teach", "academy", "educate"],
    "build": ["create", "craft", "forge", "make"],
    "cloud": ["sky", "host", "stack", "virtual"],
    "ai": ["automation", "intelligence", "ml", "neural"],
    "auto": ["drive", "motor", "car", "vehicle"],
}

def _call_openai(prompt: str, max_items: int) -> list[str]:
    """Attempt to call the OpenAI API to retrieve a list of suggestions.

    Returns an empty list if the OpenAI package or API key is not available or
    if the API call fails for any reason.
    """
    if not (openai and os.getenv("OPENAI_API_KEY")):
        return []


def _normalise_items(items: Iterable[str], max_items: int) -> list[str]:
    seen: set[str] = set()
    normalised: list[str] = []
    for raw in items:
        item = raw.strip()
        if not item:
            continue
        lowered = item.lower()
        if lowered in seen:
            continue
        seen.add(lowered)
        normalised.append(item)
        if len(normalised) >= max_items:
            break
    return normalised


def _fallback_synonyms(keyword: str, max_items: int) -> list[str]:
    base = keyword.strip()
    if not base:
        return []
    lower = base.lower()
    synonyms: List[str] = []
    if lower in DEFAULT_SYNONYM_MAP:
        synonyms.extend(DEFAULT_SYNONYM_MAP[lower])
    # Lightweight heuristics to create variations
    if len(base) > 3:
        synonyms.append(f"{base}ly")
        synonyms.append(f"{base}ist")
    if not base.endswith("s"):
        synonyms.append(f"{base}s")
    else:
        synonyms.append(base.rstrip("s"))
    return _normalise_items(synonyms, max_items)


def suggest_prefixes(keyword: str, max_items: int = 5) -> list[str]:
    """Return AI or fallback prefix ideas for the provided keyword."""

    prompt = (
        "Suggest short, brandable prefixes (1-8 characters) to combine with the "
        f"domain keyword '{keyword}'. Return one idea per line without numbering."
    )
    prefixes = _call_openai(prompt, max_items)
    if not prefixes:
        prefixes = DEFAULT_PREFIXES
    return _normalise_items(prefixes, max_items)


def suggest_suffixes(keyword: str, max_items: int = 5) -> list[str]:
    """Return AI or fallback suffix ideas for the provided keyword."""

    prompt = (
        "Suggest short, brandable suffixes (1-8 characters) to combine with the "
        f"domain keyword '{keyword}'. Return one idea per line without numbering."
    )
    suffixes = _call_openai(prompt, max_items)
    if not suffixes:
        suffixes = DEFAULT_SUFFIXES
    return _normalise_items(suffixes, max_items)


def suggest_keyword_synonyms(keyword: str, max_items: int = 5) -> list[str]:
    """Return synonym-style keyword variations for the provided keyword."""

    prompt = (
        "Provide alternative short keywords or synonyms that could replace the "
        f"domain keyword '{keyword}'. Return one word or short phrase per line "
        "without numbering."
    )
    suggestions = _call_openai(prompt, max_items)
    if not suggestions:
        suggestions = _fallback_synonyms(keyword, max_items)
    return _normalise_items(suggestions, max_items)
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

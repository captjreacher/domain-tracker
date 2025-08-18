import os
import importlib

from ai_suggestions import generate_ai_suggestions


def test_generate_ai_suggestions_defaults():
    results = generate_ai_suggestions("awesome", max_suggestions=3)
    assert results == [
        "myawesomehub.com",
        "getawesomeapp.com",
        "tryawesomely.com",
    ]


def test_generate_ai_suggestions_custom_lists():
    results = generate_ai_suggestions(
        "data", max_suggestions=2, prefixes=[""], suffixes=["hub", "zone"], extensions=[".com", ".io"]
    )
    assert results == [
        "datahub.com",
        "datazone.io",
    ]


def test_generate_ai_suggestions_requires_base_word():
    try:
        generate_ai_suggestions("", max_suggestions=1)
    except ValueError:
        pass
    else:
        assert False, "Expected ValueError when base_word is empty"

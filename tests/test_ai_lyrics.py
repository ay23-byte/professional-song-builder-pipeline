import json
import os
from unittest.mock import patch

import pytest

from song_builder.ai_lyrics import (
    _extract_text, build_lyric_prompt, generate_lyrics, select_provider,
)
from song_builder.brief import SongBrief


@pytest.fixture
def brief():
    return SongBrief.from_dict({
        "title": "Dooriyan", "theme": "Love across distance", "genre": "indian-fusion",
        "mood": "romantic", "song_type": "vocal", "lyrics_mode": "generate",
        "languages": ["hi", "en", "hi-Latn"], "duration_seconds": 180,
    })


def test_auto_prefers_gemini_then_groq(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "groq-test")
    assert select_provider("auto") == "groq"
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-test")
    assert select_provider("auto") == "gemini"


def test_missing_key_is_actionable(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(ValueError, match="GEMINI_API_KEY or GROQ_API_KEY"):
        select_provider()


def test_prompt_carries_multilingual_brief(brief):
    prompt = build_lyric_prompt(brief)
    assert "hi, en, hi-Latn" in prompt
    assert "Love across distance" in prompt
    assert "original" in prompt


def test_extracts_gemini_and_groq_shapes():
    lyrics = "[Verse 1]\nA line that carries the story forward\n[Chorus]\nA chorus that stays in memory"
    assert _extract_text("gemini", {"candidates": [{"content": {"parts": [{"text": lyrics}]}}]}) == lyrics
    assert _extract_text("groq", {"choices": [{"message": {"content": lyrics}}]}) == lyrics


def test_generate_groq_uses_key_and_returns_clear_boundary(brief, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "secret")
    response = {"choices": [{"message": {"content":
        "[Verse 1]\nAcross the miles I hear your name\n[Chorus]\nOur hearts remain a steady flame"}}]}
    with patch("song_builder.ai_lyrics._post_json", return_value=response) as post:
        result = generate_lyrics(brief, provider="groq")
    assert result["provider"] == "groq"
    assert result["actual_singing_generated"] is False
    assert "GROQ_API_KEY" not in json.dumps(result)
    assert "Bearer secret" in str(post.call_args)


def test_empty_response_rejected():
    with pytest.raises(RuntimeError, match="empty"):
        _extract_text("groq", {"choices": []})

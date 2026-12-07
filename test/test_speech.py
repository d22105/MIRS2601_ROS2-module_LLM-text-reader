import json
import urllib.error
import urllib.parse
import urllib.request
from io import BytesIO

import pytest

from llm_text_reader.speech import (
    VoicevoxEngine,
    create_engine,
    extract_text,
    read_text_file,
    speak_text,
)


def test_extract_text_from_json_content() -> None:
    assert extract_text('{"content":"こんにちは"}') == "こんにちは"


def test_extract_text_accepts_plain_text() -> None:
    assert extract_text("  hello  ") == "hello"


def test_extract_text_ignores_json_without_string_content() -> None:
    assert extract_text('{"content":null}') is None


def test_read_text_file_supports_utf8_bom(tmp_path) -> None:
    path = tmp_path / "sample.txt"
    path.write_text("\ufeff読み上げます。", encoding="utf-8")

    assert read_text_file(path) == "読み上げます。"


def test_read_text_file_rejects_empty_file(tmp_path) -> None:
    path = tmp_path / "empty.txt"
    path.write_text(" \n", encoding="utf-8")

    with pytest.raises(ValueError, match="empty"):
        read_text_file(path)


def test_speak_text_uses_engine_and_ignores_blank_text(monkeypatch) -> None:
    spoken: list[str] = []
    engine = create_engine()

    def fake_speak(engine, text) -> None:
        assert isinstance(engine, VoicevoxEngine)
        spoken.append(text)

    monkeypatch.setattr(VoicevoxEngine, "speak", fake_speak)
    speak_text(engine, "  読み上げ  ")
    speak_text(engine, "   ")

    assert spoken == ["読み上げ"]


def test_create_engine_defaults_to_voicevox_zundamon() -> None:
    engine = create_engine()

    assert isinstance(engine, VoicevoxEngine)
    assert engine.api_url == "http://127.0.0.1:50021"
    assert engine.speaker_id == 3


def test_speak_text_uses_voicevox_api_and_plays_audio(monkeypatch) -> None:
    requests: list[urllib.request.Request] = []

    def fake_urlopen(request, **kwargs):
        assert kwargs == {"timeout": 30}
        requests.append(request)
        if "/audio_query?" in request.full_url:
            return BytesIO(b'{"speedScale":1,"volumeScale":1}')
        return BytesIO(b"wav-data")

    played: list[dict] = []
    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(
        "llm_text_reader.speech.subprocess.run",
        lambda command, **kwargs: played.append({"command": command, **kwargs}),
    )

    engine = create_engine(rate=210, volume=0.8)
    speak_text(engine, "漢字とカタカナ、か\u3099は\u309a")

    assert len(requests) == 2
    query_request, synthesis_request = requests
    assert query_request.method == "POST"
    assert urllib.parse.parse_qs(urllib.parse.urlparse(query_request.full_url).query) == {
        "text": ["漢字とカタカナ、がぱ"],
        "speaker": ["3"],
    }
    assert synthesis_request.full_url.endswith("/synthesis?speaker=3")
    query = json.loads(synthesis_request.data)
    assert query["speedScale"] == pytest.approx(210 / 180)
    assert query["volumeScale"] == 0.8
    assert played == [
        {"command": ["aplay", "-q", "-"], "input": b"wav-data", "check": True}
    ]


def test_voicevox_api_errors_are_reported(monkeypatch) -> None:
    def fail_urlopen(request, **kwargs):
        query = urllib.parse.parse_qs(urllib.parse.urlparse(request.full_url).query)
        assert query == {"text": ["こんにちは"], "speaker": ["3"]}
        assert kwargs == {"timeout": 30}
        raise urllib.error.URLError("connection refused")

    monkeypatch.setattr(urllib.request, "urlopen", fail_urlopen)
    engine = create_engine()

    with pytest.raises(RuntimeError, match="VOICEVOX API request failed") as error:
        speak_text(engine, "こんにちは")

    assert "こんにちは" not in str(error.value)

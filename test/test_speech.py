import json
import urllib.error
import urllib.parse
import urllib.request
from io import BytesIO

import pytest

from llm_text_reader.speech import (
    DEFAULT_API_URL,
    VoicevoxWebAPI,
    create_client,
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
    engine = create_client()

    def fake_speak(engine, text) -> None:
        assert isinstance(engine, VoicevoxWebAPI)
        spoken.append(text)

    monkeypatch.setattr(VoicevoxWebAPI, "speak", fake_speak)
    speak_text(engine, "  読み上げ  ")
    speak_text(engine, "   ")

    assert spoken == ["読み上げ"]


def test_create_client_uses_web_api_default_speaker() -> None:
    engine = create_client()

    assert isinstance(engine, VoicevoxWebAPI)
    assert engine.api_url == DEFAULT_API_URL
    assert engine.speaker_id is None


def test_speak_text_uses_web_api_and_waits_for_audio(monkeypatch) -> None:
    requests: list[urllib.request.Request] = []
    status_url = "https://audio1.tts.quest/v1/data/example/status.json"
    audio_url = "https://audio1.tts.quest/v1/data/example/audio.wav"

    def fake_urlopen(request, **kwargs):
        assert kwargs == {"timeout": 30}
        requests.append(request)
        if request.full_url == DEFAULT_API_URL:
            return BytesIO(
                json.dumps(
                    {
                        "success": True,
                        "audioStatusUrl": status_url,
                        "wavDownloadUrl": audio_url,
                    }
                ).encode()
            )
        if request.full_url == status_url:
            if sum(item.full_url == status_url for item in requests) == 1:
                return BytesIO(b'{"success":true,"isAudioReady":false}')
            return BytesIO(b'{"success":true,"isAudioReady":true}')
        assert request.full_url == audio_url
        return BytesIO(b"wav-data")

    played: list[dict] = []
    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr("llm_text_reader.speech.time.sleep", lambda _: None)
    monkeypatch.setattr(
        "llm_text_reader.speech.subprocess.run",
        lambda command, **kwargs: played.append({"command": command, **kwargs}),
    )

    engine = create_client()
    speak_text(engine, "漢字とカタカナ、か\u3099は\u309a")

    synthesis_request = requests[0]
    assert synthesis_request.method == "POST"
    assert synthesis_request.full_url == DEFAULT_API_URL
    assert synthesis_request.get_header("Content-type") == "application/x-www-form-urlencoded"
    assert urllib.parse.parse_qs(synthesis_request.data.decode()) == {
        "text": ["漢字とカタカナ、がぱ"],
    }
    assert sum(request.full_url == status_url for request in requests) == 2
    assert played == [
        {"command": ["aplay", "-q", "-"], "input": b"wav-data", "check": True}
    ]


def test_web_api_sends_explicit_speaker_and_reports_rate_limit(monkeypatch) -> None:
    def fake_urlopen(request, **kwargs):
        assert request.full_url == f"{DEFAULT_API_URL}?speaker=7"
        assert urllib.parse.parse_qs(request.data.decode()) == {"text": ["こんにちは"]}
        return BytesIO(b'{"retryAfter":12}')

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    engine = create_client(speaker_id=7)

    with pytest.raises(RuntimeError, match="retry after 12 seconds"):
        speak_text(engine, "こんにちは")


def test_web_api_rejects_untrusted_audio_url(monkeypatch) -> None:
    def fake_urlopen(request, **kwargs):
        return BytesIO(
            b'{"success":true,"audioStatusUrl":"http://127.0.0.1/status",'
            b'"wavDownloadUrl":"https://audio1.tts.quest/v1/data/a/audio.wav"}'
        )

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)

    with pytest.raises(RuntimeError, match="invalid audio URL"):
        create_client().speak("こんにちは")


def test_web_api_errors_are_reported_without_echoing_text(monkeypatch) -> None:
    def fail_urlopen(request, **kwargs):
        assert urllib.parse.parse_qs(request.data.decode()) == {"text": ["こんにちは"]}
        assert kwargs == {"timeout": 30}
        raise urllib.error.URLError("connection refused")

    monkeypatch.setattr(urllib.request, "urlopen", fail_urlopen)
    engine = create_client()

    with pytest.raises(RuntimeError, match="VOICEVOX Web API request failed") as error:
        speak_text(engine, "こんにちは")

    assert "こんにちは" not in str(error.value)


def test_web_api_requires_https() -> None:
    with pytest.raises(ValueError, match="HTTPS"):
        create_client(api_url="http://example.test/synthesis")

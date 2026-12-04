import pytest

from llm_text_reader import speech
from llm_text_reader.speech import create_engine, extract_text, read_text_file, speak_text


class FakeTtsEngine:
    def __init__(self, voices) -> None:
        self.voices = voices
        self.properties: dict[str, object] = {}

    def setProperty(self, name: str, value: object) -> None:
        self.properties[name] = value

    def getProperty(self, name: str):
        return self.voices if name == "voices" else self.properties[name]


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


def test_speak_text_uses_engine_and_ignores_blank_text() -> None:
    class FakeEngine:
        def __init__(self) -> None:
            self.spoken: list[str] = []
            self.run_count = 0

        def say(self, text: str) -> None:
            self.spoken.append(text)

        def runAndWait(self) -> None:
            self.run_count += 1

    engine = FakeEngine()
    speak_text(engine, "  読み上げ  ")
    speak_text(engine, "   ")

    assert engine.spoken == ["よみあげ"]
    assert engine.run_count == 1


def test_speak_text_converts_japanese_text_to_hiragana() -> None:
    class FakeEngine:
        def __init__(self) -> None:
            self.spoken: list[str] = []

        def say(self, text: str) -> None:
            self.spoken.append(text)

        def runAndWait(self) -> None:
            pass

    engine = FakeEngine()
    speak_text(engine, "漢字とカタカナ、か\u3099は\u309a")

    assert engine.spoken == ["かんじとかたかな、がぱ"]


def test_create_engine_prefers_japanese_espeak_voice(monkeypatch) -> None:
    voices = [
        type("Voice", (), {"id": "mb/mb-jp1", "name": "Japanese MBROLA", "languages": ["ja"]})(),
        type("Voice", (), {"id": "jpx/ja", "name": "Japanese", "languages": ["ja"]})(),
    ]
    engine = FakeTtsEngine(voices)
    monkeypatch.setattr(speech.pyttsx3, "init", lambda: engine)

    assert create_engine() is engine
    assert engine.properties["voice"] == "jpx/ja"


def test_create_engine_recognizes_japanese_voice_tag(monkeypatch) -> None:
    voice = type(
        "Voice",
        (),
        {"id": "haruka", "name": "Haruka", "languages": [b"\x05ja-JP"]},
    )()
    engine = FakeTtsEngine([voice])
    monkeypatch.setattr(speech.pyttsx3, "init", lambda: engine)

    create_engine()

    assert engine.properties["voice"] == "haruka"


def test_create_engine_requires_a_japanese_voice(monkeypatch) -> None:
    english_voice = type(
        "Voice",
        (),
        {"id": "en", "name": "English", "languages": ["en-US"]},
    )()
    monkeypatch.setattr(speech.pyttsx3, "init", lambda: FakeTtsEngine([english_voice]))

    with pytest.raises(RuntimeError, match="No Japanese text-to-speech voice"):
        create_engine()

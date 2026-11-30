import pytest

from llm_text_reader.speech import extract_text, read_text_file, speak_text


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

    assert engine.spoken == ["読み上げ"]
    assert engine.run_count == 1

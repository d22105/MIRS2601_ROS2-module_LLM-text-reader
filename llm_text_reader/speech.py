import json
import unicodedata
from pathlib import Path

import pyttsx3
from pyttsx3.engine import Engine
from pykakasi import kakasi


_japanese_text_converter = kakasi()


def create_engine(rate: int = 180, volume: float = 1.0) -> Engine:
    engine = pyttsx3.init()
    engine.setProperty("rate", rate)
    engine.setProperty("volume", volume)

    voices = engine.getProperty("voices")
    japanese_voice = next((voice for voice in voices if voice.id.lower() == "jpx/ja"), None)
    if japanese_voice is None:
        for voice in voices:
            languages = [
                (
                    language.decode("utf-8", errors="ignore")
                    if isinstance(language, bytes)
                    else str(language)
                ).lstrip("".join(chr(codepoint) for codepoint in range(32)))
                for language in getattr(voice, "languages", [])
            ]
            if any(
                language.replace("_", "-").lower().split("-", maxsplit=1)[0] == "ja"
                for language in languages
            ):
                japanese_voice = voice
                break
    if japanese_voice is None:
        japanese_voice = next(
            (voice for voice in voices if "japanese" in voice.name.lower()),
            None,
        )
    if japanese_voice is None:
        raise RuntimeError(
            "No Japanese text-to-speech voice is installed. "
            "Install the eSpeak NG Japanese voice data or a Japanese system voice."
        )

    engine.setProperty("voice", japanese_voice.id)

    return engine


def speak_text(engine: Engine, text: str) -> None:
    text = unicodedata.normalize("NFC", text.strip())
    if text:
        text = "".join(
            segment["hira"] for segment in _japanese_text_converter.convert(text)
        )
        engine.say(text)
        engine.runAndWait()


def extract_text(payload: str) -> str | None:
    try:
        data = json.loads(payload)
    except json.JSONDecodeError:
        return payload.strip() or None

    if isinstance(data, dict):
        text = data.get("content")
        if not isinstance(text, str):
            return None
        return text.strip() or None

    return payload.strip() or None


def read_text_file(file_path: str | Path) -> str:
    path = Path(file_path).expanduser()
    text = path.read_text(encoding="utf-8-sig").strip()
    if not text:
        raise ValueError(f"Text file is empty: {path}")
    return text

import json
from pathlib import Path

import pyttsx3
from pyttsx3.engine import Engine


def create_engine(rate: int = 180, volume: float = 1.0) -> Engine:
    engine = pyttsx3.init()
    engine.setProperty("rate", rate)
    engine.setProperty("volume", volume)

    for voice in engine.getProperty("voices"):
        voice_details = f"{voice.name} {voice.id}".lower()
        languages = " ".join(
            language.decode("utf-8", errors="ignore")
            if isinstance(language, bytes)
            else str(language)
            for language in getattr(voice, "languages", [])
        ).lower()
        if "japanese" in voice_details or "ja" in voice_details or "ja" in languages:
            engine.setProperty("voice", voice.id)
            break

    return engine


def speak_text(engine: Engine, text: str) -> None:
    text = text.strip()
    if text:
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

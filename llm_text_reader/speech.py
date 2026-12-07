import json
import subprocess
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


class VoicevoxEngine:
    def __init__(
        self,
        api_url: str = "http://127.0.0.1:50021",
        speaker_id: int = 3,
        rate: int = 180,
        volume: float = 1.0,
    ) -> None:
        self.api_url = api_url.rstrip("/")
        self.speaker_id = speaker_id
        self.rate = rate
        self.volume = volume

    def speak(self, text: str) -> None:
        parameters = urllib.parse.urlencode(
            {"text": text, "speaker": self.speaker_id}
        )
        query_url = f"{self.api_url}/audio_query?{parameters}"
        query_request = urllib.request.Request(query_url, data=b"", method="POST")
        query = self._request_json(query_request)
        query["speedScale"] = self.rate / 180
        query["volumeScale"] = self.volume

        speaker = urllib.parse.urlencode({"speaker": self.speaker_id})
        synthesis_request = urllib.request.Request(
            f"{self.api_url}/synthesis?{speaker}",
            data=json.dumps(query).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        audio = self._request_bytes(synthesis_request)
        try:
            subprocess.run(["aplay", "-q", "-"], input=audio, check=True)
        except subprocess.CalledProcessError as error:
            raise RuntimeError(f"Unable to play VOICEVOX audio: {error}") from error

    @staticmethod
    def _request_json(request: urllib.request.Request) -> dict:
        return json.loads(VoicevoxEngine._request_bytes(request))

    @staticmethod
    def _request_bytes(request: urllib.request.Request) -> bytes:
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.read()
        except (urllib.error.URLError, TimeoutError) as error:
            request_url = urllib.parse.urlsplit(request.full_url)
            safe_url = urllib.parse.urlunsplit(
                (request_url.scheme, request_url.netloc, request_url.path, "", "")
            )
            raise RuntimeError(
                f"VOICEVOX API request failed at {safe_url}: {error}"
            ) from error


def create_engine(
    rate: int = 180,
    volume: float = 1.0,
    api_url: str = "http://127.0.0.1:50021",
    speaker_id: int = 3,
) -> VoicevoxEngine:
    return VoicevoxEngine(
        api_url=api_url,
        speaker_id=speaker_id,
        rate=rate,
        volume=volume,
    )


def speak_text(engine: VoicevoxEngine, text: str) -> None:
    text = unicodedata.normalize("NFC", text.strip())
    if text:
        engine.speak(text)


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

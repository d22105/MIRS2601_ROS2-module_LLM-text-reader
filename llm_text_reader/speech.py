import json
import re
import subprocess
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit


DEFAULT_API_URL = "https://api.tts.quest/v3/voicevox/synthesis"
REQUEST_TIMEOUT = 30
SYNTHESIS_TIMEOUT = 180
STATUS_POLL_INTERVAL = 1


class VoicevoxWebAPI:
    def __init__(
        self,
        api_url: str = DEFAULT_API_URL,
        speaker_id: int | None = None,
    ) -> None:
        self.api_url = api_url.rstrip("/")
        self.speaker_id = speaker_id
        parsed_url = urlsplit(self.api_url)
        if (
            parsed_url.scheme != "https"
            or not parsed_url.netloc
            or parsed_url.username is not None
            or parsed_url.password is not None
            or parsed_url.fragment
        ):
            raise ValueError("VOICEVOX Web API URL must use HTTPS")

    def speak(self, text: str) -> None:
        parameters = {}
        if self.speaker_id is not None:
            parameters["speaker"] = self.speaker_id
        synthesis_url = self.api_url
        if parameters:
            synthesis_url = f"{synthesis_url}?{urllib.parse.urlencode(parameters)}"

        synthesis_request = urllib.request.Request(
            synthesis_url,
            data=urllib.parse.urlencode({"text": text}).encode("utf-8"),
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            method="POST",
        )
        synthesis = self._request_json(synthesis_request)
        if synthesis.get("success") is not True:
            retry_after = synthesis.get("retryAfter")
            if isinstance(retry_after, (int, float)) and retry_after >= 0:
                raise RuntimeError(
                    "VOICEVOX Web API rate limit reached; "
                    f"retry after {retry_after:g} seconds"
                )
            raise RuntimeError("VOICEVOX Web API could not start synthesis")

        status_url = self._validate_audio_url(synthesis.get("audioStatusUrl"))
        audio_url = self._validate_audio_url(synthesis.get("wavDownloadUrl"))
        self._wait_for_audio(status_url)
        audio = self._request_bytes(urllib.request.Request(audio_url))
        if not audio:
            raise RuntimeError("VOICEVOX Web API returned an empty audio file")

        try:
            subprocess.run(["aplay", "-q", "-"], input=audio, check=True)
        except subprocess.CalledProcessError as error:
            raise RuntimeError(f"Unable to play VOICEVOX audio: {error}") from error

    def _wait_for_audio(self, status_url: str) -> None:
        deadline = time.monotonic() + SYNTHESIS_TIMEOUT
        request = urllib.request.Request(status_url)
        while True:
            status = self._request_json(request)
            if status.get("isAudioError") is True or status.get("success") is False:
                raise RuntimeError("VOICEVOX Web API audio synthesis failed")
            if status.get("isAudioReady") is True:
                return
            if status.get("isAudioReady") is not False:
                raise RuntimeError("VOICEVOX Web API returned an invalid audio status")

            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise RuntimeError(
                    f"VOICEVOX Web API synthesis timed out after {SYNTHESIS_TIMEOUT} seconds"
                )
            time.sleep(min(STATUS_POLL_INTERVAL, remaining))

    @staticmethod
    def _validate_audio_url(value: object) -> str:
        if not isinstance(value, str):
            raise RuntimeError("VOICEVOX Web API response is missing an audio URL")
        try:
            parsed_url = urlsplit(value)
            port = parsed_url.port
        except ValueError as error:
            raise RuntimeError("VOICEVOX Web API returned an invalid audio URL") from error
        if (
            parsed_url.scheme != "https"
            or re.fullmatch(r"audio[1-9][0-9]*\.tts\.quest", parsed_url.hostname or "")
            is None
            or port not in (None, 443)
            or not parsed_url.path.startswith("/v1/data/")
            or parsed_url.username is not None
            or parsed_url.password is not None
            or parsed_url.query
            or parsed_url.fragment
        ):
            raise RuntimeError("VOICEVOX Web API returned an invalid audio URL")
        return value

    @classmethod
    def _request_json(cls, request: urllib.request.Request) -> dict:
        try:
            payload = json.loads(cls._request_bytes(request))
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise RuntimeError("VOICEVOX Web API returned invalid JSON") from error
        if not isinstance(payload, dict):
            raise RuntimeError("VOICEVOX Web API returned an invalid response")
        return payload

    @staticmethod
    def _request_bytes(request: urllib.request.Request) -> bytes:
        try:
            with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT) as response:
                return response.read()
        except (urllib.error.URLError, TimeoutError) as error:
            request_url = urllib.parse.urlsplit(request.full_url)
            safe_url = urllib.parse.urlunsplit(
                (request_url.scheme, request_url.netloc, request_url.path, "", "")
            )
            raise RuntimeError(
                f"VOICEVOX Web API request failed at {safe_url}: {error}"
            ) from error


def create_client(
    api_url: str = DEFAULT_API_URL,
    speaker_id: int | None = None,
) -> VoicevoxWebAPI:
    return VoicevoxWebAPI(api_url=api_url, speaker_id=speaker_id)


def speak_text(engine: VoicevoxWebAPI, text: str) -> None:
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

"""Local Ollama audio discovery and 30-second transcription adapter."""

import io
import logging
import re
import wave
from urllib.parse import urlsplit

import requests

from model_runtime import whisper_chunk_payload

logger = logging.getLogger(__name__)


def local_url(base):
    url = urlsplit(base)
    if (
        url.scheme != "http"
        or url.hostname not in ("127.0.0.1", "localhost", "::1")
        or url.username or url.password or url.query or url.fragment
    ):
        raise ValueError("La transcripción requiere un servidor Ollama local")
    return base.rstrip("/")


def client():
    session = requests.Session()
    session.trust_env = False
    return session


def discover_models(base, session=None, *, required_models=None):
    base = local_url(base)
    session = session or client()
    required_models = set(required_models or ())
    response = session.get(base + "/api/tags", timeout=10, allow_redirects=False)
    response.raise_for_status()
    models = []
    inspected = 0
    last_error = None
    for item in response.json().get("models", []):
        if not isinstance(item, dict):
            continue
        name = item.get("name", "")
        size = item.get("size", 0)
        if (
            not isinstance(name, str)
            or not re.fullmatch(r"[A-Za-z0-9._/-]+(?::[A-Za-z0-9._-]+)?", name)
            or name.lower().endswith(":cloud")
            or not isinstance(size, (int, float)) or size <= 0
        ):
            continue
        try:
            info = session.post(
                base + "/api/show", json={"model": name}, timeout=10,
                allow_redirects=False,
            )
            info.raise_for_status()
            details = info.json()
            if not isinstance(details, dict):
                raise ValueError("Detalles del modelo inválidos")
            metadata = details.get("details")
            if metadata is None:
                metadata = {}
            if not isinstance(metadata, dict):
                raise ValueError("Metadatos del modelo inválidos")
            capabilities = details.get("capabilities", [])
            if not isinstance(capabilities, list) or not all(
                isinstance(capability, str) for capability in capabilities
            ):
                raise ValueError("Capacidades del modelo inválidas")
        except (requests.RequestException, ValueError) as exc:
            logger.warning("No se pudo inspeccionar el modelo Ollama %s (%s)", name, type(exc).__name__)
            if name in required_models:
                raise
            last_error = exc
            continue
        inspected += 1
        if details.get("remote_host") or details.get("remote_model") or metadata.get("remote_host"):
            continue
        if "audio" in capabilities and "completion" in capabilities:
            models.append({"name": name, "size": size})
    if not inspected and last_error is not None:
        raise last_error
    return models


class OllamaSession:
    def __init__(self, model, base, session=None):
        self.model = model
        self.base = local_url(base)
        self.session = session or client()

    def transcribe_chunk(self, path, start, audio_index=None, language=None):
        from local_files import decode_audio_chunk

        pcm = decode_audio_chunk(path, audio_index, start)
        end = len(pcm) < 30 * 16000 * 2
        silent = all(
            abs(int.from_bytes(pcm[i:i + 2], "little", signed=True)) <= 2
            for i in range(0, len(pcm), 2)
        )
        if not pcm or silent:
            return {"srt": "", "end_of_audio": end, "language": language or "auto"}
        wav = io.BytesIO()
        with wave.open(wav, "wb") as audio:
            audio.setnchannels(1)
            audio.setsampwidth(2)
            audio.setframerate(16000)
            audio.writeframes(pcm)
        data = {"model": self.model, "response_format": "verbose_json"}
        if language:
            data["language"] = language
        response = self.session.post(
            self.base + "/v1/audio/transcriptions", data=data,
            files={"file": ("chunk.wav", wav.getvalue(), "audio/wav")},
            timeout=(10, 900), allow_redirects=False,
        )
        response.raise_for_status()
        result = response.json()
        if (
            not isinstance(result, dict)
            or not isinstance(result.get("text"), str)
            or not isinstance(result.get("segments", []), list)
        ):
            raise ValueError("Ollama devolvió una respuesta de transcripción inválida")
        # Qwen3-ASR may return its language/control prefix in both fields.
        # Strip only the anchored model marker, leaving spoken text unchanged.
        def clean(text):
            return re.sub(r"^\s*(?:language\s+[^<\n]{1,64})?<asr_text>\s*", "", text)

        result["text"] = clean(result["text"])
        result["segments"] = [
            {**segment, "text": clean(segment["text"])}
            if isinstance(segment, dict) and isinstance(segment.get("text"), str)
            else segment
            for segment in result.get("segments", [])
        ]
        payload = whisper_chunk_payload(result, start, len(pcm) / 32000)
        if payload["srt"]:
            payload["estimated_timing"] = True
        payload["end_of_audio"] = end
        return payload

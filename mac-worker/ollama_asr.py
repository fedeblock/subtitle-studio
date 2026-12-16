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


def _discover_models(base, session=None, *, required_models=None, text_only=False):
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
        specialized_asr = bool(re.search(
            r"(?:^|[/._-])(?:asr|whisper|parakeet|transcri(?:be|ption))(?:$|[/._:-])",
            (name + "/" + str(metadata.get("parent_model", ""))).lower(),
        ))
        suitable = ("completion" in capabilities and not specialized_asr) if text_only else ("audio" in capabilities and "completion" in capabilities)
        if suitable:
            models.append({"name": name, "size": size})
    if not inspected and last_error is not None:
        raise last_error
    return models


def discover_models(base, session=None, *, required_models=None):
    return _discover_models(base, session, required_models=required_models)


def discover_text_models(base, session=None, *, required_models=None):
    return _discover_models(base, session, required_models=required_models, text_only=True)


def estimate_subtitle_segments(text, pcm, duration):
    """Split coarse ASR text and distribute it over detected speech, approximately."""
    parts = []
    for sentence in re.split(r"(?<=[.!?…])\s+|(?<=[！？。])\s*", text.strip()):
        current = ""
        for word in sentence.split():
            if len(word) > 84:
                if current:
                    parts.append(current)
                    current = ""
                parts.extend(word[i:i + 84] for i in range(0, len(word), 84))
                continue
            if current and len(current) + len(word) + 1 > 84:
                parts.append(current)
                current = word
            else:
                current = f"{current} {word}".strip()
        if current:
            parts.append(current)
    if not parts:
        return []

    frame_bytes, frame_seconds = 960, 0.03
    try:
        import webrtcvad
        vad = webrtcvad.Vad(3)
        voiced = [i * frame_seconds for i in range(len(pcm) // frame_bytes)
                  if vad.is_speech(pcm[i * frame_bytes:(i + 1) * frame_bytes], 16000)]
    except ImportError:
        voiced = []
    if len(voiced) < len(parts) * 2:
        voiced = [i * frame_seconds for i in range(max(1, int(duration / frame_seconds)))]
    total = sum(len(part) for part in parts)
    consumed = 0
    segments = []
    for part in parts:
        begin_index = min(len(voiced) - 1, round(consumed / total * len(voiced)))
        consumed += len(part)
        end_index = min(len(voiced) - 1, max(begin_index, round(consumed / total * len(voiced)) - 1))
        begin = max(0, min(duration - 0.001, voiced[begin_index]))
        end = min(duration, begin + 7, max(begin + 0.001, voiced[end_index] + frame_seconds))
        segments.append({"start": begin, "end": end, "text": part})
    return segments


class OllamaSession:
    def __init__(self, model, base, session=None):
        self.model = model
        self.base = local_url(base)
        self.session = session or client()

    def transcribe_chunk(self, path, start, audio_index=None, language=None):
        from local_files import decode_audio_chunk

        pcm = decode_audio_chunk(path, audio_index, start)
        end_of_audio = not pcm
        silent = all(
            abs(int.from_bytes(pcm[i:i + 2], "little", signed=True)) <= 2
            for i in range(0, len(pcm), 2)
        )
        if not pcm or silent:
            return {"srt": "", "end_of_audio": end_of_audio, "language": language or "auto"}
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
        duration = len(pcm) / 32000
        segments = result["segments"]
        if duration > 7 and len(segments) <= 1:
            segment = segments[0] if segments and isinstance(segments[0], dict) else {}
            begin, segment_end = segment.get("start", 0), segment.get("end", duration)
            if (isinstance(begin, (int, float)) and isinstance(segment_end, (int, float))
                    and segment_end - begin > 7 and segment_end - begin >= duration * 0.9):
                text = segment.get("text") or result["text"]
                if text.strip():
                    result["segments"] = estimate_subtitle_segments(text, pcm, duration)
        payload = whisper_chunk_payload(result, start, len(pcm) / 32000)
        if payload["srt"]:
            payload["estimated_timing"] = True
        payload["end_of_audio"] = end_of_audio
        return payload

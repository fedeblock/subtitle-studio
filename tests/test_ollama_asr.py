import io
import wave
from types import SimpleNamespace

import pytest
import requests


class Reply:
    def __init__(self, data):
        self.data = data

    def json(self):
        return self.data

    def raise_for_status(self):
        pass


def test_discovery_only_offers_local_audio_models():
    from ollama_asr import discover_models

    class Session:
        def get(self, url, **kwargs):
            return Reply({"models": [{"name": "audio:latest", "size": 123}, {"name": "text:latest", "size": 50}, {"name": "embedding:latest", "size": 50}, {"name": "remote:cloud", "size": 0}, {"name": "alias:latest", "size": 42}]})

        def post(self, url, json, **kwargs):
            capabilities = ["completion"] if json["model"] == "text:latest" else ["audio", "embedding"] if json["model"] == "embedding:latest" else ["audio", "completion"]
            return Reply({"capabilities": capabilities, "remote_host": "https://ollama.com" if json["model"] == "alias:latest" else ""})

    assert discover_models("http://127.0.0.1:11434", Session()) == [{"name": "audio:latest", "size": 123}]
    with pytest.raises(ValueError, match="local"):
        discover_models("https://ollama.com", Session())


def test_text_model_discovery_excludes_embeddings_and_specialized_asr():
    from ollama_asr import discover_text_models

    class Session:
        def get(self, url, **kwargs):
            return Reply({"models": [{"name": name, "size": 1} for name in (
                "text:latest", "embedding:latest", "frozenlab/qwen3-asr:1.7b",
                "multimodal:latest", "remote:cloud", "alias:latest",
            )]})

        def post(self, url, json, **kwargs):
            name = json["model"]
            capabilities = ["embedding"] if name.startswith("embedding") else ["completion", "audio"] if name.startswith(("frozenlab", "multimodal")) else ["completion"]
            return Reply({"capabilities": capabilities, "remote_host": "https://example.com" if name.startswith("alias") else "", "details": {"parent_model": "Qwen3-ASR-1.7B.gguf" if name.startswith("frozenlab") else ""}})

    assert [item["name"] for item in discover_text_models("http://localhost:11434", Session())] == ["text:latest", "multimodal:latest"]


def test_discovery_keeps_valid_models_when_other_inspections_fail(caplog):
    from ollama_asr import discover_models

    class FailedReply(Reply):
        def raise_for_status(self):
            raise requests.HTTPError("modelo eliminado")

    class Session:
        def get(self, url, **kwargs):
            return Reply({"models": [
                {"name": "removed:latest", "size": 1},
                {"name": "broken:latest", "size": 1},
                {"name": "healthy:latest", "size": 42},
            ]})

        def post(self, url, json, **kwargs):
            if json["model"] == "removed:latest":
                return FailedReply(None)
            if json["model"] == "broken:latest":
                return Reply({"details": "corrupt", "capabilities": ["audio", "completion"]})
            return Reply({"capabilities": ["audio", "completion"]})

    assert discover_models("http://localhost:11434", Session()) == [
        {"name": "healthy:latest", "size": 42}
    ]
    assert "removed:latest" in caplog.text and "broken:latest" in caplog.text


def test_discovery_reports_inspection_failure_for_required_model():
    from ollama_asr import discover_models

    class Session:
        def get(self, url, **kwargs):
            return Reply({"models": [{"name": "target:latest", "size": 1}, {"name": "other:latest", "size": 1}]})

        def post(self, url, json, **kwargs):
            if json["model"] == "target:latest":
                raise requests.Timeout("inspección agotada")
            return Reply({"capabilities": ["audio", "completion"]})

    with pytest.raises(requests.Timeout):
        discover_models("http://localhost:11434", Session(), required_models={"target:latest"})


def test_discovery_reports_failure_when_all_inspections_fail():
    from ollama_asr import discover_models

    class Session:
        def get(self, url, **kwargs):
            return Reply({"models": [{"name": "broken:latest", "size": 1}]})

        def post(self, url, json, **kwargs):
            raise requests.ConnectionError("servicio desconectado")

    with pytest.raises(requests.ConnectionError):
        discover_models("http://localhost:11434", Session())


def test_discovery_propagates_global_list_failure():
    from ollama_asr import discover_models

    class Session:
        def get(self, url, **kwargs):
            raise requests.ConnectionError("servicio desconectado")

    with pytest.raises(requests.ConnectionError):
        discover_models("http://localhost:11434", Session())


def test_chunk_uses_selected_audio_language_and_marks_approximate_times(monkeypatch):
    from ollama_asr import OllamaSession
    import local_files

    monkeypatch.setattr(local_files, "decode_audio_chunk", lambda path, index, start: b"\x00\x20" * 16000)
    calls = []

    class Session:
        def post(self, url, **kwargs):
            calls.append((url, kwargs))
            return Reply({"text": "Salut", "segments": [{"start": 0, "end": 1, "text": "Salut"}]})

    result = OllamaSession("audio:latest", "http://localhost:11434", Session()).transcribe_chunk("clip", 30, audio_index=2, language="Romanian")
    assert result["end_of_audio"] is False
    assert result["estimated_timing"] is True
    assert "00:00:30,000 --> 00:00:31,000" in result["srt"]
    assert calls[0][1]["data"]["language"] == "Romanian"
    wav = calls[0][1]["files"]["file"][1]
    with wave.open(io.BytesIO(wav)) as audio:
        assert audio.getframerate() == 16000 and audio.getnframes() == 16000


def test_ollama_long_unaligned_text_becomes_readable_approximate_cues(monkeypatch):
    from ollama_asr import OllamaSession
    from app.subtitles import parse_srt
    import local_files

    text = "This blade has a dark past. It has shed much innocent blood. You are a fool for traveling alone. You are lucky to be alive."
    monkeypatch.setattr(local_files, "decode_audio_chunk", lambda *args: b"\x00\x20" * (30 * 16000))
    session = SimpleNamespace(post=lambda *a, **k: Reply({"text": text, "segments": [{"start": 0, "end": 30, "text": text}]}))
    result = OllamaSession("audio:latest", "http://localhost:11434", session).transcribe_chunk("clip", 30)
    cues = parse_srt(result["srt"])
    assert len(cues) > 1
    assert " ".join(cue["original"] for cue in cues) == text
    assert all(30 <= cue["start"] < cue["end"] <= 60 and cue["end"] - cue["start"] <= 7.01 for cue in cues)
    assert all(len(cue["original"]) <= 84 for cue in cues)
    assert all(a["end"] <= b["start"] for a, b in zip(cues, cues[1:]))
    assert result["estimated_timing"] is True
    assert result["end_of_audio"] is False


def test_ollama_does_not_replace_a_real_partial_segment_with_chunk_times(monkeypatch):
    from ollama_asr import OllamaSession
    from app.subtitles import parse_srt
    import local_files
    monkeypatch.setattr(local_files, 'decode_audio_chunk', lambda *args: b'\x00\x20' * (30 * 16000))
    session = SimpleNamespace(post=lambda *a, **k: Reply({'text':'A short phrase.', 'segments':[{'start':10,'end':19,'text':'A short phrase.'}]}))
    result = OllamaSession('audio:latest','http://localhost:11434',session).transcribe_chunk('clip',0)
    cues = parse_srt(result['srt'])
    assert cues[0]['start'] == 10 and cues[-1]['end'] == 19
    assert result['end_of_audio'] is False


def test_ollama_splits_long_cjk_transcript_without_losing_characters(monkeypatch):
    from ollama_asr import OllamaSession
    from app.subtitles import parse_srt
    import local_files
    text = '这是一个测试。我们正在检查字幕。这个视频没有空格。请保留所有文字。'
    monkeypatch.setattr(local_files, 'decode_audio_chunk', lambda *args: b'\x00\x20' * (30 * 16000))
    session = SimpleNamespace(post=lambda *a, **k: Reply({'text':text, 'segments':[{'start':0,'end':30,'text':text}]}))
    cues = parse_srt(OllamaSession('audio:latest','http://localhost:11434',session).transcribe_chunk('clip',0)['srt'])
    assert len(cues) > 1
    assert ''.join(c['original'] for c in cues) == text
    assert all(c['end'] - c['start'] <= 7.01 for c in cues)


def test_approximate_segments_keep_decimal_numbers_intact():
    from ollama_asr import estimate_subtitle_segments
    text = 'The value is 3.14. It is an approximation.'
    cues = estimate_subtitle_segments(text, b'\x00\x20' * 16000, 1)
    assert ' '.join(c['text'] for c in cues) == text


def test_empty_and_invalid_ollama_responses_do_not_lose_audio(monkeypatch):
    from ollama_asr import OllamaSession
    import local_files

    monkeypatch.setattr(local_files, "decode_audio_chunk", lambda *args: b"\x00\x20" * 16000)
    session = SimpleNamespace(post=lambda *args, **kwargs: Reply({"error": "broken"}))
    with pytest.raises(ValueError, match="respuesta"):
        OllamaSession("audio:latest", "http://localhost:11434", session).transcribe_chunk("clip", 0)


def test_qwen_ollama_removes_language_control_tokens_from_subtitles(monkeypatch):
    from ollama_asr import OllamaSession
    import local_files

    monkeypatch.setattr(local_files, "decode_audio_chunk", lambda *args: b"\x00\x20" * 16000)
    text = "language Romanian<asr_text>Bună ziua."
    session = SimpleNamespace(post=lambda *args, **kwargs: Reply({"text": text, "segments": [{"start": 0, "end": 1, "text": text}]}))
    result = OllamaSession("frozenlab/qwen3-asr:0.6b", "http://localhost:11434", session).transcribe_chunk("clip", 0, language="Romanian")
    assert result["srt"].endswith("Bună ziua.\n")
    assert "<asr_text>" not in result["srt"]


def test_silent_chunk_does_not_contact_ollama(monkeypatch):
    from ollama_asr import OllamaSession
    import local_files

    monkeypatch.setattr(local_files, "decode_audio_chunk", lambda *args: b"\x00\x00" * 16000)
    session = SimpleNamespace(post=lambda *args, **kwargs: pytest.fail("silent audio sent"))
    result = OllamaSession("audio:latest", "http://localhost:11434", session).transcribe_chunk("clip", 30)
    assert result == {"srt": "", "end_of_audio": False, "language": "auto"}


def test_runtime_passes_selected_ollama_model_and_reuses_session():
    from model_runtime import ASRRuntime

    created = []
    class Session:
        def transcribe_chunk(self, path, start, **kwargs):
            return {"start": start, "language": kwargs["language"]}

    runtime = ASRRuntime(lambda: None, lambda: None, ollama_factory=lambda name: created.append(name) or Session())
    try:
        assert runtime.transcribe_chunk("clip", 30, language="Romanian", model="ollama:audio:latest") == {"start": 30, "language": "Romanian"}
        runtime.transcribe_chunk("clip", 60, model="ollama:audio:latest")
        assert created == ["audio:latest"]
    finally:
        runtime.close()


def test_comparison_keeps_success_when_other_model_fails():
    from model_runtime import ASRRuntime

    class Session:
        def __init__(self, name): self.name = name
        def transcribe_chunk(self, path, start, **kwargs):
            if self.name == "bad": raise ValueError("modelo incompatible")
            return {"srt": "resultado", "end_of_audio": True}

    runtime = ASRRuntime(lambda: Session("qwen"), lambda: None, ollama_factory=lambda name: Session(name))
    try:
        result = runtime.compare_chunk("clip", 30, audio_index=2, language="Romanian", models=["ollama:bad", "ollama:good"])
        assert "incompatible" in result["ollama:bad"]["error"]
        assert result["ollama:good"]["srt"] == "resultado"
    finally:
        runtime.close()

"""Opt-in external model adapters; credentials never leave the native gateway."""

import base64
import io
import json
import math
import os
import wave

import requests

from model_runtime import whisper_chunk_payload
from ollama_asr import estimate_subtitle_segments

TEXT_MODELS = {
    'openai': ('OPENAI_API_KEY', 'OPENAI_TEXT_MODELS', 'gpt-4o-mini'),
    'openrouter': ('OPENROUTER_API_KEY', 'OPENROUTER_TEXT_MODELS', 'openai/gpt-4o-mini'),
}
ASR_MODELS = {
    'openai': ('OPENAI_API_KEY', 'OPENAI_ASR_MODELS', 'gpt-transcribe'),
    'openrouter': ('OPENROUTER_API_KEY', 'OPENROUTER_ASR_MODELS', 'openai/whisper-large-v3'),
    'elevenlabs': ('ELEVENLABS_API_KEY', 'ELEVENLABS_ASR_MODELS', 'scribe_v3'),
}
LANGUAGES = {'Romanian': 'ro', 'Spanish': 'es', 'English': 'en', 'Portuguese': 'pt',
             'French': 'fr', 'Italian': 'it', 'German': 'de', 'Dutch': 'nl',
             'Japanese': 'ja', 'Chinese': 'zh'}


def catalog(kind):
    config = TEXT_MODELS if kind == 'text' else ASR_MODELS
    entries = []
    for provider, (key, variable, default) in config.items():
        if not os.environ.get(key, '').strip():
            continue
        for name in os.environ.get(variable, default).split(','):
            name = name.strip()
            if name and len(name) <= 180 and all(c.isalnum() or c in '-._/: ' for c in name):
                entries.append({'name': f'{provider}:{name}', 'provider': provider, 'external': True})
    return entries


def credential(provider, kind, model):
    config = TEXT_MODELS if kind == 'text' else ASR_MODELS
    if provider not in config or f'{provider}:{model}' not in {x['name'] for x in catalog(kind)}:
        raise ValueError('Modelo externo no configurado o clave ausente en .env')
    return os.environ[config[provider][0]].strip()


def post(url, *, headers, **kwargs):
    # Redirects are forbidden so that credentials and user content stay at the chosen origin.
    session = requests.Session()
    session.trust_env = False
    try:
        response = session.post(url, headers=headers, timeout=(15, 900), allow_redirects=False, **kwargs)
        if not 200 <= response.status_code < 300:
            raise ValueError(f'El proveedor externo respondió HTTP {response.status_code}')
        result = response.json()
        if not isinstance(result, dict):
            raise ValueError('Respuesta inválida del proveedor externo')
        return result
    except requests.RequestException as exc:
        raise ValueError(f'No se pudo conectar con el proveedor externo ({type(exc).__name__})') from exc
    finally:
        session.close()


def complete(model, prompt):
    provider, name = model.split(':', 1)
    key = credential(provider, 'text', name)
    url = {'openai': 'https://api.openai.com/v1/chat/completions',
           'openrouter': 'https://openrouter.ai/api/v1/chat/completions'}[provider]
    result = post(url, headers={'Authorization': f'Bearer {key}'}, json={
        'model': name, 'temperature': 0,
        'messages': [{'role': 'system', 'content': 'Eres un especialista profesional en subtítulos audiovisuales. Responde con JSON válido.'},
                     {'role': 'user', 'content': prompt}],
        'response_format': {'type': 'json_object'},
    })
    try:
        return json.loads(result['choices'][0]['message']['content'])
    except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError('El proveedor no devolvió JSON de subtítulos válido') from exc


def word_segments(words, duration):
    segments, current = [], []
    for word in words:
        if not isinstance(word, dict) or word.get('type', 'word') not in ('word', 'spacing'):
            continue
        text = word.get('text', word.get('word', ''))
        if word.get('type') == 'spacing':
            if current:
                current[-1]['text'] += text if isinstance(text, str) else ''
            continue
        begin, end = word.get('start'), word.get('end')
        if not isinstance(text, str) or not text.strip() or not isinstance(begin, (float, int)) or not isinstance(end, (float, int)) or not math.isfinite(begin) or not math.isfinite(end):
            continue
        begin, end = max(0, begin), min(duration, end)
        if end <= begin:
            continue
        if current and (end - current[0]['start'] > 7 or sum(len(w['text']) for w in current) + len(text) > 84):
            segments.append({'start': current[0]['start'], 'end': current[-1]['end'], 'text': ''.join(w['text'] for w in current).strip()})
            current = []
        # ElevenLabs includes spacing tokens; OpenAI's words do not.
        prefix = '' if not current or current[-1]['text'].endswith((' ', '\n')) else ' '
        current.append({'start': begin, 'end': end, 'text': prefix + text})
    if current:
        segments.append({'start': current[0]['start'], 'end': current[-1]['end'], 'text': ''.join(w['text'] for w in current).strip()})
    return segments


class ExternalASRSession:
    def __init__(self, model):
        self.provider, self.model = model.split(':', 1)
        credential(self.provider, 'asr', self.model)

    def transcribe_chunk(self, path, start, audio_index=None, language=None):
        from local_files import decode_audio_chunk
        pcm = decode_audio_chunk(path, audio_index, start)
        end = len(pcm) < 30 * 32000
        if not pcm or all(abs(int.from_bytes(pcm[i:i+2], 'little', signed=True)) <= 2 for i in range(0, len(pcm), 2)):
            return {'srt': '', 'end_of_audio': end, 'language': language or 'auto'}
        duration = len(pcm) / 32000
        audio = io.BytesIO()
        with wave.open(audio, 'wb') as wav:
            wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(16000); wav.writeframes(pcm)
        key = credential(self.provider, 'asr', self.model)
        code = LANGUAGES.get(language) if language else None
        if language and not code:
            raise ValueError('Idioma no admitido por el proveedor externo')
        if self.provider == 'elevenlabs':
            fields = {'model_id': self.model, 'timestamps_granularity': 'word', 'tag_audio_events': 'false'}
            if code: fields['language_code'] = code
            result = post('https://api.elevenlabs.io/v1/speech-to-text', headers={'xi-api-key': key},
                          data=fields, files={'file': ('chunk.wav', audio.getvalue(), 'audio/wav')})
        elif self.provider == 'openrouter':
            body = {'model': self.model, 'input_audio': {'data': base64.b64encode(audio.getvalue()).decode('ascii'), 'format': 'wav'}}
            if code: body['language'] = code
            # Some OpenRouter models reject verbose timestamps; plain JSON is portable.
            result = post('https://openrouter.ai/api/v1/audio/transcriptions', headers={'Authorization': f'Bearer {key}'}, json=body)
        else:
            fields = {'model': self.model, 'response_format': 'json'}
            if code: fields['language'] = code
            if self.model == 'whisper-1':
                fields['response_format'] = 'verbose_json'
            result = post('https://api.openai.com/v1/audio/transcriptions', headers={'Authorization': f'Bearer {key}'},
                          data=fields, files={'file': ('chunk.wav', audio.getvalue(), 'audio/wav')})
        text = result.get('text', '')
        if not isinstance(text, str):
            raise ValueError('Transcripción externa inválida')
        segments = word_segments(result.get('words', []), duration) if isinstance(result.get('words', []), list) else []
        if not segments and isinstance(result.get('segments'), list):
            segments = result['segments']
        estimated = not segments and bool(text.strip())
        if estimated: segments = estimate_subtitle_segments(text, pcm, duration)
        payload = whisper_chunk_payload({'text': text, 'segments': segments, 'language': result.get('language_code', result.get('language', language or 'auto'))}, start, duration)
        if estimated: payload['estimated_timing'] = True
        payload['end_of_audio'] = end
        return payload

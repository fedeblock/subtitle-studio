import json
from types import SimpleNamespace

import pytest

import external_providers as providers


def test_catalog_only_exposes_configured_model_names_not_keys(monkeypatch):
    for key in ('OPENAI_API_KEY', 'OPENROUTER_API_KEY', 'ELEVENLABS_API_KEY'):
        monkeypatch.delenv(key, raising=False)
    assert providers.catalog('text') == []
    monkeypatch.setenv('OPENAI_API_KEY', 'secret-test-key')
    monkeypatch.setenv('OPENAI_TEXT_MODELS', 'model-a,model-b')
    result = providers.catalog('text')
    assert [item['name'] for item in result] == ['openai:model-a', 'openai:model-b']
    assert 'secret-test-key' not in json.dumps(result)
    with pytest.raises(ValueError):
        providers.credential('openai', 'text', 'unconfigured')


def test_remote_text_request_has_fixed_destination_and_validates_keys(monkeypatch):
    monkeypatch.setenv('OPENROUTER_API_KEY', 'secret-test-key')
    calls = []
    def post(url, **kwargs):
        calls.append((url, kwargs))
        return {'choices': [{'message': {'content': '{"1":"Hola"}'}}]}
    monkeypatch.setattr(providers, 'post', post)
    assert providers.complete('openrouter:openai/gpt-4o-mini', 'hello') == {'1': 'Hola'}
    assert calls[0][0] == 'https://openrouter.ai/api/v1/chat/completions'
    assert calls[0][1]['headers']['Authorization'] == 'Bearer secret-test-key'


def test_elevenlabs_word_timestamps_use_selected_audio_and_offset(monkeypatch):
    import local_files
    monkeypatch.setenv('ELEVENLABS_API_KEY', 'test-key')
    monkeypatch.setattr(local_files, 'decode_audio_chunk', lambda path, index, start: b'\x08\x00' * 16000)
    calls = []
    def post(url, **kwargs):
        calls.append((url, kwargs))
        return {'text': 'Bună ziua', 'language_code': 'ro', 'words': [
            {'text': 'Bună', 'start': .1, 'end': .4, 'type': 'word'},
            {'text': ' ', 'type': 'spacing'},
            {'text': 'ziua', 'start': .5, 'end': .9, 'type': 'word'}]}
    monkeypatch.setattr(providers, 'post', post)
    result = providers.ExternalASRSession('elevenlabs:scribe_v3').transcribe_chunk('video', 30, audio_index=2, language='Romanian')
    assert calls[0][0] == 'https://api.elevenlabs.io/v1/speech-to-text'
    assert calls[0][1]['data']['language_code'] == 'ro'
    assert '00:00:30,100 --> 00:00:30,900' in result['srt']
    assert 'Bună ziua' in result['srt']
    assert not result.get('estimated_timing')
    assert result['end_of_audio'] is True


def test_openrouter_without_times_explicitly_marks_estimate(monkeypatch):
    import local_files
    monkeypatch.setenv('OPENROUTER_API_KEY', 'test-key')
    monkeypatch.setattr(local_files, 'decode_audio_chunk', lambda *args: b'\x08\x00' * 16000)
    calls = []
    def post(url, **kwargs):
        calls.append((url, kwargs))
        return {'text': 'Hello world.'}
    monkeypatch.setattr(providers, 'post', post)
    result = providers.ExternalASRSession('openrouter:openai/whisper-large-v3').transcribe_chunk('video', 0, language='English')
    assert calls[0][0] == 'https://openrouter.ai/api/v1/audio/transcriptions'
    assert calls[0][1]['json']['language'] == 'en'
    assert result['estimated_timing'] is True
    assert 'Hello world.' in result['srt']


def test_http_errors_do_not_include_secrets_or_response_body(monkeypatch):
    class Session:
        trust_env = True
        def post(self, url, **kwargs):
            assert kwargs['allow_redirects'] is False
            return SimpleNamespace(status_code=401, text='secret-test-key')
        def close(self): pass
    monkeypatch.setattr(providers.requests, 'Session', Session)
    with pytest.raises(ValueError, match='HTTP 401') as error:
        providers.post('https://api.openai.com/v1/chat/completions', headers={'Authorization': 'secret-test-key'})
    assert 'secret-test-key' not in str(error.value)

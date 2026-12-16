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


def test_discovery_uses_provider_catalog_and_enables_only_selected_model(monkeypatch, tmp_path):
    monkeypatch.setenv('STUDIO_DATA', str(tmp_path))
    monkeypatch.setenv('OPENROUTER_API_KEY', 'private-key')
    monkeypatch.setenv('OPENROUTER_TEXT_MODELS', 'configured/model')
    seen = []
    class Session:
        trust_env = True
        def get(self, url, **kwargs):
            seen.append((url, kwargs, self.trust_env))
            return SimpleNamespace(status_code=200, json=lambda: {'data': [
                {'id': 'vendor/one', 'name': 'One', 'architecture': {'input_modalities':['text'],'output_modalities':['text']}},
                {'id': 'vendor/two', 'name': 'Two', 'architecture': {'input_modalities':['text'],'output_modalities':['text']}},
                {'id': 'invalid model', 'name': 'Bad'},
            ]})
        def close(self): pass
    monkeypatch.setattr(providers.requests, 'Session', Session)
    result = providers.discover('openrouter', 'text')
    assert [x['name'] for x in result] == ['openrouter:vendor/one', 'openrouter:vendor/two']
    assert seen[0][0] == 'https://openrouter.ai/api/v1/models'
    assert seen[0][1]['allow_redirects'] is False and seen[0][2] is False
    assert 'private-key' not in json.dumps(result)
    providers.enable_model('text', 'openrouter:vendor/two')
    names = [x['name'] for x in providers.catalog('text')]
    assert names == ['openrouter:configured/model', 'openrouter:vendor/two']
    assert providers.credential('openrouter', 'text', 'vendor/two') == 'private-key'
    assert 'vendor/one' not in json.dumps(names)


def test_discovery_filters_speech_models_and_rejects_missing_key(monkeypatch, tmp_path):
    monkeypatch.setenv('STUDIO_DATA', str(tmp_path))
    monkeypatch.delenv('OPENAI_API_KEY', raising=False)
    with pytest.raises(ValueError, match='clave'):
        providers.discover('openai', 'asr')
    monkeypatch.setenv('OPENAI_API_KEY', 'test-key')
    class Session:
        trust_env = True
        def get(self, *args, **kwargs):
            return SimpleNamespace(status_code=200, json=lambda: {'data': [{'id':'whisper-1'}, {'id':'gpt-transcribe'}, {'id':'gpt-4o'}, {'id':'gpt-audio'}]})
        def close(self): pass
    monkeypatch.setattr(providers.requests, 'Session', Session)
    assert [x['name'] for x in providers.discover('openai', 'asr')] == ['openai:whisper-1', 'openai:gpt-transcribe']


def test_elevenlabs_catalog_falls_back_to_documented_batch_asr_models(monkeypatch):
    monkeypatch.setenv('ELEVENLABS_API_KEY', 'test-key')
    class Session:
        trust_env = True
        def get(self, *args, **kwargs):
            return SimpleNamespace(status_code=200, json=lambda: [{'model_id':'eleven_multilingual_v2'}])
        def close(self): pass
    monkeypatch.setattr(providers.requests, 'Session', Session)
    entries = providers.discover('elevenlabs', 'asr')
    assert {e['name'] for e in entries} >= {'elevenlabs:scribe_v3','elevenlabs:scribe_v2','elevenlabs:scribe_v2_medical'}
    assert all('documentación' in e['label'] for e in entries)


def test_openrouter_uses_transcription_catalog_and_does_not_allow_redirects(monkeypatch):
    monkeypatch.setenv('OPENROUTER_API_KEY', 'test-key')
    calls = []
    class Session:
        trust_env = True
        def get(self, url, **kwargs):
            calls.append(kwargs)
            return SimpleNamespace(status_code=200, json=lambda: {'data':[{'id':'vendor/asr','name':'ASR'}]})
        def close(self): pass
    monkeypatch.setattr(providers.requests, 'Session', Session)
    assert providers.discover('openrouter', 'asr')[0]['name'] == 'openrouter:vendor/asr'
    assert calls[0]['params'] == {'output_modalities':'transcription'}
    assert calls[0]['allow_redirects'] is False


def test_elevenlabs_documented_fallback_works_with_stt_only_key(monkeypatch):
    monkeypatch.setenv('ELEVENLABS_API_KEY', 'test-key')
    class Session:
        trust_env = True
        def get(self, *args, **kwargs):
            return SimpleNamespace(status_code=403)
        def close(self): pass
    monkeypatch.setattr(providers.requests, 'Session', Session)
    assert 'elevenlabs:scribe_v3' in [item['name'] for item in providers.discover('elevenlabs', 'asr')]


def test_saved_model_configuration_rejects_bad_ids_and_preserves_invalid_file(monkeypatch, tmp_path):
    monkeypatch.setenv('STUDIO_DATA', str(tmp_path))
    monkeypatch.setenv('OPENAI_API_KEY', 'test-key')
    with pytest.raises(ValueError):
        providers.enable_model('text', 'openai:../malicious model')
    path = tmp_path / 'external-models.json'
    path.write_text('{invalid', encoding='utf-8')
    with pytest.raises(ValueError):
        providers.enable_model('text', 'openai:gpt-example')
    assert path.read_text(encoding='utf-8') == '{invalid'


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
    assert result['end_of_audio'] is False


def test_elevenlabs_receives_irish_language_code(monkeypatch):
    import local_files
    monkeypatch.setenv('ELEVENLABS_API_KEY', 'test-key')
    monkeypatch.setattr(local_files, 'decode_audio_chunk', lambda *args: b'\x08\x00' * 16000)
    calls = []
    monkeypatch.setattr(providers, 'post', lambda url, **kwargs: calls.append(kwargs) or {'text':'Dia duit', 'words':[]})
    providers.ExternalASRSession('elevenlabs:scribe_v3').transcribe_chunk('video', 0, language='Irish')
    assert calls[0]['data']['language_code'] == 'ga'


def test_external_asr_only_finishes_after_empty_audio(monkeypatch):
    import local_files
    monkeypatch.setenv('ELEVENLABS_API_KEY', 'test-key')
    chunks = iter([bytes(959992), bytes(32000), b''])
    monkeypatch.setattr(local_files, 'decode_audio_chunk', lambda *args: next(chunks))
    session = providers.ExternalASRSession('elevenlabs:scribe_v3')
    assert session.transcribe_chunk('video', 0)['end_of_audio'] is False
    assert session.transcribe_chunk('video', 30)['end_of_audio'] is False
    assert session.transcribe_chunk('video', 60)['end_of_audio'] is True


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
    with pytest.raises(providers.ExternalProviderError, match='HTTP 401') as error:
        providers.post('https://api.openai.com/v1/chat/completions', headers={'Authorization': 'secret-test-key'})
    assert 'secret-test-key' not in str(error.value)


def test_external_401_exposes_safe_permission_code_and_status(monkeypatch):
    class Session:
        trust_env = True
        def post(self, url, **kwargs):
            return SimpleNamespace(status_code=401, json=lambda: {'detail': {'status': 'missing_permissions', 'message': 'sensitive body'}})
        def close(self): pass
    monkeypatch.setattr(providers.requests, 'Session', Session)
    with pytest.raises(Exception) as error:
        providers.post('https://api.elevenlabs.io/v1/speech-to-text', headers={'xi-api-key': 'secret-test-key'})
    assert getattr(error.value, 'status_code', None) == 401
    assert 'permiso' in str(error.value).lower()
    assert 'secret-test-key' not in str(error.value)
    assert 'sensitive body' not in str(error.value)


def test_provider_error_preserves_rate_limit_and_never_exposes_unknown_body(monkeypatch):
    class Session:
        trust_env = True
        def post(self, url, **kwargs):
            return SimpleNamespace(status_code=429, json=lambda: {'error': {'code': ['unexpected'], 'message': 'sensitive body'}})
        def close(self): pass
    monkeypatch.setattr(providers.requests, 'Session', Session)
    with pytest.raises(providers.ExternalProviderError) as error:
        providers.post('https://api.openai.com/v1/chat/completions', headers={'Authorization': 'secret-test-key'})
    assert error.value.status_code == 429
    assert 'sensitive body' not in str(error.value)
    assert 'secret-test-key' not in str(error.value)


def test_quota_error_includes_only_credit_counts_not_provider_message():
    response = SimpleNamespace(status_code=401, json=lambda: {'detail': {'status': 'quota_exceeded', 'message': 'This request exceeds your quota of 50. You have 12 credits remaining, while 30 credits are required for this request. SECRET'}})
    error = providers.provider_error(response)
    assert '12' in str(error) and '30' in str(error)
    assert 'SECRET' not in str(error)


def test_model_refusal_is_distinguished_from_invalid_json(monkeypatch):
    monkeypatch.setenv('OPENROUTER_API_KEY', 'test-key')
    monkeypatch.setattr(providers, 'post', lambda *args, **kwargs: {'choices': [{'finish_reason': 'content_filter', 'message': {'content': None, 'refusal': 'private response'}}]})
    with pytest.raises(providers.ExternalProviderError) as error:
        providers.complete('openrouter:openai/gpt-4o-mini', 'synthetic')
    assert error.value.status_code == 422
    assert 'rechaz' in str(error.value).lower()
    assert 'private response' not in str(error.value)


def test_http_success_with_provider_error_preserves_rate_limit(monkeypatch):
    monkeypatch.setenv('OPENROUTER_API_KEY', 'test-key')
    monkeypatch.setattr(providers, 'post', lambda *args, **kwargs: {'error': {'code': 429, 'message': 'sensitive body'}})
    with pytest.raises(providers.ExternalProviderError) as error:
        providers.complete('openrouter:openai/gpt-4o-mini', 'synthetic')
    assert error.value.status_code == 429
    assert 'sensitive body' not in str(error.value)


def test_json_wrapped_in_code_fence_is_accepted(monkeypatch):
    monkeypatch.setenv('OPENROUTER_API_KEY', 'test-key')
    monkeypatch.setattr(providers, 'post', lambda *args, **kwargs: {'choices': [{'finish_reason': 'stop', 'message': {'content': '```json\n{"1":"Hola"}\n```'}}]})
    assert providers.complete('openrouter:openai/gpt-4o-mini', 'synthetic') == {'1': 'Hola'}


def test_gemini_requests_strict_schema_and_openrouter_healing(monkeypatch):
    monkeypatch.setenv('OPENROUTER_API_KEY', 'test-key')
    monkeypatch.setenv('OPENROUTER_TEXT_MODELS', 'google/gemini-2.5-flash-lite')
    sent=[]
    def fake_post(url, **kwargs):
        sent.append(kwargs['json'])
        return {'choices': [{'finish_reason': 'stop', 'message': {'content': '{"1":"Hola","2":"Adiós"}'}}]}
    monkeypatch.setattr(providers, 'post', fake_post)
    assert providers.complete('openrouter:google/gemini-2.5-flash-lite', 'texto sintético', expected_keys=['1','2']) == {'1':'Hola','2':'Adiós'}
    request=sent[0]
    assert request['plugins'] == [{'id':'response-healing'}]
    assert request['response_format']['type'] == 'json_schema'
    schema=request['response_format']['json_schema']['schema']
    assert schema['required'] == ['1','2'] and schema['additionalProperties'] is False
    assert schema['properties'] == {'1':{'type':'string'},'2':{'type':'string'}}


def test_openrouter_healing_does_not_change_openai_request(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'test-key')
    sent=[]
    monkeypatch.setattr(providers, 'post', lambda url, **kwargs: sent.append(kwargs['json']) or {'choices':[{'message':{'content':'{"1":"Hola"}'}}]})
    assert providers.complete('openai:gpt-4o-mini', 'sintético', expected_keys=['1']) == {'1':'Hola'}
    assert 'plugins' not in sent[0]
    assert sent[0]['response_format'] == {'type':'json_object'}


def test_unescaped_newline_in_json_string_is_recovered(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'test-key')
    monkeypatch.setattr(providers, 'post', lambda *args, **kwargs: {'choices':[{'message':{'content':'{"1":"Hola\nmundo"}'}}]})
    assert providers.complete('openai:gpt-4o-mini', 'sintético') == {'1':'Hola\nmundo'}


def test_invalid_json_diagnostic_does_not_include_subtitle_content(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'test-key')
    monkeypatch.setattr(providers, 'post', lambda *args, **kwargs: {'choices':[{'message':{'content':'{"1": BROKEN_PRIVATE_TEXT}'}}]})
    with pytest.raises(ValueError) as error:
        providers.complete('openai:gpt-4o-mini', 'sintético')
    assert 'JSON' in str(error.value) and 'posición' in str(error.value)
    assert 'BROKEN_PRIVATE_TEXT' not in str(error.value)

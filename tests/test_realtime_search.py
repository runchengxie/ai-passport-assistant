"""Exercise the voice state machine with real search parsing and injected network I/O."""
import asyncio
import copy
import json

import pytest

from passport_assistant.realtime import RealtimeClient, RealtimeConfig, RealtimeFailure
from passport_assistant.search import SearchClient
from test_realtime import events, transport as base_realtime_transport


def realtime_transport(e, *, search_enabled=True):
    e[0]["session"]["max_output_tokens"] = 1024 if search_enabled else 512
    return base_realtime_transport(e)
from test_search import result, transport as search_transport


def tool_events():
    base = events()
    return base[:2] + [base[2], {'type': 'response.done', 'response': {
        'id': 'r1', 'status': 'completed', 'usage': {'input_tokens': 10, 'output_tokens': 15},
        'output': [{'type': 'function_call', 'name': 'search_web', 'call_id': 'call_1',
                    'arguments': '{"query":"上海今天的天气","category":"general"}'}]}}] + [
        json.loads(json.dumps(e).replace('r1', 'r2')) for e in base[2:]]


async def test_search_tool_roundtrip_then_final_audio_and_aggregated_usage(tmp_path):
    state, factory = search_transport(result())
    ws, calls, connect = realtime_transport(tool_events())
    search = SearchClient('secret', http_client=factory, report=tmp_path / 'sources.html')
    client = RealtimeClient(RealtimeConfig('secret'), connect=connect, search=search).for_voice('marin')
    audio, text, usage = await client.run(bytes(9600))
    assert len(audio) == 5760 and text == '你好'
    assert usage == {'input_tokens': 30, 'output_tokens': 45}
    tool_output = next(e['item'] for e in ws.sent if e['type'] == 'conversation.item.create')
    assert tool_output['type'] == 'function_call_output' and tool_output['call_id'] == 'call_1'
    evidence = json.loads(tool_output['output'])
    assert evidence['status'] == 'searched' and evidence['sources'][0]['url'] == 'https://example.com/weather'
    assert len(state['requests']) == 1 and len(calls) == 1 and ws.closed
    assert ws.sent[-1]['response']['tool_choice'] == 'none'


async def test_regular_question_does_not_search_even_when_enabled():
    state, factory = search_transport(result())
    ws, _, connect = realtime_transport(events())
    audio, text, _ = await RealtimeClient(RealtimeConfig('secret'), connect=connect,
        search=SearchClient('secret', http_client=factory)).run(bytes(9600))
    assert audio and text == '你好' and not state['requests']
    assert ws.sent[0]['session']['tools'][0]['name'] == 'search_web'


@pytest.mark.parametrize('mutation', ['unknown', 'malformed', 'extra_argument', 'oversized_query',
    'multiple', 'missing_call_id', 'repeated', 'wrong_response', 'disabled'])
async def test_unsafe_tool_sequence_never_performs_extra_search(mutation):
    e = tool_events()
    tool = e[3]['response']['output'][0]
    if mutation == 'unknown': tool['name'] = 'run_command'
    if mutation == 'malformed': tool['arguments'] = 'not json'
    if mutation == 'extra_argument': tool['arguments'] = '{"query":"now","category":"general","url":"https://evil.test"}'
    if mutation == 'oversized_query': tool['arguments'] = json.dumps({'query': 'x' * 401, 'category': 'general'})
    if mutation == 'multiple': e[3]['response']['output'].append(copy.deepcopy(tool))
    if mutation == 'missing_call_id': tool.pop('call_id')
    if mutation == 'wrong_response': e[3]['response']['id'] = 'unexpected'
    if mutation == 'repeated':
        again = copy.deepcopy(e[3]); again['response']['id'] = 'r2'
        e = e[:5] + [again]
    state, factory = search_transport(result())
    _, _, connect = realtime_transport(e, search_enabled=mutation != 'disabled')
    with pytest.raises(RealtimeFailure):
        await RealtimeClient(RealtimeConfig('secret'), connect=connect,
            search=None if mutation == 'disabled' else SearchClient('secret', http_client=factory)).run(bytes(9600))
    assert len(state['requests']) == (1 if mutation == 'repeated' else 0)


async def test_failed_search_returns_explicit_unavailable_tool_output():
    state, factory = search_transport(b'private provider detail', status=503)
    ws, _, connect = realtime_transport(tool_events())
    await RealtimeClient(RealtimeConfig('secret'), connect=connect,
        search=SearchClient('secret', http_client=factory)).run(bytes(9600))
    output = next(e['item']['output'] for e in ws.sent if e['type'] == 'conversation.item.create')
    assert json.loads(output) == {'status': 'unavailable'}
    assert len(state['requests']) == 1 and 'private provider' not in str(ws.sent)


async def test_cancel_during_search_closes_both_transports():
    state, factory = search_transport(block=True)
    ws, _, connect = realtime_transport(tool_events())
    task = asyncio.create_task(RealtimeClient(RealtimeConfig('secret'), connect=connect,
        search=SearchClient('secret', http_client=factory)).run(bytes(9600)))
    while not state['requests']: await asyncio.sleep(0)
    task.cancel()
    with pytest.raises(asyncio.CancelledError): await task
    assert ws.closed and state['closed'] and len(state['requests']) == 1


def test_search_cli_requires_live_mode_and_source_report(tmp_path):
    import os
    import subprocess
    import sys
    env = {**os.environ, 'PYTHONPATH': 'backend'}
    for extra in [[], ['--openai-live', 'missing.toml']]:
        completed = subprocess.run([sys.executable, '-m', 'passport_assistant',
            '--config', 'missing.toml', '--audio', 'missing.pcm', '--web-search', *extra],
            env=env, capture_output=True, text=True)
        assert completed.returncode == 2
        assert '--web-search requires --openai-live and --search-report' in completed.stderr


async def test_spoken_search_preamble_is_discarded_before_final_answer():
    import base64
    e = tool_events()
    e[3]['response']['output'].insert(0, {'type': 'message'})
    e[3:3] = [
        {'type': 'response.output_audio.delta', 'response_id': 'r1',
         'delta': base64.b64encode(b'12' * 200).decode()},
        {'type': 'response.output_audio_transcript.delta', 'response_id': 'r1', 'delta': '我查一下'}]
    state, factory = search_transport(result())
    _, _, connect = realtime_transport(e)
    audio, text, _ = await RealtimeClient(RealtimeConfig('secret'), connect=connect,
        search=SearchClient('secret', http_client=factory)).run(bytes(9600))
    assert audio == bytes(5760) and text == '你好' and len(state['requests']) == 1


async def test_final_audio_limit_still_applies_after_discarded_preamble(monkeypatch):
    import passport_assistant.realtime as realtime
    monkeypatch.setattr(realtime, 'SEARCH_MAX_OUTPUT_BYTES', 5000)
    e = tool_events()
    e.insert(3, {'type': 'response.output_audio.delta', 'response_id': 'r1', 'delta': 'AAAA'})
    state, factory = search_transport(result())
    ws, _, connect = realtime_transport(e)
    with pytest.raises(RealtimeFailure):
        await RealtimeClient(RealtimeConfig('secret'), connect=connect,
            search=SearchClient('secret', http_client=factory)).run(bytes(9600))
    assert ws.sent[-1]['type'] == 'response.cancel' and len(state['requests']) == 1


@pytest.mark.parametrize('input_name', ['config.toml', 'providers.toml', 'audio.pcm'])
@pytest.mark.parametrize('alias', ['direct', 'symlink', 'hardlink'])
def test_report_cannot_replace_startup_inputs(tmp_path, input_name, alias):
    import os
    import subprocess
    import sys
    for name in ['config.toml', 'providers.toml', 'audio.pcm']:
        (tmp_path / name).write_text('original private input')
    protected = tmp_path / input_name
    report = protected
    if alias != 'direct':
        report = tmp_path / 'alias.html'
        if alias == 'symlink': report.symlink_to(protected)
        else: os.link(protected, report)
    completed = subprocess.run([sys.executable, '-m', 'passport_assistant',
        '--config', str(tmp_path / 'config.toml'), '--audio', str(tmp_path / 'audio.pcm'),
        '--openai-live', str(tmp_path / 'providers.toml'), '--web-search', '--search-report', str(report)],
        env={**os.environ, 'PYTHONPATH': 'backend'}, capture_output=True, text=True)
    assert completed.returncode == 2
    assert 'Source report must not replace a startup input' in completed.stderr
    assert protected.read_text() == 'original private input'


async def test_weather_category_reaches_bounded_search_client():
    e = tool_events()
    e[3]['response']['output'][0]['arguments'] = json.dumps({'query': '上海天气', 'category': 'weather'})
    state, factory = search_transport(result())
    _, _, connect = realtime_transport(e)
    audio, _, _ = await RealtimeClient(RealtimeConfig('secret'), connect=connect,
        search=SearchClient('secret', http_client=factory)).run(bytes(9600))
    assert audio and 'weather.com.cn' in state['requests'][0][2]['json']['tools'][0]['filters']['allowed_domains']


async def test_voice_relative_dates_use_same_host_local_day(monkeypatch):
    import os
    import time
    from datetime import datetime, timezone
    old_tz = os.environ.get('TZ')
    os.environ['TZ'] = 'Asia/Shanghai'; time.tzset()
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None): return datetime(2026, 12, 4, 16, 30, tzinfo=timezone.utc)
    monkeypatch.setattr('passport_assistant.realtime.datetime', Clock)
    state, factory = search_transport(result())
    ws, _, connect = realtime_transport(events())
    try:
        await RealtimeClient(RealtimeConfig('secret'), connect=connect,
            search=SearchClient('secret', http_client=factory)).run(bytes(9600))
        assert '2026-12-05T00:30+08:00' in ws.sent[0]['session']['instructions']
    finally:
        if old_tz is None: os.environ.pop('TZ', None)
        else: os.environ['TZ'] = old_tz
        time.tzset()


async def test_search_voice_has_room_for_source_and_forecast_without_breaking_audio():
    import base64
    e = tool_events()
    e[0]['session']['max_output_tokens'] = 1024
    e[5]['delta'] = base64.b64encode(bytes(13 * 48000)).decode()
    state, factory = search_transport(result())
    ws, _, connect = realtime_transport(e)
    audio, _, _ = await RealtimeClient(RealtimeConfig('secret'), connect=connect,
        search=SearchClient('secret', http_client=factory)).run(bytes(9600))
    assert len(audio) == 13 * 48000
    assert ws.sent[-1]['response']['max_output_tokens'] == 1024


async def test_search_resampling_remains_bounded_with_longer_final_answer():
    from passport_assistant.realtime import resample
    assert len(await resample(bytes(13 * 48000), 24000, 16000, output_seconds=24)) == 13 * 32000
    with pytest.raises(ValueError): await resample(bytes(25 * 48000), 24000, 16000, output_seconds=24)
    with pytest.raises(ValueError): await resample(bytes(13 * 48000), 24000, 16000)


async def test_live_pipeline_converts_longer_search_answer_before_playback(monkeypatch):
    import passport_assistant.realtime as realtime
    from test_realtime import recording
    captured = []
    class Client:
        search = True
        async def run(self, pcm): return bytes(13 * 48000), 'forecast', {}
    async def playback(audio, text, label):
        captured.append((len(audio), text))
        yield b'encoded frame'
    monkeypatch.setattr(realtime, 'playback', playback)
    output = [e async for e in realtime.LivePipeline(Client()).respond(recording())]
    assert captured == [(13 * 32000, 'forecast')] and output == [b'encoded frame']


async def test_search_audio_cap_failure_is_specific_and_safe():
    import base64
    e = tool_events()
    e[5]['delta'] = base64.b64encode(bytes(25 * 48000)).decode()
    state, factory = search_transport(result())
    ws, _, connect = realtime_transport(e)
    with pytest.raises(RealtimeFailure) as error:
        await RealtimeClient(RealtimeConfig('secret'), connect=connect,
            search=SearchClient('secret', http_client=factory)).run(bytes(9600))
    assert error.value.code == 'audio_output_too_long' and ws.sent[-1]['type'] == 'response.cancel'

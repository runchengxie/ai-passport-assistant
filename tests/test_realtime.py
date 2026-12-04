import asyncio
import base64
import json
from contextlib import asynccontextmanager

import pytest
from passport_assistant.audio import OpusCodec
from passport_assistant.pipeline import Pipeline
from passport_assistant.providers import MockProvider
from passport_assistant.realtime import OneShotPipeline, RealtimeClient, RealtimeConfig, resample
from test_protocol import ready


def recording(frames=5):
    s = ready()
    with OpusCodec() as codec:
        s.audio = [codec.encode(bytes(1920))] * frames
    return s


class FakeSocket:
    def __init__(self, events):
        self.events = iter(events)
        self.sent = []
        self.closed = False

    async def send(self, raw):
        self.sent.append(json.loads(raw))

    async def recv(self):
        value = next(self.events)
        if isinstance(value, Exception):
            raise value
        return json.dumps(value)


def transport(events):
    ws = FakeSocket(events)
    calls = []

    @asynccontextmanager
    async def connect(*args, **kwargs):
        calls.append((args, kwargs))
        try:
            yield ws
        finally:
            ws.closed = True
    return ws, calls, connect


def updated():
    return {'type': 'session.updated', 'session': {
        'type': 'realtime', 'model': 'gpt-realtime-2.1-mini',
        'max_output_tokens': 512, 'output_modalities': ['audio'],
        'audio': {'input': {'turn_detection': None, 'format': {'type': 'audio/pcm', 'rate': 24000}},
                  'output': {'voice': 'marin', 'format': {'type': 'audio/pcm', 'rate': 24000}}}}}


def events():
    return [updated(), {'type': 'input_audio_buffer.committed'},
            {'type': 'response.created', 'response': {'id': 'r1'}},
            {'type': 'response.output_audio.delta', 'response_id': 'r1',
             'delta': base64.b64encode(bytes(5760)).decode()},
            {'type': 'response.output_audio_transcript.delta', 'response_id': 'r1', 'delta': '你好'},
            {'type': 'response.done', 'response': {'id': 'r1', 'status': 'completed',
             'usage': {'input_tokens': 20, 'output_tokens': 30}}}]


async def test_realtime_protocol_is_one_bounded_manual_response():
    ws, calls, connect = transport(events())
    client = RealtimeClient(RealtimeConfig('test-secret'), connect=connect)
    audio, text, usage = await client.run(bytes(9600))
    assert len(audio) == 5760 and text == '你好'
    assert usage == {'input_tokens': 20, 'output_tokens': 30}
    assert ws.closed and len(calls) == 1
    assert calls[0][0][0] == 'wss://api.openai.com/v1/realtime?model=gpt-realtime-2.1-mini'
    assert calls[0][1]['additional_headers'] == {'Authorization': 'Bearer test-secret'}
    assert [e['type'] for e in ws.sent] == ['session.update', 'input_audio_buffer.append',
        'input_audio_buffer.commit', 'response.create']
    assert ws.sent[-1]['response']['max_output_tokens'] == 512
    assert 'test-secret' not in repr(client.config)


async def test_unaccepted_budget_never_sends_audio():
    e = updated()
    e['session']['max_output_tokens'] = 'inf'
    ws, calls, connect = transport([e])
    with pytest.raises(ValueError):
        await RealtimeClient(RealtimeConfig('secret'), connect=connect).run(bytes(9600))
    assert ws.closed and len(ws.sent) == 1


async def test_error_never_leaks_provider_message_or_retries():
    ws, calls, connect = transport([{'type': 'error', 'error': {'message': 'secret'}}])
    with pytest.raises(ValueError) as error:
        await RealtimeClient(RealtimeConfig('secret'), connect=connect).run(bytes(9600))
    assert 'secret' not in str(error.value)
    assert len(calls) == 1 and ws.closed


async def test_one_shot_is_consumed_on_failure_and_survives_restart(tmp_path):
    class Broken:
        calls = 0
        async def run(self, pcm):
            self.calls += 1
            raise ValueError('failed')
    client = Broken()
    marker = tmp_path / 'attempt.json'
    fallback = Pipeline(MockProvider())
    pipeline = OneShotPipeline(client, fallback, marker)
    with pytest.raises(ValueError):
        [e async for e in pipeline.respond(recording())]
    for p in (pipeline, OneShotPipeline(client, fallback, marker)):
        reply = [e async for e in p.respond(recording())]
        assert reply[0]['text'] == '[Offline test recording]'
    assert client.calls == 1
    assert json.loads(marker.read_text())['status'] == 'failed'
    assert marker.stat().st_mode & 0o777 == 0o600


async def test_input_cap_precedes_gate_and_network(tmp_path):
    class Never:
        async def run(self, pcm):
            pytest.fail('network called')
    marker = tmp_path / 'attempt.json'
    pipeline = OneShotPipeline(Never(), Pipeline(MockProvider()), marker)
    with pytest.raises(ValueError):
        [e async for e in pipeline.respond(recording(84))]
    assert not marker.exists()


async def test_cancel_closes_external_connection_without_rearming(tmp_path):
    started = asyncio.Event()
    closed = asyncio.Event()
    class Slow:
        async def run(self, pcm):
            started.set()
            try:
                await asyncio.Future()
            finally:
                closed.set()
    marker = tmp_path / 'attempt.json'
    pipeline = OneShotPipeline(Slow(), Pipeline(MockProvider()), marker)
    async def consume():
        return [e async for e in pipeline.respond(recording())]
    task = asyncio.create_task(consume())
    await started.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert closed.is_set()
    assert json.loads(marker.read_text())['status'] == 'cancelled'


async def test_resampling_has_expected_rate_and_alignment():
    assert len(await resample(bytes(3200), 16000, 24000)) == 4800
    assert len(await resample(bytes(4800), 24000, 16000)) == 3200


async def test_success_returns_device_opus_then_offline(tmp_path):
    ws, calls, connect = transport(events())
    pipeline = OneShotPipeline(RealtimeClient(RealtimeConfig('secret'), connect=connect),
                              Pipeline(MockProvider()), tmp_path / 'attempt.json')
    reply = [e async for e in pipeline.respond(recording())]
    assert reply[0]['text'] == '[AI voice test]'
    assert reply[2]['text'] == '你好'
    assert reply[-1] == {'type': 'tts', 'state': 'stop'}
    assert any(isinstance(e, bytes) for e in reply)
    second = [e async for e in pipeline.respond(recording())]
    assert second[0]['text'] == '[Offline test recording]'
    assert len(calls) == 1 and ws.closed


async def test_oversize_output_closes_and_cancels():
    e = events()
    e[3]['delta'] = base64.b64encode(bytes(576002)).decode()
    ws, calls, connect = transport(e)
    with pytest.raises(ValueError):
        await RealtimeClient(RealtimeConfig('secret'), connect=connect).run(bytes(9600))
    assert ws.closed and ws.sent[-1] == {'type': 'response.cancel'}


async def test_different_response_cannot_be_played():
    e = events()
    e[3]['response_id'] = 'unexpected'
    ws, _, connect = transport(e)
    with pytest.raises(ValueError):
        await RealtimeClient(RealtimeConfig('secret'), connect=connect).run(bytes(9600))
    assert ws.closed


async def test_existing_receipt_prevents_any_network(tmp_path):
    marker = tmp_path / 'attempt.json'
    marker.write_text('reserved')
    class Never:
        async def run(self, pcm):
            pytest.fail('network called')
    p = OneShotPipeline(Never(), Pipeline(MockProvider()), marker)
    assert ([e async for e in p.respond(recording())])[0]['text'] == '[Offline test recording]'


def test_private_config_rejects_nonofficial_endpoint_and_hides_key(tmp_path):
    config = tmp_path / 'provider.toml'
    config.write_text('[openai]\napi_key="secret"\nllm_model=""\nbase_url="https://evil.invalid/v1"\n')
    with pytest.raises(ValueError):
        RealtimeConfig.load(config)
    config.write_text('[openai]\napi_key="secret"\nllm_model=""\nvoice="marin"\n')
    assert 'secret' not in repr(RealtimeConfig.load(config))


async def test_cancellation_inside_realtime_receive_closes_socket_and_consumes_gate(tmp_path):
    receiving = asyncio.Event()
    closed = asyncio.Event()
    class BlockedSocket:
        async def send(self, raw):
            pass
        async def recv(self):
            receiving.set()
            await asyncio.Future()
    @asynccontextmanager
    async def connect(*args, **kwargs):
        try:
            yield BlockedSocket()
        finally:
            closed.set()
    marker = tmp_path / 'attempt.json'
    p = OneShotPipeline(RealtimeClient(RealtimeConfig('secret'), connect=connect),
                        Pipeline(MockProvider()), marker)
    async def consume():
        return [e async for e in p.respond(recording())]
    task = asyncio.create_task(consume())
    await asyncio.wait_for(receiving.wait(), 2)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert closed.is_set()
    assert json.loads(marker.read_text())['status'] == 'cancelled'
    assert ([e async for e in p.respond(recording())])[0]['text'] == '[Offline test recording]'


async def test_competing_reservations_allow_only_one_external_call(tmp_path, monkeypatch):
    import passport_assistant.realtime as module
    conversions = 0
    barrier = asyncio.Event()
    async def convert(pcm, source, target):
        nonlocal conversions
        conversions += 1
        if conversions == 2:
            barrier.set()
        await barrier.wait()
        return pcm
    monkeypatch.setattr(module, 'resample', convert)
    class Client:
        calls = 0
        async def run(self, pcm):
            self.calls += 1
            await asyncio.sleep(0)
            return bytes(1920), 'hello', {}
    client = Client()
    marker = tmp_path / 'attempt.json'
    async def consume():
        p = OneShotPipeline(client, Pipeline(MockProvider()), marker)
        return [e async for e in p.respond(recording())]
    results = await asyncio.gather(consume(), consume(), return_exceptions=True)
    assert client.calls == 1
    assert sum(isinstance(r, ValueError) for r in results) == 1
    assert json.loads(marker.read_text())['status'] == 'completed'


async def test_network_failure_receipt_keeps_safe_category_without_secret(tmp_path):
    @asynccontextmanager
    async def connect(*args, **kwargs):
        raise OSError('secret network details')
        yield
    marker = tmp_path / 'attempt.json'
    p = OneShotPipeline(RealtimeClient(RealtimeConfig('secret'), connect=connect),
                        Pipeline(MockProvider()), marker)
    with pytest.raises(ValueError):
        [e async for e in p.respond(recording())]
    result = marker.read_text()
    assert json.loads(result)['error_code'] == 'connection_failed'
    assert 'secret' not in result


async def test_service_error_receipt_preserves_only_allowlisted_code(tmp_path):
    ws, _, connect = transport([{'type': 'error', 'error': {
        'code': 'insufficient_quota', 'message': 'secret'}}])
    marker = tmp_path / 'attempt.json'
    p = OneShotPipeline(RealtimeClient(RealtimeConfig('secret'), connect=connect),
                        Pipeline(MockProvider()), marker)
    with pytest.raises(ValueError):
        [e async for e in p.respond(recording())]
    result = marker.read_text()
    assert json.loads(result)['error_code'] == 'insufficient_quota'
    assert 'secret' not in result and ws.closed


async def test_live_mode_handles_repeated_button_turns_without_offline_fallback():
    from passport_assistant.realtime import LivePipeline
    ws, calls, connect = transport(events())
    # Each turn has its own bounded connection and response.
    @asynccontextmanager
    async def fresh(*args, **kwargs):
        async with connect(*args, **kwargs):
            yield FakeSocket(events())
    p = LivePipeline(RealtimeClient(RealtimeConfig('secret'), connect=fresh))
    for _ in range(2):
        result = [e async for e in p.respond(recording())]
        assert result[0]['text'] == '[AI-generated voice]'
        assert result[-1]['state'] == 'stop'
    assert len(calls) == 2


async def test_live_mode_failure_does_not_retry_and_next_button_can_recover():
    from passport_assistant.realtime import LivePipeline
    class Client:
        calls = 0
        async def run(self, pcm):
            self.calls += 1
            if self.calls == 1:
                raise OSError('secret')
            return bytes(5760), 'hello', {}
    client = Client()
    p = LivePipeline(client)
    with pytest.raises(ValueError):
        [e async for e in p.respond(recording())]
    assert client.calls == 1
    assert any(isinstance(e, bytes) for e in [e async for e in p.respond(recording())])
    assert client.calls == 2


async def test_recording_limit_has_specific_safe_category():
    from passport_assistant.realtime import decode_recording, RealtimeFailure
    with pytest.raises(RealtimeFailure) as error:
        await decode_recording(recording(84))
    assert error.value.code == 'recording_too_long'


async def test_live_mode_accepts_nine_second_question():
    from passport_assistant.realtime import LivePipeline
    class Client:
        seen = 0
        async def run(self, pcm):
            self.seen = len(pcm)
            return bytes(5760), 'hello', {}
    client = Client()
    reply = [e async for e in LivePipeline(client).respond(recording(150))]
    assert client.seen == 9 * 24000 * 2
    assert reply[-1]['state'] == 'stop'


async def test_live_mode_rejects_sixty_second_overflow_before_network():
    from passport_assistant.realtime import LivePipeline
    class Never:
        async def run(self, pcm):
            pytest.fail('oversize input reached network')
    with pytest.raises(ValueError):
        [e async for e in LivePipeline(Never()).respond(recording(1001))]


async def test_live_mode_accepts_nearly_sixty_second_question():
    from passport_assistant.realtime import LivePipeline
    class Client:
        seen = 0
        async def run(self, pcm):
            self.seen = len(pcm)
            return bytes(5760), 'hello', {}
    client = Client()
    reply = [e async for e in LivePipeline(client).respond(recording(999))]
    assert client.seen == 999 * 960 * 3
    assert reply[-1]['state'] == 'stop'


@pytest.mark.parametrize('voice', ['alloy', 'ash', 'ballad', 'coral', 'echo', 'sage', 'shimmer', 'verse', 'marin', 'cedar'])
def test_config_accepts_documented_voice(tmp_path, voice):
    p = tmp_path / 'provider.toml'
    p.write_text('[openai]\napi_key="secret"\nvoice="' + voice + '"\n')
    assert RealtimeConfig.load(p).voice == voice


async def test_text_audition_uses_one_manual_response_and_no_audio_upload():
    e = events()
    e[1] = {'type': 'conversation.item.done'}
    ws, calls, connect = transport(e)
    client = RealtimeClient(RealtimeConfig('secret'), connect=connect)
    audio, text, usage = await client.run_text('你好，我是你的鲸鱼助手。')
    assert audio and text and usage and ws.closed
    assert [event['type'] for event in ws.sent] == ['session.update', 'conversation.item.create', 'response.create']
    assert len(calls) == 1


async def test_client_voice_selection_is_immutable_and_per_turn():
    from passport_assistant.realtime import LivePipeline
    class Client:
        selected = []
        def for_voice(self, voice):
            self.selected.append(voice)
            return self
        async def run(self, pcm):
            return bytes(5760), 'hello', {}
    client = Client()
    pipeline = LivePipeline(client)
    for voice in ('coral', 'shimmer'):
        s = recording()
        s.voice = voice
        [e async for e in pipeline.respond(s)]
    assert client.selected == ['coral', 'shimmer']


def test_voice_style_is_bounded_and_key_remains_hidden(tmp_path):
    p = tmp_path / 'provider.toml'
    p.write_text('[openai]\napi_key="secret"\nvoice="shimmer"\nvoice_style="bright"\n')
    c = RealtimeConfig.load(p)
    assert c.voice_style == 'bright' and 'secret' not in repr(c)
    p.write_text('[openai]\napi_key="secret"\nvoice_style="arbitrary instructions"\n')
    with pytest.raises(ValueError):
        RealtimeConfig.load(p)


async def test_unacknowledged_voice_never_uploads_recording():
    event = updated()
    event['session']['audio']['output']['voice'] = 'cedar'
    ws, _, connect = transport([event])
    with pytest.raises(ValueError):
        await RealtimeClient(RealtimeConfig('secret'), connect=connect).run(bytes(9600))
    assert len(ws.sent) == 1 and ws.closed

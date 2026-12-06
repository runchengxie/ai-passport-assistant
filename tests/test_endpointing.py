import json
import math
import struct
import pytest
from passport_assistant.endpointing import EnergyEndpoint, EndpointConfig
from passport_assistant.config import Config
from passport_assistant.session import Session
from passport_assistant.audio import OpusCodec
from passport_assistant.turn_protocol import encode_audio
from test_correlated_turns import hello_ids
from test_auth import TOKEN


def pcm(amplitude=0):
    return struct.pack('<960h',*[int(amplitude*math.sin(i*2*math.pi*440/16000)) for i in range(960)])


def test_energy_endpoint_requires_speech_and_trailing_silence():
    d=EnergyEndpoint(EndpointConfig())
    for _ in range(4):assert d.feed(pcm(6000)) is None
    assert not d.has_speech
    assert d.feed(pcm(6000)) is None and d.has_speech
    for _ in range(14):assert d.feed(pcm()) is None
    assert d.feed(pcm())=='submit'
    silent=EnergyEndpoint(EndpointConfig())
    for _ in range(133):assert silent.feed(pcm()) is None
    assert silent.feed(pcm())=='no_speech'


def test_endpoint_feature_needs_server_opt_in_and_negotiation():
    assert Config('127.0.0.1',0,TOKEN).auto_submit_enabled is False
    s=Session();reply=s.accept(json.dumps(hello_ids()))[0]
    assert not reply['features'].get('endpointing')
    s=Session(endpointing=EndpointConfig())
    reply=s.accept(json.dumps(hello_ids()))[0]
    assert reply['features']['endpointing']=='energy-v1'
    s.accept('{"type":"listen","state":"start","request_id":1,"endpointing":"energy-v1"}')
    events=[]
    with OpusCodec() as codec:
        for _ in range(10):events+=s.accept(encode_audio(1,codec.encode(pcm(6000))))
        for _ in range(25):
            if s.state!='listening':break
            events+=s.accept(encode_audio(1,codec.encode(pcm())))
    assert [e['type'] for e in events]==['listen','_respond']
    assert events[0]['automatic'] and events[0]['request_id']==1
    assert s.accept('{"type":"listen","state":"stop","request_id":1}')==[]
    assert s.state=='processing'


@pytest.mark.parametrize('kwargs',[{'threshold':0},{'min_speech_ms':0},{'silence_ms':50},{'no_speech_ms':60001}])
def test_endpoint_configuration_is_bounded(kwargs):
    with pytest.raises(ValueError):EndpointConfig(**kwargs)


async def test_silence_never_invokes_provider_and_manual_auto_stop_race_is_single_request():
    import asyncio
    from websockets.asyncio.client import connect
    from passport_assistant.server import serve
    class Provider:
        calls=0
        async def respond(self,session):
            self.calls+=1
            yield {'type':'tts','state':'start'}
            yield {'type':'tts','state':'stop'}
    provider=Provider()
    cfg=Config('127.0.0.1',0,TOKEN,auto_submit_enabled=True)
    async with serve(cfg,provider) as server:
        port=server.sockets[0].getsockname()[1]
        async with connect(f'ws://127.0.0.1:{port}/xiaozhi/v1/',additional_headers={'Authorization':f'Bearer {TOKEN}'}) as ws:
            await ws.send(json.dumps(hello_ids()));await ws.recv()
            async def start(rid):
                await ws.send(json.dumps({'type':'listen','state':'start','request_id':rid,'endpointing':'energy-v1'}))
            await start(1)
            with OpusCodec() as codec:
                silent=encode_audio(1,codec.encode(pcm()))
                for _ in range(134):await ws.send(silent)
            error=json.loads(await asyncio.wait_for(ws.recv(),2))
            assert error['type']=='alert' and error['request_id']==1
            assert json.loads(await ws.recv())['state']=='stop' and provider.calls==0
            await start(2)
            with OpusCodec() as codec:
                for _ in range(10):await ws.send(encode_audio(2,codec.encode(pcm(6000))))
                for _ in range(25):await ws.send(encode_audio(2,codec.encode(pcm())))
            await ws.send('{"type":"listen","state":"stop","request_id":2}')
            events=[]
            while True:
                msg=json.loads(await asyncio.wait_for(ws.recv(),2));events.append(msg)
                if msg['type']=='tts' and msg['state']=='stop':break
            assert sum(e['type']=='listen' and e.get('automatic',False) for e in events)==1
            assert provider.calls==1


def test_manual_stop_of_endpoint_silence_never_submits_provider():
    s=Session(endpointing=EndpointConfig())
    s.accept(json.dumps(hello_ids()))
    s.accept('{"type":"listen","state":"start","request_id":1,"endpointing":"energy-v1"}')
    with OpusCodec() as codec:
        for _ in range(10):s.accept(encode_audio(1,codec.encode(pcm())))
    events=s.accept('{"type":"listen","state":"stop","request_id":1}')
    assert [event['type'] for event in events]==['_no_speech']
    assert s.state=='idle'


async def test_manual_silence_stop_keeps_server_usable_without_provider_call():
    import asyncio
    from websockets.asyncio.client import connect
    from passport_assistant.server import serve
    class Provider:
        calls=0
        async def respond(self,session):
            self.calls+=1
            yield {'type':'tts','state':'stop'}
    provider=Provider()
    async with serve(Config('127.0.0.1',0,TOKEN,auto_submit_enabled=True),provider) as server:
        port=server.sockets[0].getsockname()[1]
        async with connect(f'ws://127.0.0.1:{port}/xiaozhi/v1/',additional_headers={'Authorization':f'Bearer {TOKEN}'}) as ws:
            await ws.send(json.dumps(hello_ids()));await ws.recv()
            await ws.send('{"type":"listen","state":"start","request_id":1,"endpointing":"energy-v1"}')
            with OpusCodec() as codec:
                await ws.send(encode_audio(1,codec.encode(pcm())))
            await ws.send('{"type":"listen","state":"stop","request_id":1}')
            assert json.loads(await asyncio.wait_for(ws.recv(),2))['type']=='alert'
            assert json.loads(await ws.recv())['state']=='stop'
            assert provider.calls==0
            await ws.send('{"type":"listen","state":"start","request_id":2}')
            await ws.send(encode_audio(2,b'mock'))
            await ws.send('{"type":"listen","state":"stop","request_id":2}')
            assert json.loads(await asyncio.wait_for(ws.recv(),2))['request_id']==2
            assert provider.calls==1


def test_short_phrase_with_brief_low_energy_gaps_counts_as_speech():
    d=EnergyEndpoint(EndpointConfig())
    # 4 voiced frames, a weak consonant/pause, then voiced audio again:
    # no continuous300ms run, but genuine300ms within a600ms window.
    for amplitude in [6000]*4+[0]+[6000]*3:
        assert d.feed(pcm(amplitude)) is None
    assert d.has_speech
    for _ in range(14):assert d.feed(pcm()) is None
    assert d.feed(pcm())=='submit'


def test_onset_does_not_accumulate_isolated_noise_across_the_whole_recording():
    d=EnergyEndpoint(EndpointConfig())
    decision=None
    for frame in range(134):
        decision=d.feed(pcm(6000 if frame%4==0 else 0))
        assert not d.has_speech
    assert decision=='no_speech'


def test_subthreshold_audio_is_not_promoted_and_short_impulse_is_rejected():
    for amplitudes in ([500]*134,[6000]*4+[0]*130):
        d=EnergyEndpoint(EndpointConfig())
        for amplitude in amplitudes:
            decision=d.feed(pcm(amplitude))
        assert not d.has_speech and decision=='no_speech'

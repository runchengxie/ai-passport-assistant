import asyncio
import json
import pytest
from websockets.asyncio.client import connect
from passport_assistant.config import Config
from passport_assistant.server import serve
from passport_assistant.session import Session, ProtocolError
from passport_assistant.turn_protocol import encode_audio, decode_audio
from test_auth import TOKEN
from test_protocol import HELLO


def hello_ids():
    return {**HELLO, 'features': {'turn_ids': True}, 'trace_boot': 123}


def test_turn_envelope_is_bounded_and_network_ordered():
    packet = encode_audio(0x12345678, b'abc')
    assert packet == b'PAT1\x12\x34\x56\x78abc'
    assert decode_audio(packet) == (0x12345678, b'abc')
    for value in (0, -1, True, 2**32, '1'):
        with pytest.raises(ValueError):
            encode_audio(value, b'x')
    for packet in (b'abc', b'BAD1\0\0\0\1x', b'PAT1\0\0\0\0x', b'PAT1\0\0\0\1', b'PAT1\0\0\0\1'+bytes(1276)):
        with pytest.raises(ValueError):
            decode_audio(packet)


def test_negotiated_ids_reject_replay_and_ignore_old_audio_abort():
    s = Session()
    reply = s.accept(json.dumps(hello_ids()))[0]
    assert reply['features']['turn_ids'] is True
    start = lambda n: json.dumps({'type':'listen','state':'start','request_id':n})
    s.accept(start(1));s.accept(encode_audio(1,b'abc'))
    ack=s.accept('{"type":"abort","request_id":1}')[0]
    assert ack['request_id']==1 and ack['cancelled'] is True
    s.history=[{'role':'user','content':'completed'}]
    s.accept(start(2))
    assert s.accept(encode_audio(1,b'old')) == []
    assert s.accept('{"type":"abort","request_id":1}') == []
    assert s.state=='listening' and not s.audio and s.history
    for msg in (start(1), '{"type":"listen","state":"stop","request_id":3}', '{"type":"abort"}'):
        with pytest.raises(ProtocolError):s.accept(msg)


async def test_tagged_cancel_retains_history_and_connection_for_next_turn():
    class Provider:
        def __init__(self):self.started=asyncio.Event();self.calls=0
        async def respond(self,session):
            self.calls+=1
            if self.calls==1:
                session.history=[{'role':'user','content':'kept'}]
                yield {'type':'tts','state':'start'}
                yield b'abc'
                yield {'type':'tts','state':'stop'}
            elif self.calls==2:
                self.started.set()
                await asyncio.sleep(20)
                yield b'never'
            else:
                assert session.history==[{'role':'user','content':'kept'}]
                yield {'type':'tts','state':'start'}
                yield b'new'
                yield {'type':'tts','state':'stop'}
    provider=Provider()
    async with serve(Config('127.0.0.1',0,TOKEN),provider) as server:
        port=server.sockets[0].getsockname()[1]
        async with connect(f'ws://127.0.0.1:{port}/xiaozhi/v1/',additional_headers={'Authorization':f'Bearer {TOKEN}'}) as ws:
            await ws.send(json.dumps(hello_ids()));hello=json.loads(await ws.recv())
            assert hello['features']['turn_ids']
            async def submit(n):
                await ws.send(json.dumps({'type':'listen','state':'start','request_id':n}))
                await ws.send(encode_audio(n,b'abc'))
                await ws.send(json.dumps({'type':'listen','state':'stop','request_id':n}))
            async def drain(n):
                audio=[]
                while True:
                    raw=await asyncio.wait_for(ws.recv(),2)
                    if isinstance(raw,bytes):
                        rid,payload=decode_audio(raw);assert rid==n;audio.append(payload)
                    else:
                        msg=json.loads(raw);assert msg['request_id']==n
                        if msg.get('state')=='stop':return audio
            await submit(1);assert await drain(1)==[b'abc']
            await submit(2);await asyncio.wait_for(provider.started.wait(),2)
            await ws.send('{"type":"abort","request_id":2}')
            ack=json.loads(await asyncio.wait_for(ws.recv(),2))
            assert ack['cancelled'] and ack['request_id']==2
            await ws.send(encode_audio(2,b'late'))
            await ws.send('{"type":"abort","request_id":1}')
            await submit(3);assert await drain(3)==[b'new']
            assert provider.calls==3

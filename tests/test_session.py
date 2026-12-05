import asyncio, json
from websockets.asyncio.client import connect
from passport_assistant.config import Config
from passport_assistant.server import serve
from test_auth import TOKEN
from test_protocol import HELLO


class SlowReply:
    def __init__(self):
        self.started = asyncio.Event()
        self.cancelled = asyncio.Event()

    async def respond(self, session):
        self.started.set()
        try:
            await asyncio.sleep(10)
            yield {"type": "tts", "state": "start"}
        finally:
            self.cancelled.set()


async def test_abort_cancels_generation_and_connection_can_be_reused():
    provider = SlowReply()
    async with serve(Config("127.0.0.1", 0, TOKEN), provider) as server:
        port = server.sockets[0].getsockname()[1]
        async with connect(
            f"ws://127.0.0.1:{port}/xiaozhi/v1/",
            additional_headers={"Authorization": f"Bearer {TOKEN}"},
        ) as ws:
            await ws.send(json.dumps(HELLO))
            await ws.recv()
            await ws.send('{"type":"listen","state":"start"}')
            await ws.send(b"abc")
            await ws.send('{"type":"listen","state":"stop"}')
            await asyncio.wait_for(provider.started.wait(), 1)
            await ws.send('{"type":"abort"}')
            await asyncio.wait_for(provider.cancelled.wait(), 1)
            assert json.loads(await ws.recv())["state"] == "stop"


async def test_response_timeout_cancels_provider_and_allows_new_recording():
    provider = SlowReply()
    async with serve(
        Config("127.0.0.1", 0, TOKEN, response_timeout=0.03), provider
    ) as server:
        port = server.sockets[0].getsockname()[1]
        async with connect(
            f"ws://127.0.0.1:{port}/xiaozhi/v1/",
            additional_headers={"Authorization": f"Bearer {TOKEN}"},
        ) as ws:
            await ws.send(json.dumps(HELLO))
            await ws.recv()
            await ws.send('{"type":"listen","state":"start"}')
            await ws.send(b"abc")
            await ws.send('{"type":"listen","state":"stop"}')
            event = json.loads(await asyncio.wait_for(ws.recv(), 1))
            assert event["type"] == "alert" and event["message"]
            assert json.loads(await ws.recv())["state"] == "stop"
            assert provider.cancelled.is_set()
            await ws.send('{"type":"listen","state":"start"}')
            await ws.send(b"abc")
            await ws.send('{"type":"abort"}')
            assert json.loads(await ws.recv())["state"] == "stop"


async def test_disconnect_cancels_inflight_generation():
    provider = SlowReply()
    async with serve(Config("127.0.0.1", 0, TOKEN), provider) as server:
        port = server.sockets[0].getsockname()[1]
        async with connect(
            f"ws://127.0.0.1:{port}/xiaozhi/v1/",
            additional_headers={"Authorization": f"Bearer {TOKEN}"},
        ) as ws:
            await ws.send(json.dumps(HELLO))
            await ws.recv()
            await ws.send('{"type":"listen","state":"start"}')
            await ws.send(b"abc")
            await ws.send('{"type":"listen","state":"stop"}')
            await asyncio.wait_for(provider.started.wait(), 1)
        await asyncio.wait_for(provider.cancelled.wait(), 1)


async def test_trailing_capture_frame_after_stop_does_not_drop_reply():
    from passport_assistant.audio import OpusCodec
    from passport_assistant.pipeline import Pipeline
    from passport_assistant.providers import MockProvider

    async with serve(Config("127.0.0.1", 0, TOKEN), Pipeline(MockProvider())) as server:
        port = server.sockets[0].getsockname()[1]
        async with connect(
            f"ws://127.0.0.1:{port}/xiaozhi/v1/",
            additional_headers={"Authorization": f"Bearer {TOKEN}"},
        ) as ws:
            await ws.send(json.dumps(HELLO))
            await ws.recv()
            with OpusCodec() as codec:
                packet = codec.encode(bytes(1920))
            await ws.send('{"type":"listen","state":"start"}')
            await ws.send(packet)
            await ws.send('{"type":"listen","state":"stop"}')
            await ws.send(packet)
            events = []
            while True:
                raw = await asyncio.wait_for(ws.recv(), 1)
                if isinstance(raw, bytes):
                    continue
                event = json.loads(raw)
                events.append(event)
                if event.get("state") == "stop":
                    break
            assert any(e.get("type") == "stt" for e in events)


async def test_stalled_microphone_expires_without_another_audio_packet():
    async with serve(
        Config("127.0.0.1", 0, TOKEN, recording_timeout=0.03), None
    ) as server:
        port = server.sockets[0].getsockname()[1]
        async with connect(
            f"ws://127.0.0.1:{port}/xiaozhi/v1/",
            additional_headers={"Authorization": f"Bearer {TOKEN}"},
        ) as ws:
            await ws.send(json.dumps(HELLO))
            await ws.recv()
            await ws.send('{"type":"listen","state":"start"}')
            event = json.loads(await asyncio.wait_for(ws.recv(), 1))
            assert event["type"] == "alert" and event["message"]
            assert json.loads(await ws.recv())["state"] == "stop"
            await ws.send('{"type":"listen","state":"start"}')
            await ws.send('{"type":"abort"}')
            assert json.loads(await ws.recv())["state"] == "stop"


async def test_recording_error_is_specific_and_next_turn_recovers():
    from passport_assistant.realtime import RealtimeFailure
    class RejectFirst:
        calls = 0
        async def respond(self, session):
            self.calls += 1
            if self.calls == 1:
                raise RealtimeFailure('recording_too_short')
            yield {'type': 'tts', 'state': 'stop'}
    pipeline = RejectFirst()
    async with serve(Config('127.0.0.1', 0, TOKEN), pipeline) as server:
        port = server.sockets[0].getsockname()[1]
        async with connect(f'ws://127.0.0.1:{port}/xiaozhi/v1/',
                           additional_headers={'Authorization': f'Bearer {TOKEN}'}) as ws:
            await ws.send(json.dumps(HELLO))
            await ws.recv()
            for turn in range(2):
                await ws.send('{"type":"listen","state":"start"}')
                await ws.send('{"type":"listen","state":"stop"}')
                event = json.loads(await ws.recv())
                if turn == 0:
                    assert 'No recording received' in event['message']
                    assert event['code'] == 'recording_too_short'
                    event = json.loads(await ws.recv())
                assert event['state'] == 'stop'
    assert pipeline.calls == 2


async def test_cancelled_provider_exception_cannot_replace_cancel_ack_with_alert():
    class LateFailure:
        started = asyncio.Event()
        async def respond(self, session):
            self.started.set()
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                raise RuntimeError('private-provider-detail')
            yield b'unreachable'
    provider = LateFailure()
    async with serve(Config('127.0.0.1', 0, TOKEN), provider) as server:
        port = server.sockets[0].getsockname()[1]
        async with connect(f'ws://127.0.0.1:{port}/xiaozhi/v1/',
                           additional_headers={'Authorization': f'Bearer {TOKEN}'}) as ws:
            await ws.send(json.dumps(HELLO)); await ws.recv()
            await ws.send('{"type":"listen","state":"start"}')
            await ws.send('{"type":"listen","state":"stop"}')
            await asyncio.wait_for(provider.started.wait(), 1)
            await ws.send('{"type":"abort"}')
            event = json.loads(await asyncio.wait_for(ws.recv(), 1))
            assert event['type'] == 'tts' and event['state'] == 'stop'

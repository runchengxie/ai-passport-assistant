import json
from websockets.asyncio.client import connect
from passport_assistant.audio import OpusCodec
from passport_assistant.config import Config
from passport_assistant.pipeline import Pipeline
from passport_assistant.providers import MockProvider
from passport_assistant.server import serve
from test_auth import TOKEN
from test_protocol import HELLO


async def test_device_audio_upload_produces_decodable_reply_and_reconnect():
    async with serve(Config("127.0.0.1", 0, TOKEN), Pipeline(MockProvider())) as server:
        port = server.sockets[0].getsockname()[1]
        for _ in range(2):
            async with connect(
                f"ws://127.0.0.1:{port}/xiaozhi/v1/",
                additional_headers={"Authorization": f"Bearer {TOKEN}"},
            ) as ws:
                await ws.send(json.dumps(HELLO))
                hello = json.loads(await ws.recv())
                await ws.send('{"type":"listen","state":"start","mode":"manual"}')
                with OpusCodec() as codec:
                    await ws.send(codec.encode(bytes(1920)))
                await ws.send('{"type":"listen","state":"stop"}')
                events = []
                audio = []
                while True:
                    e = await ws.recv()
                    if isinstance(e, bytes):
                        audio.append(e)
                        continue
                    e = json.loads(e)
                    events.append(e)
                    assert e["session_id"] == hello["session_id"]
                    if e.get("type") == "tts" and e.get("state") == "stop":
                        break
                assert [e["type"] for e in events] == ["stt", "tts", "tts", "tts"]
                with OpusCodec() as codec:
                    assert len(codec.decode(audio[0])) == 1920

import asyncio,json
from websockets.asyncio.client import connect
from passport_assistant.config import Config
from passport_assistant.server import serve
from test_auth import TOKEN
from test_protocol import HELLO

class SlowReply:
    def __init__(self):self.started=asyncio.Event();self.cancelled=asyncio.Event()
    async def respond(self,session):
        self.started.set()
        try:
            await asyncio.sleep(10)
            yield {'type':'tts','state':'start'}
        finally:self.cancelled.set()

async def test_abort_cancels_generation_and_connection_can_be_reused():
    provider=SlowReply()
    async with serve(Config('127.0.0.1',0,TOKEN),provider) as server:
        port=server.sockets[0].getsockname()[1]
        async with connect(f'ws://127.0.0.1:{port}/xiaozhi/v1/',additional_headers={'Authorization':f'Bearer {TOKEN}'}) as ws:
            await ws.send(json.dumps(HELLO));await ws.recv()
            await ws.send('{"type":"listen","state":"start"}');await ws.send(b'abc');await ws.send('{"type":"listen","state":"stop"}')
            await asyncio.wait_for(provider.started.wait(),1)
            await ws.send('{"type":"abort"}');await asyncio.wait_for(provider.cancelled.wait(),1)
            assert json.loads(await ws.recv())['state']=='stop'

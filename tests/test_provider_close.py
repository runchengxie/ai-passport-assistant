import asyncio,json,gc
from passport_assistant.config import Config
from test_protocol import HELLO

async def test_abort_waits_for_provider_cleanup_when_downstream_send_is_blocked(monkeypatch):
    import passport_assistant.server as server
    captured={}
    def factory(handler,*args,**kwargs):captured['handler']=handler
    monkeypatch.setattr(server,'websocket_serve',factory)
    incoming=asyncio.Queue();outgoing=asyncio.Queue();blocked=asyncio.Event();cleaned=asyncio.Event();lock=asyncio.Lock()
    class WS:
        async def recv(self):return await incoming.get()
        async def send(self,raw):
            if isinstance(raw,bytes):blocked.set();await asyncio.Future()
            await outgoing.put(json.loads(raw))
        async def close(self,*args,**kwargs):pass
    class Provider:
        async def respond(self,session):
            async with lock:
                try:yield b'frame'
                finally:await asyncio.sleep(.02);cleaned.set()
    server.serve(Config('127.0.0.1',0,'x'*32),Provider())
    task=asyncio.create_task(captured['handler'](WS()))
    try:
        await incoming.put(json.dumps(HELLO));await outgoing.get()
        await incoming.put('{"type":"listen","state":"start"}');await incoming.put(b'abc');await incoming.put('{"type":"listen","state":"stop"}')
        await asyncio.wait_for(blocked.wait(),1)
        await incoming.put('{"type":"abort"}')
        stopped=await asyncio.wait_for(outgoing.get(),1)
        assert stopped['state']=='stop' and cleaned.is_set() and not lock.locked()
    finally:
        task.cancel();await asyncio.gather(task,return_exceptions=True);gc.collect()
        await asyncio.wait_for(cleaned.wait(),1)

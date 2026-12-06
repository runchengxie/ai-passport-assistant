import asyncio
import os
import pty
import termios
import pytest
from websockets.asyncio.server import serve
from passport_assistant.usb_bridge import bridge
from passport_assistant.usb_wire import Decoder, encode

@pytest.mark.asyncio
async def test_pty_roundtrip_and_remote_close_restores_port():
    master,slave=pty.openpty();port=os.ttyname(slave);before=termios.tcgetattr(slave)
    received=[];ready=asyncio.Event()
    async def handler(ws):
        ready.set()
        received.extend([await ws.recv(),await ws.recv()])
        await ws.send('{"type":"tts","state":"start"}')
        await ws.send(b'fixed-opus')
        await asyncio.sleep(.05)
    try:
        async with serve(handler,'127.0.0.1',0) as server:
            endpoint=f'ws://127.0.0.1:{server.sockets[0].getsockname()[1]}/xiaozhi/v1/'
            task=asyncio.create_task(bridge(port,endpoint,'test-token'))
            await asyncio.wait_for(ready.wait(),2)
            wire=encode('{"type":"hello"}')+encode(b'capture')
            os.write(master,wire[:9]);os.write(master,wire[9:])
            await asyncio.wait_for(task,3)
            os.set_blocking(master,False)
            output=os.read(master,8192)
            assert Decoder().feed(output, 0)==['{"type":"tts","state":"start"}',b'fixed-opus']
            assert received==['{"type":"hello"}',b'capture']
            assert termios.tcgetattr(slave)==before
    finally:
        os.close(master);os.close(slave)

@pytest.mark.asyncio
async def test_handshake_failure_restores_serial():
    master,slave=pty.openpty();before=termios.tcgetattr(slave)
    async def reject(connection,request):return connection.respond(401,'Denied')
    try:
        async with serve(lambda ws:None,'127.0.0.1',0,process_request=reject) as server:
            with pytest.raises(Exception):
                await bridge(os.ttyname(slave),f'ws://127.0.0.1:{server.sockets[0].getsockname()[1]}','test')
            assert termios.tcgetattr(slave)==before
    finally:os.close(master);os.close(slave)

@pytest.mark.asyncio
async def test_existing_session_turn_ids_cancel_and_retry_over_usb():
    import json
    from passport_assistant.server import serve as backend_serve
    from passport_assistant.config import Config
    from passport_assistant.turn_protocol import encode_audio, decode_audio
    from test_protocol import HELLO
    from test_auth import TOKEN
    class Provider:
        def __init__(self):self.calls=0;self.waiting=asyncio.Event()
        async def respond(self,session):
            self.calls+=1
            if self.calls==1:
                self.waiting.set();await asyncio.sleep(20)
            yield {'type':'tts','state':'start'}
            yield b'fixed-reply'
            yield {'type':'tts','state':'stop'}
    provider=Provider();master,slave=pty.openpty();os.set_blocking(master,False)
    decoder=Decoder();pending=[]
    async def receive():
        async with asyncio.timeout(3):
            while not pending:
                try:pending.extend(decoder.feed(os.read(master,256), 0))
                except BlockingIOError:await asyncio.sleep(.001)
            return pending.pop(0)
    def send(message):os.write(master,encode(json.dumps(message) if isinstance(message,dict) else message))
    try:
        async with backend_serve(Config('127.0.0.1',0,TOKEN),provider) as server:
            uri=f'ws://127.0.0.1:{server.sockets[0].getsockname()[1]}/xiaozhi/v1/'
            task=asyncio.create_task(bridge(os.ttyname(slave),uri,TOKEN))
            await asyncio.sleep(.05)
            send({**HELLO,'features':{'turn_ids':True}})
            assert json.loads(await receive())['features']['turn_ids']
            def submit(n):
                send({'type':'listen','state':'start','request_id':n})
                send(encode_audio(n,b'abc'))
                send({'type':'listen','state':'stop','request_id':n})
            submit(1);await asyncio.wait_for(provider.waiting.wait(),2)
            send({'type':'abort','request_id':1})
            ack=json.loads(await receive());assert ack['cancelled'] and ack['request_id']==1
            send(encode_audio(1,b'late'))
            submit(2);audio=[]
            while True:
                message=await receive()
                if isinstance(message,bytes):audio.append(decode_audio(message))
                else:
                    event=json.loads(message);assert event['request_id']==2
                    if event.get('state')=='stop':break
            assert audio==[(2,b'fixed-reply')]
            task.cancel()
            with pytest.raises(asyncio.CancelledError):await task
    finally:os.close(master);os.close(slave)

@pytest.mark.asyncio
async def test_serial_unplug_stops_bridge():
    master,slave=pty.openpty();ready=asyncio.Event()
    async def handler(ws):ready.set();await ws.wait_closed()
    try:
        async with serve(handler,'127.0.0.1',0) as server:
            uri=f'ws://127.0.0.1:{server.sockets[0].getsockname()[1]}'
            task=asyncio.create_task(bridge(os.ttyname(slave),uri,'test'))
            await asyncio.wait_for(ready.wait(),2)
            os.close(master);master=None
            with pytest.raises((ConnectionError,OSError)):await asyncio.wait_for(task,3)
    finally:
        if master is not None:os.close(master)
        os.close(slave)

@pytest.mark.asyncio
async def test_partial_serial_writes_and_blocked_readiness(monkeypatch):
    from passport_assistant.usb_bridge import SerialPort
    master,slave=pty.openpty();serial=SerialPort(os.ttyname(slave));original_write=os.write
    output=bytearray();calls=0;ready_calls=0
    def short_write(fd,data):
        nonlocal calls
        if fd!=serial.fd:return original_write(fd,data)
        calls+=1
        if calls==2:raise BlockingIOError
        n=min(2,len(data));output.extend(data[:n]);return n
    async def ready(writing=False):
        nonlocal ready_calls
        assert writing;ready_calls+=1
    monkeypatch.setattr(os,'write',short_write);monkeypatch.setattr(serial,'ready',ready)
    try:
        await serial.write(b'1234567')
        assert output==b'1234567' and calls==5 and ready_calls==1
    finally:serial.close();os.close(master);os.close(slave)

@pytest.mark.asyncio
async def test_download_backpressure_timeout_closes_and_restores(monkeypatch):
    import passport_assistant.usb_bridge as module
    monkeypatch.setattr(module,'IO_TIMEOUT',.02)
    master,slave=pty.openpty();port=os.ttyname(slave);before=termios.tcgetattr(slave)
    original_write=os.write
    def blocked(fd,data):
        if os.isatty(fd) and os.ttyname(fd)==port:raise BlockingIOError
        return original_write(fd,data)
    async def handler(ws):await ws.send(b'audio');await ws.wait_closed()
    monkeypatch.setattr(os,'write',blocked)
    try:
        async with serve(handler,'127.0.0.1',0) as server:
            with pytest.raises(TimeoutError):
                await asyncio.wait_for(bridge(port,f'ws://127.0.0.1:{server.sockets[0].getsockname()[1]}','test'),2)
            assert termios.tcgetattr(slave)==before
    finally:os.close(master);os.close(slave)

@pytest.mark.asyncio
async def test_upload_timeout_and_explicit_cancellation_restore(monkeypatch):
    import passport_assistant.usb_bridge as module
    master,slave=pty.openpty();port=os.ttyname(slave);before=termios.tcgetattr(slave)
    entered=asyncio.Event();closed=[]
    class Socket:
        async def send(self,message):entered.set();await asyncio.Future()
        async def close(self):closed.append(True)
        def __aiter__(self):return self
        async def __anext__(self):await asyncio.Future()
    class Connection:
        def __await__(self):
            async def opened():return Socket()
            return opened().__await__()
    monkeypatch.setattr(module,'connect',lambda *a,**k:Connection())
    monkeypatch.setattr(module,'IO_TIMEOUT',.03)
    try:
        task=asyncio.create_task(bridge(port,'ws://unused','test'))
        await asyncio.sleep(.01);os.write(master,encode(b'capture'))
        await asyncio.wait_for(entered.wait(),1)
        with pytest.raises(TimeoutError):await asyncio.wait_for(task,1)
        assert closed and termios.tcgetattr(slave)==before
        task=asyncio.create_task(bridge(port,'ws://unused','test'))
        await asyncio.sleep(.01);task.cancel()
        with pytest.raises(asyncio.CancelledError):await task
        assert len(closed)==2 and termios.tcgetattr(slave)==before
    finally:os.close(master);os.close(slave)

@pytest.mark.asyncio
async def test_fresh_device_hello_replaces_backend_session():
    from passport_assistant.config import Config
    from passport_assistant.server import serve as backend_serve
    from test_protocol import HELLO
    from test_auth import TOKEN
    import json
    master,slave=pty.openpty();os.set_blocking(master,False);decoder=Decoder();pending=[]
    async def receive():
        async with asyncio.timeout(2):
            while not pending:
                try:pending.extend(decoder.feed(os.read(master,256), 0))
                except BlockingIOError:await asyncio.sleep(.001)
            return json.loads(pending.pop(0))
    try:
        async with backend_serve(Config('127.0.0.1',0,TOKEN),None) as server:
            task=asyncio.create_task(bridge(os.ttyname(slave),f'ws://127.0.0.1:{server.sockets[0].getsockname()[1]}/xiaozhi/v1/',TOKEN))
            await asyncio.sleep(.05)
            os.write(master,encode(json.dumps(HELLO)));first=await receive()
            os.write(master,encode(json.dumps(HELLO)));second=await receive()
            assert first['type']==second['type']=='hello'
            assert first['session_id']!=second['session_id']
            task.cancel()
            with pytest.raises(asyncio.CancelledError):await task
    finally:os.close(master);os.close(slave)

@pytest.mark.asyncio
async def test_link_envelope_reconnect_ignores_retired_uplink():
    import json
    from passport_assistant.usb_wire import wrap_link,unwrap_link
    from passport_assistant.server import serve as backend_serve
    from passport_assistant.config import Config
    from test_protocol import HELLO
    from test_auth import TOKEN
    master,slave=pty.openpty();os.set_blocking(master,False);decoder=Decoder();pending=[]
    async def receive():
        async with asyncio.timeout(2):
            while not pending:
                try:pending.extend(decoder.feed(os.read(master,256), 0))
                except BlockingIOError:await asyncio.sleep(.001)
            return unwrap_link(pending.pop(0))
    def send(message,link):os.write(master,encode(wrap_link(json.dumps(message),link)))
    try:
        async with backend_serve(Config('127.0.0.1',0,TOKEN),None) as server:
            task=asyncio.create_task(bridge(os.ttyname(slave),f'ws://127.0.0.1:{server.sockets[0].getsockname()[1]}/xiaozhi/v1/',TOKEN))
            await asyncio.sleep(.05)
            send({**HELLO,'features':{'turn_ids':True}},100);link,hello=await receive();assert link==100
            first=json.loads(hello)['session_id']
            send({**HELLO,'features':{'turn_ids':True}},200);link,hello=await receive();assert link==200
            assert json.loads(hello)['session_id']!=first
            send({'type':'bad-retired-message'},100)
            send({'type':'listen','state':'start','request_id':1},200)
            send({'type':'abort','request_id':1},200)
            link,ack=await receive();assert link==200 and json.loads(ack)['cancelled']
            task.cancel()
            with pytest.raises(asyncio.CancelledError):await task
    finally:os.close(master);os.close(slave)

@pytest.mark.asyncio
async def test_idle_partial_deadline_keeps_one_read_and_closes_cleanly(monkeypatch):
    import passport_assistant.usb_bridge as module
    import passport_assistant.usb_wire as wire
    monkeypatch.setattr(wire, 'FRAME_TIMEOUT_MS', 30)
    expired = asyncio.Event(); sent = asyncio.Event()
    reads = asyncio.Queue(); reads.put_nowait(b'\x00APU1\x02\x00\x10')
    counts = dict(read=0, cancelled=0, serial_closed=0, socket_closed=0)
    class ObservedDecoder(Decoder):
        def expire(self, now_ms):
            before = self.buffered
            super().expire(now_ms)
            if before and not self.buffered:
                expired.set()
    class Serial:
        def __init__(self, path): pass
        async def read(self):
            counts['read'] += 1
            try: return await reads.get()
            except asyncio.CancelledError:
                counts['cancelled'] += 1
                raise
        def close(self): counts['serial_closed'] += 1
    class Socket:
        async def send(self, message):
            assert message == b'fresh'; sent.set()
        async def close(self): counts['socket_closed'] += 1
        def __aiter__(self): return self
        async def __anext__(self): await asyncio.Future()
    async def connected(*args, **kwargs): return Socket()
    monkeypatch.setattr(module, 'SerialPort', Serial)
    monkeypatch.setattr(module, 'connect', connected)
    monkeypatch.setattr(module, 'Decoder', ObservedDecoder)
    task = asyncio.create_task(module.bridge('test-only', 'ws://unused', 'test'))
    try:
        await asyncio.wait_for(expired.wait(), 1)
        assert counts['read'] == 2 and counts['cancelled'] == 0
        reads.put_nowait(encode(b'fresh'))
        await asyncio.wait_for(sent.wait(), 1)
    finally:
        task.cancel()
        with pytest.raises(asyncio.CancelledError): await task
    assert counts == dict(read=3, cancelled=1, serial_closed=1, socket_closed=1)

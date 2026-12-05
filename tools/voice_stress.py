"""Mock-only loopback stress; accepts no external service URL or credentials."""
import argparse
import asyncio
import json
import secrets
import time
from pathlib import Path
from websockets.asyncio.client import connect
from passport_assistant.config import Config
from passport_assistant.server import serve
from passport_assistant.turn_protocol import encode_audio, decode_audio


async def run(cycles=100):
    if type(cycles) is not int or not 1 <= cycles <= 1000:
        raise ValueError('Cycles must be 1..1000')
    class Mock:
        calls=0
        started=asyncio.Event()
        async def respond(self, session):
            self.calls+=1
            if session.request_id % 3 == 0:
                self.started.set()
                await asyncio.Event().wait()
            assert len(session.history) == (session.request_id-1) - (session.request_id-1)//3
            session.history.append({'role':'user','content':'synthetic'})
            yield {'type':'tts','state':'start'}
            yield b'mock-opus'
            yield {'type':'tts','state':'stop'}
    mock=Mock();token=secrets.token_urlsafe(32)
    complete=cancelled=0;elapsed=[]
    async with serve(Config('127.0.0.1',0,token),mock) as server:
        port=server.sockets[0].getsockname()[1]
        async with connect(f'ws://127.0.0.1:{port}/xiaozhi/v1/',additional_headers={'Authorization':f'Bearer {token}'}) as ws:
            await ws.send(json.dumps({'type':'hello','version':1,'transport':'websocket',
                                     'features':{'turn_ids':True},
                                     'audio_params':{'format':'opus','sample_rate':16000,'channels':1,'frame_duration':60}}))
            hello=json.loads(await ws.recv());assert hello['features']['turn_ids']
            for rid in range(1,cycles+1):
                start=time.monotonic();mock.started.clear()
                await ws.send(json.dumps({'type':'listen','state':'start','request_id':rid}))
                if rid > 1:
                    await ws.send(encode_audio(rid-1,b'late-old-frame'))
                await ws.send(encode_audio(rid,b'mock-capture'))
                await ws.send(json.dumps({'type':'listen','state':'stop','request_id':rid}))
                if rid%3==0:
                    await asyncio.wait_for(mock.started.wait(),2)
                    await ws.send(json.dumps({'type':'abort','request_id':rid}))
                    ack=json.loads(await asyncio.wait_for(ws.recv(),2))
                    assert ack['cancelled'] is True and ack['request_id']==rid
                    cancelled+=1
                else:
                    received=False
                    while True:
                        message=await asyncio.wait_for(ws.recv(),2)
                        if isinstance(message,bytes):
                            turn,payload=decode_audio(message);assert turn==rid and payload==b'mock-opus'
                            received=True
                        else:
                            event=json.loads(message);assert event['request_id']==rid
                            if event.get('state')=='stop':break
                    assert received;complete+=1
                elapsed.append((time.monotonic()-start)*1000)
    return {'schema':1,'evidence':'host loopback mock only; no codec or hardware acceptance',
            'cycles':cycles,'completed':complete,'cancelled':cancelled,'provider_calls':mock.calls,
            'connections':1,'history_preserved':True,'stale_frames_rejected':True,
            'host_cycle_ms_max':max(elapsed)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cycles',type=int,default=100);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():
        raise FileExistsError('Choose a new report path')
    report=asyncio.run(run(a.cycles))
    with a.output.open('x') as stream:
        stream.write(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':main()

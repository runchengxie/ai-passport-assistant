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


async def run(cycles=100, *, with_codec=False):
    if type(cycles) is not int or not 1 <= cycles <= 1000:
        raise ValueError('Cycles must be 1..1000')
    if type(with_codec) is not bool:
        raise ValueError('Codec mode must be an explicit boolean')
    if not with_codec:
        return await _run(cycles, None)
    from passport_assistant.audio import OpusCodec
    with OpusCodec() as codec:
        report = await _run(cycles, codec)
    assert codec.encoder is None and codec.decoder is None
    report['codec_release_verified'] = True
    return report


async def _run(cycles, codec):
    capture = codec.encode(bytes(1920)) if codec else b'mock-capture'
    reply = codec.encode(bytes([0, 1]) * 960) if codec else b'mock-opus'
    capture_decodes = reply_decodes = 0

    class Mock:
        def __init__(self):
            self.calls = self.finalized = self.late_attempts = 0
            self.history_checks = self.capture_checks = self.reset_checks = 0
            self.expected_history = []
            self.started = asyncio.Event()
            self.finished = asyncio.Event()
            self.failure = None

        async def respond(self, session):
            nonlocal capture_decodes
            self.calls += 1
            try:
                assert session.history == self.expected_history
                self.history_checks += 1
                if not self.expected_history:
                    self.reset_checks += 1
                assert session.audio == [capture]
                if codec:
                    assert len(codec.decode(session.audio[0])) == 1920
                    capture_decodes += 1
                self.capture_checks += 1
                if session.request_id % 3 == 0:
                    self.started.set()
                    try:
                        await asyncio.Event().wait()
                    except asyncio.CancelledError:
                        # Deliberately uncooperative provider: emit once after cancel.
                        # The server must discard it after closing this generation.
                        self.late_attempts += 1
                        yield b'late-cancelled-output'
                        return
                entry = {'role':'user', 'content':f'synthetic-{session.request_id}'}
                session.history.append(entry)
                self.expected_history.append(entry.copy())
                yield {'type':'tts','state':'start'}
                yield reply
                yield {'type':'tts','state':'stop'}
            except Exception as error:
                self.failure = error
                raise
            finally:
                self.finalized += 1
                self.finished.set()

    mock = Mock()
    token = secrets.token_urlsafe(32)
    complete = cancelled = connections = stale_audio = stale_controls = 0
    elapsed = []
    start_run = time.monotonic()

    async def receive(ws):
        return await asyncio.wait_for(ws.recv(), 2)

    # Explicit Config construction never reads environment/provider credentials.
    async with serve(Config('127.0.0.1', 0, token), mock) as server:
        port = server.sockets[0].getsockname()[1]
        for first in range(1, cycles + 1, 24):
            mock.expected_history = []
            async with connect(f'ws://127.0.0.1:{port}/xiaozhi/v1/',
                               additional_headers={'Authorization':f'Bearer {token}'},
                               open_timeout=2, close_timeout=2) as ws:
                connections += 1
                await ws.send(json.dumps({'type':'hello','version':1,'transport':'websocket',
                                         'features':{'turn_ids':True},
                                         'audio_params':{'format':'opus','sample_rate':16000,
                                                         'channels':1,'frame_duration':60}}))
                hello = json.loads(await receive(ws))
                assert hello['features']['turn_ids']
                for rid in range(first, min(first + 24, cycles + 1)):
                    start = time.monotonic()
                    mock.started.clear()
                    mock.finished.clear()
                    await ws.send(json.dumps({'type':'listen','state':'start','request_id':rid}))
                    if rid > 1:
                        await ws.send(encode_audio(rid - 1, b'late-old-frame'))
                        stale_audio += 1
                        await ws.send(json.dumps({'type':'abort','request_id':rid - 1}))
                        stale_controls += 1
                    await ws.send(encode_audio(rid, capture))
                    await ws.send(json.dumps({'type':'listen','state':'stop','request_id':rid}))
                    if rid % 3 == 0:
                        await asyncio.wait_for(mock.started.wait(), 2)
                        await ws.send(json.dumps({'type':'abort','request_id':rid}))
                        ack = json.loads(await receive(ws))
                        assert ack['cancelled'] is True and ack['request_id'] == rid
                        cancelled += 1
                    else:
                        received = False
                        while True:
                            message = await receive(ws)
                            if isinstance(message, bytes):
                                turn, payload = decode_audio(message)
                                assert turn == rid and payload == reply
                                if codec:
                                    assert len(codec.decode(payload)) == 1920
                                    reply_decodes += 1
                                assert not received
                                received = True
                            else:
                                event = json.loads(message)
                                assert event['request_id'] == rid
                                assert event['type'] == 'tts'
                                if event.get('state') == 'stop':
                                    break
                        assert received
                        complete += 1
                    await asyncio.wait_for(mock.finished.wait(), 2)
                    if mock.failure:
                        raise mock.failure
                    # Ordered ping fences the reply stream: no stale output may
                    # remain even when the cancelled cycle is the final cycle.
                    pong = await ws.ping()
                    await asyncio.wait_for(pong, 2)
                    try:
                        unexpected = await asyncio.wait_for(ws.recv(), 0.001)
                    except TimeoutError:
                        pass
                    else:
                        raise AssertionError(f'Unexpected reply after turn: {type(unexpected).__name__}')
                    elapsed.append((time.monotonic() - start) * 1000)
    assert mock.calls == mock.finalized == cycles
    return {'schema':2, 'evidence':'host loopback mock; no hardware acceptance',
            'cycles':cycles, 'completed':complete, 'cancelled':cancelled,
            'provider_calls':mock.calls, 'provider_finalized':mock.finalized,
            'connections':connections, 'reconnections':connections - 1,
            'history_preserved':True, 'history_scope':'connection; cleared on reconnect',
            'history_checks':mock.history_checks, 'history_reset_checks':mock.reset_checks,
            'capture_isolation_checks':mock.capture_checks,
            'stale_frames_rejected':True, 'stale_audio_injected':stale_audio,
            'stale_controls_injected':stale_controls,
            'late_provider_audio_attempts':mock.late_attempts,
            'codec_exercised':codec is not None, 'codec_release_verified':False,
            'codec_scope':('host libopus; synthetic PCM; no device or acoustic acceptance' if codec else 'not exercised'),
            'codec_capture_decodes':capture_decodes, 'codec_reply_decodes':reply_decodes,
            'host_cycle_ms_max':max(elapsed),
            'host_elapsed_s':time.monotonic() - start_run}


async def run_batches(cycles=100, batches=1, *, with_codec=False):
    if type(batches) is not int or not 1 <= batches <= 100:
        raise ValueError('Batches must be 1..100')
    totals = dict.fromkeys(('cycles', 'completed', 'cancelled', 'provider_calls',
                           'provider_finalized', 'connections', 'reconnections',
                           'stale_audio_injected', 'stale_controls_injected',
                           'late_provider_audio_attempts', 'history_checks',
                           'history_reset_checks', 'capture_isolation_checks',
                           'codec_capture_decodes', 'codec_reply_decodes'), 0)
    durations = []
    released = 0
    start = time.monotonic()
    for _ in range(batches):
        report = await run(cycles, with_codec=with_codec)
        for key in totals:
            totals[key] += report[key]
        durations.append(report['host_elapsed_s'])
        released += int(report['codec_release_verified'])
    return dict(totals, schema=3, batches=batches, batch_elapsed_s=durations,
                between_batch_reconnections=batches - 1,
                codec_exercised=with_codec, codec_batches_released=released,
                codec_release_verified=with_codec and released == batches,
                host_elapsed_s=time.monotonic() - start,
                evidence='repeated host loopback mock batches; no hardware acceptance',
                codec_scope=('host libopus; synthetic PCM; no device or acoustic acceptance'
                             if with_codec else 'not exercised'),
                history_scope='connection; cleared on reconnect and between batches',
                limitations=['Unpaced host stress is not real-time device operation.',
                             'No target memory, power, acoustic or uptime acceptance inferred.'])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cycles',type=int,default=100)
    p.add_argument('--batches',type=int,default=1,help='Repeat 1..100 independent batches; creates fresh codecs per batch')
    p.add_argument('--with-codec',action='store_true',help='Exercise real host libopus with synthetic PCM; no device or provider')
    p.add_argument('--output',type=Path,required=True)
    a = p.parse_args()
    if a.output.exists():
        raise FileExistsError('Choose a new report path')
    report = asyncio.run(run_batches(a.cycles, a.batches, with_codec=a.with_codec)
                         if a.batches != 1 else run(a.cycles, with_codec=a.with_codec))
    with a.output.open('x') as stream:
        stream.write(json.dumps(report,indent=2)+'\n')


if __name__ == '__main__':
    main()

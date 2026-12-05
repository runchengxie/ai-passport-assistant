import asyncio
import base64
import json
import sys
from contextlib import aclosing, asynccontextmanager

import pytest

from passport_assistant.live_voice import LiveVoiceClient, LiveVoiceSelection
from passport_assistant.realtime import RealtimeFailure
from test_realtime import FakeSocket

VOICE='voice_example'
PROMPT='A clear, light adult Mandarin feminine voice.'
SPEECH=(1000).to_bytes(2,'little',signed=True)*960
QUIET=bytes(1920)


def started():
    return {'type':'session.started','session':{'model':'gpt-live-1.1','store':False,
        'audio':{'format':{'type':'audio/pcm','rate':16000},'output':{'voice':{'id':VOICE}}},
        'delegation':{'type':'client'}}}


def delta(pcm):return {'type':'session.output_audio.delta','delta':base64.b64encode(pcm).decode()}


def flow(speech_frames=3):
    return [started(),delta(QUIET),*[delta(SPEECH) for _ in range(speech_frames)],
            *[delta(QUIET) for _ in range(20)],{'type':'session.closed','usage':{'seconds':5}}]


def transport(events, *, block=False):
    ws=FakeSocket(events);waiting=asyncio.Event()
    if block:
        original=ws.recv;count=0
        async def recv():
            nonlocal count
            count+=1
            if count>1:waiting.set();await asyncio.Future()
            return await original()
        ws.recv=recv
    @asynccontextmanager
    async def connect(*args,**kwargs):
        try:yield ws
        finally:ws.closed=True
    return ws,waiting,connect


def client(connect):
    return LiveVoiceClient('secret',LiveVoiceSelection(VOICE,PROMPT),connect=connect)


def test_private_selection_reads_voice_metadata_without_embedding_key(tmp_path):
    (tmp_path/'voice.json').write_text(json.dumps({'id':VOICE,'type':'prompt','prompt':PROMPT}))
    path=tmp_path/'selection.toml';path.write_text('[selection]\nmodel="gpt-live-1.1"\nvoice_metadata_file="voice.json"\n')
    selected=LiveVoiceSelection.load(path)
    assert selected.voice_id==VOICE and selected.prompt==PROMPT
    assert VOICE not in repr(selected)


@pytest.mark.parametrize('metadata',[
    {'id':'not-a-voice','type':'prompt','prompt':PROMPT},
    {'id':VOICE,'type':'prompt','prompt':''},
    {'id':VOICE,'type':'audio_sample','prompt':PROMPT},
])
def test_invalid_voice_metadata_is_rejected(tmp_path,metadata):
    (tmp_path/'voice.json').write_text(json.dumps(metadata))
    path=tmp_path/'selection.toml';path.write_text('[selection]\nmodel="gpt-live-1.1"\nvoice_metadata_file="voice.json"\n')
    with pytest.raises(ValueError):LiveVoiceSelection.load(path)


async def test_speaker_stops_after_speech_and_silence_and_finalizes():
    ws,_,connect=transport(flow())
    pcm=[part async for part in client(connect).pcm_frames('你好。')]
    assert SPEECH in pcm and 0<len(pcm)<=25 and ws.closed
    start=ws.sent[0]['session']
    assert start['model']=='gpt-live-1.1' and start['store'] is False
    assert start['audio']=={'format':{'type':'audio/pcm','rate':16000},'output':{'voice':{'id':VOICE}}}
    assert start['delegation']=={'type':'client'}
    assert any(e['type']=='session.close' for e in ws.sent)


async def test_wrong_startup_format_never_sends_input():
    e=started();e['session']['audio']['format']['rate']=24000
    ws,_,connect=transport([e,{'type':'session.closed'}])
    with pytest.raises(RealtimeFailure):[x async for x in client(connect).pcm_frames('你好。')]
    assert not any(e['type']=='session.input_audio.append' for e in ws.sent)
    assert any(e['type']=='session.close' for e in ws.sent)


@pytest.mark.parametrize('e',[
    {'type':'error','error':{'message':'secret private provider text'}},
    {'type':'session.closed'},
])
async def test_service_errors_and_premature_close_are_safe(e):
    ws,_,connect=transport([e])
    with pytest.raises(RealtimeFailure) as error:[x async for x in client(connect).pcm_frames('你好。')]
    assert 'secret' not in str(error.value) and ws.closed


async def test_audio_cap_closes_session_without_retry():
    ws,_,connect=transport(flow(410))
    captured=[]
    with pytest.raises(RealtimeFailure) as error:
        async for frame in client(connect).pcm_frames('你好。'):captured.append(frame)
    assert len(captured)<=400 and error.value.code=='audio_output_too_long'
    assert sum(e['type']=='session.start' for e in ws.sent)==1 and ws.closed


async def test_cancel_and_generator_close_release_live_socket(monkeypatch):
    import passport_assistant.live_voice as live
    monkeypatch.setattr(live,'CANCEL_CLOSE_TIMEOUT',.01)
    ws,waiting,connect=transport([started()],block=True)
    async def consume():return [x async for x in client(connect).pcm_frames('你好。')]
    task=asyncio.create_task(consume());await waiting.wait();task.cancel()
    with pytest.raises(asyncio.CancelledError):await task
    assert ws.closed and any(e['type']=='session.close' for e in ws.sent)


async def test_close_while_opus_packet_is_yielded_also_closes_upstream():
    ws,_,connect=transport(flow())
    stream=client(connect).respond('你好。')
    async with aclosing(stream):
        for _ in range(20):
            event=await anext(stream)
            if isinstance(event,bytes):break
        else:pytest.fail('No encoded speech frame')
    assert ws.closed and any(e['type']=='session.close' for e in ws.sent)


async def test_silent_or_odd_audio_is_not_accepted_as_speech():
    for payload in [b'x', QUIET]:
        ws,_,connect=transport([started(),delta(payload),{'type':'session.closed'}])
        with pytest.raises(RealtimeFailure):[x async for x in client(connect).pcm_frames('你好。')]
        assert ws.closed


async def test_missing_startup_and_missing_finalization_have_timeouts(monkeypatch):
    import passport_assistant.live_voice as live
    monkeypatch.setattr(live,'START_TIMEOUT',.01)
    monkeypatch.setattr(live,'CANCEL_CLOSE_TIMEOUT',.01)
    ws,_,connect=transport([],block=True)
    async def never():await asyncio.Future()
    ws.recv=never
    with pytest.raises(RealtimeFailure) as error:[x async for x in client(connect).pcm_frames('你好。')]
    assert error.value.code=='timeout' and ws.closed


@pytest.mark.parametrize('text',['','x'*201,None])
async def test_invalid_answer_never_starts_session(text):
    ws,_,connect=transport(flow())
    with pytest.raises(RealtimeFailure):[x async for x in client(connect).pcm_frames(text)]
    assert ws.sent==[]


@pytest.mark.parametrize('alias',['direct','symlink','hardlink'])
def test_search_report_cannot_replace_selected_voice_metadata(tmp_path,alias):
    import os,subprocess
    voice=tmp_path/'voice.json';voice.write_text(json.dumps({'id':VOICE,'type':'prompt','prompt':PROMPT}))
    selection=tmp_path/'selection.toml';selection.write_text('[selection]\nmodel="gpt-live-1.1"\nvoice_metadata_file="voice.json"\n')
    (tmp_path/'provider.toml').write_text('[openai]\napi_key="test-secret"\n')
    (tmp_path/'audio.pcm').write_bytes(bytes(1920))
    report=voice
    if alias!='direct':
        report=tmp_path/'report.html'
        if alias=='symlink':report.symlink_to(voice)
        else:os.link(voice,report)
    p=subprocess.run([sys.executable,'-m','passport_assistant','--config',str(tmp_path/'missing.toml'),
        '--audio',str(tmp_path/'audio.pcm'),'--openai-live',str(tmp_path/'provider.toml'),
        '--web-search','--search-report',str(report),'--gpt-live-voice-selection',str(selection)],
        env={**os.environ,'PYTHONPATH':'backend'},capture_output=True,text=True)
    assert p.returncode==2 and 'Source report must not replace voice metadata' in p.stderr
    assert json.loads(voice.read_text())['id']==VOICE


async def test_missing_final_close_is_bounded(monkeypatch):
    import passport_assistant.live_voice as live
    monkeypatch.setattr(live,'CLOSE_TIMEOUT',.01)
    monkeypatch.setattr(live,'CANCEL_CLOSE_TIMEOUT',.01)
    ws,_,connect=transport(flow()[:-1]);original=ws.recv
    async def recv():
        try:return await original()
        except (StopIteration,RuntimeError):await asyncio.Future()
    ws.recv=recv
    with pytest.raises(RealtimeFailure):[x async for x in client(connect).pcm_frames('你好。')]
    assert ws.closed and any(e['type']=='session.close' for e in ws.sent)


async def test_session_deadline_closes_socket_without_cancelling_paused_consumer(monkeypatch):
    import passport_assistant.live_voice as live
    monkeypatch.setattr(live,'SESSION_TIMEOUT',.1)
    monkeypatch.setattr(live,'CANCEL_CLOSE_TIMEOUT',.01)
    ws,_,connect=transport(flow())
    async def close():ws.closed=True
    ws.close=close
    stream=client(connect).pcm_frames('你好。')
    async with aclosing(stream):
        await anext(stream)
        await asyncio.sleep(.15)
        assert ws.closed
        with pytest.raises(RealtimeFailure) as error:await anext(stream)
        assert error.value.code=='timeout'


@pytest.mark.parametrize('partial_pcm',[False,True])
async def test_first_speech_deadline_is_not_extended_by_chatter(monkeypatch,partial_pcm):
    import passport_assistant.live_voice as live
    import time
    monkeypatch.setattr(live,'START_TIMEOUT',.025);monkeypatch.setattr(live,'SESSION_TIMEOUT',.18)
    ws,_,connect=transport([]);first=True
    async def close():ws.closed=True
    ws.close=close
    async def recv():
        nonlocal first
        if first:first=False;return json.dumps(started())
        if any(e['type']=='session.close' for e in ws.sent):return json.dumps({'type':'session.closed'})
        await asyncio.sleep(.006)
        return json.dumps(delta(b'\0\0') if partial_pcm else {'type':'session.usage.updated'})
    ws.recv=recv;begin=time.monotonic()
    with pytest.raises(RealtimeFailure) as error:[x async for x in client(connect).pcm_frames('你好。')]
    assert error.value.code=='live_speech_missing' and time.monotonic()-begin<.12


async def test_completed_speech_gap_is_not_extended_by_status_events(monkeypatch):
    import passport_assistant.live_voice as live
    import time
    monkeypatch.setattr(live,'SESSION_TIMEOUT',1.8)
    ws,_,connect=transport([]);initial=iter([started(),delta(SPEECH)])
    async def close():ws.closed=True
    ws.close=close
    async def recv():
        try:return json.dumps(next(initial))
        except StopIteration:pass
        if any(e['type']=='session.close' for e in ws.sent):return json.dumps({'type':'session.closed'})
        await asyncio.sleep(.006);return json.dumps({'type':'session.usage.updated'})
    ws.recv=recv;begin=time.monotonic()
    frames=[x async for x in client(connect).pcm_frames('你好。')]
    assert frames==[SPEECH] and time.monotonic()-begin<1.65


async def test_normal_close_timeout_does_not_retry_close(monkeypatch):
    import passport_assistant.live_voice as live
    monkeypatch.setattr(live,'CLOSE_TIMEOUT',.04);monkeypatch.setattr(live,'CANCEL_CLOSE_TIMEOUT',.02)
    ws,_,connect=transport(flow()[:-1]);original=ws.recv
    async def recv():
        try:return await original()
        except (StopIteration,RuntimeError):await asyncio.Future()
    ws.recv=recv
    with pytest.raises(RealtimeFailure) as error:[x async for x in client(connect).pcm_frames('你好。')]
    assert sum(e['type']=='session.close' for e in ws.sent)==1
    assert error.value.code=='live_close_incomplete'


@pytest.mark.parametrize('delay_at',['connect','send','ack'])
async def test_startup_deadline_covers_connection_send_and_ack(monkeypatch,delay_at):
    import passport_assistant.live_voice as live
    import time
    monkeypatch.setattr(live,'START_TIMEOUT',.03);monkeypatch.setattr(live,'SESSION_TIMEOUT',.3)
    ws,_,_=transport(flow());original_send=ws.send;original_recv=ws.recv;first=True
    async def send(raw):
        if delay_at=='send' and json.loads(raw)['type']=='session.start':await asyncio.sleep(.08)
        await original_send(raw)
    async def recv():
        nonlocal first
        if first and delay_at=='ack':await asyncio.sleep(.02)
        first=False;return await original_recv()
    ws.send=send;ws.recv=recv
    @asynccontextmanager
    async def connect(*args,**kwargs):
        if delay_at=='connect':await asyncio.sleep(.08)
        elif delay_at=='ack':await asyncio.sleep(.02)
        try:yield ws
        finally:ws.closed=True
    begin=time.monotonic()
    with pytest.raises(RealtimeFailure) as error:[x async for x in client(connect).pcm_frames('你好。')]
    assert error.value.code=='timeout' and time.monotonic()-begin<.075


@pytest.mark.parametrize('target',['tls_cert','tls_key'])
@pytest.mark.parametrize('alias',['direct','symlink','hardlink'])
def test_search_report_cannot_replace_tls_inputs(tmp_path,target,alias):
    import os,subprocess
    paths={name:tmp_path/(name+'.pem') for name in ['tls_cert','tls_key']}
    for path in paths.values():path.write_text('private startup input')
    config=tmp_path/'server.toml';config.write_text('[server]\nhost="127.0.0.1"\nport=0\ntoken="'+('x'*32)+'"\n'+''.join(name+'='+json.dumps(str(path))+'\n' for name,path in paths.items()))
    (tmp_path/'provider.toml').write_text('[openai]\napi_key="test-secret"\n');(tmp_path/'audio.pcm').write_bytes(bytes(1920))
    report=paths[target]
    if alias!='direct':
        report=tmp_path/'report.html'
        if alias=='symlink':report.symlink_to(paths[target])
        else:os.link(paths[target],report)
    p=subprocess.run([sys.executable,'-m','passport_assistant','--config',str(config),'--audio',str(tmp_path/'audio.pcm'),'--openai-live',str(tmp_path/'provider.toml'),'--web-search','--search-report',str(report)],env={**os.environ,'PYTHONPATH':'backend'},capture_output=True,text=True)
    assert p.returncode==2 and 'Source report must not replace a TLS input' in p.stderr
    assert paths[target].read_text()=='private startup input'


async def test_answer_is_normalized_before_display_and_transmission():
    ws,_,connect=transport(flow())
    stream=client(connect).respond(' 你好。 '+(' '*1000));labels=[]
    async with aclosing(stream):
        while True:
            event=await anext(stream)
            if isinstance(event,bytes):break
            labels.append(event)
    assert labels[-1]['text']=='你好。'
    assert ' '*400 not in json.dumps(ws.sent[0])


async def test_cancel_while_waiting_for_close_ack_does_not_send_close_again(monkeypatch):
    import passport_assistant.live_voice as live
    monkeypatch.setattr(live,'CANCEL_CLOSE_TIMEOUT',.01)
    ws,_,connect=transport(flow()[:-1]);original_send=ws.send;original_recv=ws.recv;closing=asyncio.Event()
    async def send(raw):
        await original_send(raw)
        if json.loads(raw)['type']=='session.close':closing.set()
    async def recv():
        try:return await original_recv()
        except (StopIteration,RuntimeError):await asyncio.Future()
    ws.send=send;ws.recv=recv
    async def consume():return [x async for x in client(connect).pcm_frames('你好。')]
    task=asyncio.create_task(consume());await closing.wait();task.cancel()
    with pytest.raises(asyncio.CancelledError):await task
    assert ws.closed and sum(e['type']=='session.close' for e in ws.sent)==1

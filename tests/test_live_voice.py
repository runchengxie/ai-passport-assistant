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

import asyncio
import pytest
from passport_assistant.companion import NoteStore, CompanionPipeline, Transcriber
from passport_assistant.realtime import RealtimeClient, RealtimeConfig
from test_realtime import events, transport, recording
from test_realtime_text import text_events


def test_store_persists_searches_and_deletes_explicit_records(tmp_path):
    store=NoteStore(tmp_path)
    first=store.add('memory','喜欢蓝色')
    second=store.add('note','周末去看海')
    assert NoteStore(tmp_path).list('memory')[0]['text']=='喜欢蓝色'
    assert store.list('note','看海')[0]['id']==second
    assert store.delete(first) and not store.delete(first)
    store.clear('note')
    assert not store.list('note')
    assert (tmp_path/'companion.sqlite3').stat().st_mode & 0o777 == 0o600


def test_store_rejects_symlink_and_bounds(tmp_path):
    other=tmp_path/'other';other.write_text('keep')
    (tmp_path/'companion.sqlite3').symlink_to(other)
    with pytest.raises(ValueError):NoteStore(tmp_path)
    assert other.read_text()=='keep'
    (tmp_path/'companion.sqlite3').unlink()
    store=NoteStore(tmp_path)
    with pytest.raises(ValueError):store.add('memory','x'*1001)
    for i in range(50):store.add('memory',str(i))
    with pytest.raises(ValueError):store.add('memory','full')


async def test_context_injected_as_messages_before_current_question():
    e=text_events(events());e[1:1]=[{'type':'conversation.item.done'}]*4
    ws,_,connect=transport(e)
    client=RealtimeClient(RealtimeConfig('secret'),connect=connect)
    await client.answer_text('那后天呢',history=[{'role':'user','content':'上海明天天气'}, {'role':'assistant','content':'晴'}],memories=['喜欢简短回答'])
    messages=[e['item'] for e in ws.sent if e['type']=='conversation.item.create']
    assert [m['role'] for m in messages]==['user','user','assistant','user']
    assert messages[-1]['content'][0]['text']=='那后天呢'
    assert '喜欢简短回答' in messages[0]['content'][0]['text']


class Brain:
    def __init__(self):self.calls=[]
    async def answer_text(self,text,**kwargs):
        self.calls.append((text,kwargs));return '好的呀',{}
class ASR:
    def __init__(self,text):self.text=text
    async def transcribe(self,pcm):return self.text
class Speaker:
    async def respond(self,text):yield {'type':'answer','text':text}


async def test_commands_are_local_and_followups_get_only_successful_history(tmp_path):
    brain=Brain();asr=ASR('记住：我喜欢蓝色');store=NoteStore(tmp_path)
    pipe=CompanionPipeline(brain,Speaker(),asr,store)
    session=recording()
    await collect(pipe,session)
    assert not brain.calls and store.list('memory')[0]['text']=='我喜欢蓝色'
    asr.text='你好';session.audio=recording().audio
    await collect(pipe,session)
    asr.text='再说一遍';session.audio=recording().audio
    await collect(pipe,session)
    assert brain.calls[-1][1]['history']==[{'role':'user','content':'你好'},{'role':'assistant','content':'好的呀'}]
    assert brain.calls[-1][1]['memories']==['我喜欢蓝色']
    asr.text='清空记忆';session.audio=recording().audio
    await collect(pipe,session)
    assert not store.list('memory') and not session.history


async def collect(pipe,session):return [e async for e in pipe.respond(session)]


async def test_context_expires_and_never_crosses_socket_sessions(tmp_path):
    now=[0.];brain=Brain();asr=ASR('你好')
    pipe=CompanionPipeline(brain,Speaker(),asr,NoteStore(tmp_path),clock=lambda:now[0])
    session=recording();await collect(pipe,session)
    now[0]=601;session.audio=recording().audio;await collect(pipe,session)
    assert brain.calls[-1][1]['history']==[]
    await collect(pipe,recording());assert brain.calls[-1][1]['history']==[]


async def test_cancelled_playback_does_not_commit_history(tmp_path):
    entered=asyncio.Event()
    class Block:
        async def respond(self,text):
            entered.set();await asyncio.Future();yield b''
    pipe=CompanionPipeline(Brain(),Block(),ASR('你好'),NoteStore(tmp_path))
    session=recording();task=asyncio.create_task(collect(pipe,session))
    await entered.wait();task.cancel()
    with pytest.raises(asyncio.CancelledError):await task
    assert session.history==[] and not pipe.lock.locked()


async def test_transcriber_uses_wav_and_rejects_bad_response():
    import httpx
    requests=[]
    def handler(request):
        requests.append(request)
        return httpx.Response(200,json={'text':'你好'})
    factory=lambda **kwargs:httpx.AsyncClient(transport=httpx.MockTransport(handler),**kwargs)
    assert await Transcriber('secret',http_client=factory).transcribe(bytes(3200))=='你好'
    assert b'RIFF' in requests[0].content and b'gpt-4o-mini-transcribe' in requests[0].content
    def bad(request):return httpx.Response(200,json={'text':'x'*4001})
    factory=lambda **kwargs:httpx.AsyncClient(transport=httpx.MockTransport(bad),**kwargs)
    with pytest.raises(ValueError):await Transcriber('secret',http_client=factory).transcribe(bytes(3200))


async def test_pipeline_transcription_wav_has_original_duration(tmp_path):
    import httpx
    import io
    import wave
    from passport_assistant.audio import OpusCodec
    captured=[]
    def handler(request):
        body=request.content
        start=body.index(b'RIFF')
        with wave.open(io.BytesIO(body[start:]),'rb') as wav:
            captured.append((wav.getframerate(),wav.getnframes()))
        return httpx.Response(200,json={'text':'你好'})
    factory=lambda **kwargs:httpx.AsyncClient(transport=httpx.MockTransport(handler),**kwargs)
    session=recording()
    with OpusCodec() as codec:packet=codec.encode(bytes(1920))
    session.audio=[packet]*1000
    pipe=CompanionPipeline(Brain(),Speaker(),Transcriber('secret',http_client=factory),NoteStore(tmp_path))
    await collect(pipe,session)
    assert captured==[(16000,960000)]  #60 s at original device sample rate


@pytest.mark.parametrize('command', ['Remember: My Name Is Blue', 'Take a note: Keep CASE'])
def test_english_commands_preserve_payload_case(tmp_path,command):
    from passport_assistant.session import Session
    store=NoteStore(tmp_path);pipe=CompanionPipeline(None,None,None,store)
    assert pipe.command(command,Session()) is not None
    kind='memory' if command.startswith('Remember') else 'note'
    assert store.list(kind)[0]['text']==command.split(': ',1)[1]
    assert pipe.command('List '+('memories' if kind=='memory' else 'notes'),Session()) is not None
    assert pipe.command('Clear '+('memories' if kind=='memory' else 'notes'),Session()) is not None
    assert not store.list(kind)


def test_traditional_commands_preserve_original_note_text(tmp_path):
    from passport_assistant.session import Session
    store=NoteStore(tmp_path);pipe=CompanionPipeline(None,None,None,store);session=Session()
    result=pipe.command('幫我記一下，測試備忘。',session)
    assert result is not None
    row=store.list('note')[0]
    assert row['text']=='測試備忘'
    assert pipe.command('查看備忘',session) is not None
    assert pipe.command('刪除記錄'+str(row['id']),session) is not None
    assert not store.list('note')
    assert pipe.command('記住，我喜歡藍色',session) is not None
    assert pipe.command('查看記憶',session) is not None
    assert store.list('memory')[0]['text']=='我喜歡藍色'
    assert pipe.command('清空記憶',session) is not None
    assert not store.list('memory')
    session.history=[{'role':'user','content':'hello'}]
    assert pipe.command('開始新對話',session) is not None and not session.history


async def test_traditional_asr_routes_to_local_notes_without_reasoning(tmp_path):
    brain=Brain();store=NoteStore(tmp_path);asr=ASR('幫我記一下，測試備忘')
    pipe=CompanionPipeline(brain,Speaker(),asr,store)
    await collect(pipe,recording())
    asr.text='查看備忘'
    output=await collect(pipe,recording())
    assert not brain.calls
    assert '測試備忘' in output[-1]['text']

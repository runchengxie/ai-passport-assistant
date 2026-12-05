"""Opt-in text context and explicit local records. No raw audio is persisted."""
import argparse
import asyncio
from contextlib import aclosing
import io
import json
import os
from pathlib import Path
import re
import sqlite3
import time
import wave

import httpx

from .companion_catalog import message
from .realtime import decode_recording, RealtimeFailure

APPLICATION_ID = 0x57484C45


class NoteStore:
    def __init__(self, directory):
        directory = Path(directory)
        if directory.is_symlink() or not directory.is_dir():
            raise ValueError('An existing private record directory is required')
        if directory.stat().st_uid != os.getuid() or directory.stat().st_mode & 0o022:
            raise ValueError('Record directory must be owner-controlled')
        self.path = directory / 'companion.sqlite3'
        if self.path.is_symlink():
            raise ValueError('Record database must not be a symlink')
        created = False
        try:
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        except FileExistsError:
            st = self.path.stat()
            if not self.path.is_file() or st.st_nlink != 1 or st.st_uid != os.getuid() or st.st_mode & 0o077:
                raise ValueError('Record database must be a private regular file')
        else:
            os.close(fd)
            created = True
        with sqlite3.connect(self.path) as db:
            if not created and db.execute('PRAGMA application_id').fetchone()[0] != APPLICATION_ID:
                raise ValueError('Not a companion database')
            if created:
                db.execute(f'PRAGMA application_id={APPLICATION_ID}')
                db.execute('CREATE TABLE records (id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, text TEXT NOT NULL, created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)')

    def add(self, kind, text):
        if kind not in ('memory', 'note') or not isinstance(text, str) or not 1 <= len(text.strip()) <= 1000:
            raise ValueError('Invalid record')
        with sqlite3.connect(self.path) as db:
            count = db.execute('SELECT count(*) FROM records WHERE kind=?', (kind,)).fetchone()[0]
            if count >= (50 if kind == 'memory' else 200):
                raise ValueError('Record capacity reached')
            return db.execute('INSERT INTO records(kind,text) VALUES (?,?)', (kind, text.strip())).lastrowid

    def list(self, kind, query=''):
        if kind not in ('memory', 'note') or len(query) > 1000:
            raise ValueError('Invalid record query')
        with sqlite3.connect(self.path) as db:
            db.row_factory = sqlite3.Row
            return [dict(r) for r in db.execute('SELECT * FROM records WHERE kind=? AND instr(text,?)>0 ORDER BY id', (kind, query))]

    def delete(self, record_id):
        with sqlite3.connect(self.path) as db:
            return bool(db.execute('DELETE FROM records WHERE id=?', (record_id,)).rowcount)

    def clear(self, kind):
        if kind not in ('memory', 'note'):
            raise ValueError('Invalid record kind')
        with sqlite3.connect(self.path) as db:
            db.execute('DELETE FROM records WHERE kind=?', (kind,))


class Transcriber:
    def __init__(self, api_key, *, http_client=httpx.AsyncClient):
        self.api_key, self.http_client = api_key, http_client

    async def transcribe(self, pcm):
        if not pcm or len(pcm) % 2 or len(pcm) > 60 * 16000 * 2:
            raise RealtimeFailure('protocol_error')
        buffer = io.BytesIO()
        with wave.open(buffer, 'wb') as wav:
            wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(16000); wav.writeframes(pcm)
        async with asyncio.timeout(20):
            async with self.http_client(timeout=20) as client:
                async with client.stream('POST', 'https://api.openai.com/v1/audio/transcriptions',
                    headers={'Authorization': 'Bearer ' + self.api_key},
                    data={'model': 'gpt-4o-mini-transcribe', 'response_format': 'json'},
                    files={'file': ('recording.wav', buffer.getvalue(), 'audio/wav')}) as response:
                    if response.status_code != 200:
                        raise RealtimeFailure('http_' + str(response.status_code))
                    body = bytearray()
                    async for chunk in response.aiter_bytes():
                        body.extend(chunk)
                        if len(body) > 65536:
                            raise RealtimeFailure('protocol_error')
        text = json.loads(body).get('text')
        if not isinstance(text, str) or not 1 <= len(text.strip()) <= 4000:
            raise RealtimeFailure('protocol_error')
        return text.strip()


class CompanionPipeline:
    def __init__(self, client, speaker, transcriber, store, *, clock=time.monotonic):
        self.client, self.speaker, self.transcriber, self.store = client, speaker, transcriber, store
        self.clock = clock
        self.lock = asyncio.Lock()

    def command(self, text, session):
        normalized = text.strip().rstrip('。.!！?？').strip()
        # ASR may alternate simplified/traditional script. Normalize command tokens
        # one character at a time, retaining original payload spans for storage.
        command_text = normalized.translate(str.maketrans('幫記備錄開對話刪憶條個', '帮记备录开对话删忆条个'))
        folded = command_text.casefold()
        locale = session.locale
        if folded in ('开始新对话', '新对话', 'new conversation'):
            session.history.clear()
            return message('fresh', locale)
        for words, kind in ((('清空记忆', 'clear memories'), 'memory'), (('清空备忘', '清空备忘录', 'clear notes'), 'note')):
            if folded in words:
                self.store.clear(kind)
                session.history.clear()
                return message('cleared', locale)
        match = re.fullmatch(r'(?:删除记录|delete record)\s*([1-9][0-9]{0,8})', command_text, re.IGNORECASE)
        if match:
            session.history.clear()
            return message('deleted' if self.store.delete(int(match[1])) else 'missing', locale)
        for pattern, kind in ((r'(?:记住[：:,，\s]*|remember[：:,，\s]+)(.+)', 'memory'),
                              (r'(?:(?:帮我记一下|记一条备忘|记个备忘)[：:,，\s]*|take a note[：:,，\s]+)(.+)', 'note')):
            match = re.fullmatch(pattern, command_text, re.DOTALL | re.IGNORECASE)
            if match:
                return message('saved', locale, id=self.store.add(kind, normalized[match.start(1):match.end(1)]))
        for words, kind in ((('查看记忆', 'list memories'), 'memory'), (('查看备忘', '查看备忘录', 'list notes'), 'note')):
            if folded in words:
                rows = self.store.list(kind)
                return message('listed', locale, count=len(rows), text=rows[-1]['text'][:100]) if rows else message('empty', locale)
        return None

    async def respond(self, session):
        if self.lock.locked():
            raise RealtimeFailure('request_failed')
        async with self.lock:
            try:
                pcm = await decode_recording(session, max_frames=1000, sample_rate=16000)
                text = await self.transcriber.transcribe(pcm)
                del pcm
                yield {'type': 'stt', 'text': text}
                if self.clock() - getattr(session, 'context_time', -float('inf')) > 600:
                    session.history.clear()
                try:
                    answer = self.command(text, session)
                except (OSError, sqlite3.Error, ValueError):
                    answer = message('failed', session.locale)
                local = answer is not None
                if not local:
                    memories = [r['text'] for r in self.store.list('memory')]
                    answer, _ = await self.client.answer_text(text, history=list(session.history), memories=memories)
                async with aclosing(self.speaker.respond(answer)) as stream:
                    async for event in stream:
                        # Preserve the recognized question instead of the speech layer's generic label.
                        if not isinstance(event, dict) or event.get('type') != 'stt':
                            yield event
                if not local:
                    session.history = (session.history + [{'role': 'user', 'content': text},
                                                         {'role': 'assistant', 'content': answer}])[-6:]
                    session.context_time = self.clock()
            except (asyncio.CancelledError, GeneratorExit):
                raise
            except Exception as error:
                raise RealtimeFailure(error.code if isinstance(error, RealtimeFailure) else 'request_failed') from None


def main():
    parser = argparse.ArgumentParser(description='Local companion records; output contains private notes')
    parser.add_argument('--directory', required=True, type=Path)
    parser.add_argument('--kind', choices=('memory', 'note'), default='note')
    parser.add_argument('--search', default='')
    parser.add_argument('--format', choices=('json', 'text'), default='json')
    args = parser.parse_args()
    rows = NoteStore(args.directory).list(args.kind, args.search)
    print(json.dumps(rows, ensure_ascii=False, indent=2) if args.format == 'json' else '\n'.join(f"{r['id']}\t{r['created']}\t{r['text']}" for r in rows))

if __name__ == '__main__':
    main()

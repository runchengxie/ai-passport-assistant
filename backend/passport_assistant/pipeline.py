import asyncio
from .audio import OpusCodec


class Pipeline:
    def __init__(self, provider):
        self.provider = provider

    async def respond(self, session):
        if not session.audio:
            raise ValueError("No recording received")
        with OpusCodec() as codec:
            pcm = b"".join(codec.decode(packet) for packet in session.audio)
        session.audio.clear()
        text = await self.provider.transcribe(pcm, 16000)
        del pcm
        if not text.strip():
            raise ValueError("No speech recognized")
        text = text[:4000]
        yield {"type": "stt", "text": text}
        messages = (session.history + [{"role": "user", "content": text}])[-11:]
        answer = ""
        async for delta in self.provider.answer(messages):
            answer += delta
            if len(answer) > 1000:
                raise ValueError("Answer limit reached")
        if not answer.strip():
            raise ValueError("Empty answer")
        yield {"type": "tts", "state": "start"}
        yield {"type": "tts", "state": "sentence_start", "text": answer}
        buffer = bytearray()
        frames = 0
        with OpusCodec() as codec:
            async for chunk in self.provider.synthesize(answer, 16000):
                if len(chunk) > 320000:
                    raise ValueError("Audio chunk limit reached")
                buffer.extend(chunk)
                while len(buffer) >= 1920:
                    frames += 1
                    if frames > 1000:
                        raise ValueError("Speech duration limit reached")
                    yield codec.encode(bytes(buffer[:1920]))
                    del buffer[:1920]
                    # Pace delivery so the C3 never accumulates a large audio queue.
                    await asyncio.sleep(0.06)
            if len(buffer) % 2:
                raise ValueError("Unaligned PCM output")
            if buffer:
                yield codec.encode(bytes(buffer) + bytes(1920 - len(buffer)))
        session.history = (messages + [{"role": "assistant", "content": answer}])[-12:]
        yield {"type": "tts", "state": "stop"}

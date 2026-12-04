import pytest
from passport_assistant.audio import OpusCodec
from passport_assistant.pipeline import Pipeline
from passport_assistant.providers import MockProvider
from test_protocol import ready


async def test_audio_response_protocol_and_two_turn_context():
    provider = MockProvider()
    pipeline = Pipeline(provider)
    s = ready()
    with OpusCodec() as codec:
        packet = codec.encode(bytes(1920))
    for _ in range(2):
        s.audio = [packet]
        s.state = "processing"
        events = [e async for e in pipeline.respond(s)]
        assert events[0] == {"type": "stt", "text": "[Offline test recording]"}
        assert any(isinstance(e, bytes) for e in events)
        assert events[-1] == {"type": "tts", "state": "stop"}
    assert [m["role"] for m in s.history] == ["user", "assistant", "user", "assistant"]
    assert "2" in s.history[-1]["content"]


async def test_empty_input_does_not_invoke_provider():
    s = ready()
    with pytest.raises(ValueError):
        [e async for e in Pipeline(MockProvider()).respond(s)]


async def test_truncated_provider_audio_does_not_emit_partial_frame():
    class BadProvider(MockProvider):
        async def synthesize(self, text, rate):
            yield b"\x00"

    s = ready()
    with OpusCodec() as codec:
        s.audio = [codec.encode(bytes(1920))]
    with pytest.raises(ValueError):
        [e async for e in Pipeline(BadProvider()).respond(s)]

import json
import pytest
from passport_assistant.session import Session, ProtocolError

HELLO = {
    "type": "hello",
    "version": 1,
    "transport": "websocket",
    "audio_params": {
        "format": "opus",
        "sample_rate": 16000,
        "channels": 1,
        "frame_duration": 60,
    },
}


def ready():
    s = Session()
    s.accept(json.dumps(HELLO))
    return s


def test_hello_negotiates_audio_and_disables_tools():
    reply = Session().accept(json.dumps(HELLO))[0]
    assert reply["audio_params"] == HELLO["audio_params"]
    assert reply["features"] == {"mcp": False}
    assert reply["session_id"]


@pytest.mark.parametrize("message", ["{", "[]", '{"type":"unknown"}', "{}"])
def test_malformed_input_rejected(message):
    with pytest.raises(ProtocolError):
        ready().accept(message)


@pytest.mark.parametrize(
    "field,value",
    [
        ("sample_rate", 24000),
        ("channels", 2),
        ("frame_duration", 20),
        ("format", "wav"),
    ],
)
def test_unsupported_audio_rejected(field, value):
    h = json.loads(json.dumps(HELLO))
    h["audio_params"][field] = value
    with pytest.raises(ProtocolError):
        Session().accept(json.dumps(h))


def test_audio_requires_listening_and_is_bounded():
    s = ready()
    with pytest.raises(ProtocolError):
        s.accept(b"abc")
    s.accept('{"type":"listen","state":"start","mode":"manual"}')
    for _ in range(1000):
        s.accept(b"abc")
    with pytest.raises(ProtocolError):
        s.accept(b"abc")


def test_packet_limit_and_abort_release_recording():
    s = ready()
    s.accept('{"type":"listen","state":"start"}')
    with pytest.raises(ProtocolError):
        s.accept(b"x" * 1276)
    s.accept(b"abc")
    s.abort()
    assert not s.audio and s.state == "idle"


def test_sessions_are_isolated():
    a, b = ready(), ready()
    a.accept('{"type":"listen","state":"start"}')
    a.accept(b"abc")
    assert not b.audio and a.id != b.id


def test_stop_after_recording_deadline_is_rejected(monkeypatch):
    s = ready()
    s.accept('{"type":"listen","state":"start"}')
    s.accept(b"abc")
    monkeypatch.setattr(
        "passport_assistant.session.time.monotonic", lambda: s.started + 61
    )
    with pytest.raises(ProtocolError):
        s.accept('{"type":"listen","state":"stop"}')


def test_voice_is_allowlisted_per_manual_turn_and_isolated():
    s = ready()
    s.accept('{"type":"listen","state":"start","voice":"coral"}')
    assert s.voice == 'coral'
    s.abort()
    s.accept('{"type":"listen","state":"start","voice":"shimmer"}')
    assert s.voice == 'shimmer'
    assert ready().voice is None
    s.abort()
    with pytest.raises(ProtocolError):
        s.accept('{"type":"listen","state":"start","voice":"https://evil.invalid"}')


def test_voice_style_and_locale_are_per_turn_and_bounded():
    s = ready()
    s.accept('{"type":"listen","state":"start","voice":"shimmer","voice_style":"bright","locale":"zh-CN"}')
    assert s.voice_style == 'bright' and s.locale == 'zh-CN'
    s.abort()
    with pytest.raises(ProtocolError):
        s.accept('{"type":"listen","state":"start","voice_style":"arbitrary"}')

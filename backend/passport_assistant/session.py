import json
import time
import uuid
from .voices import valid_voice, valid_style


class ProtocolError(ValueError):
    pass


AUDIO = {"format": "opus", "sample_rate": 16000, "channels": 1, "frame_duration": 60}


class Session:
    def __init__(self, recording_timeout=60):
        self.id = uuid.uuid4().hex
        self.state = "new"
        self.audio = []
        self.history = []
        self.voice = None
        self.voice_style = None
        self.locale = "en"
        self.started = 0.0
        self.recording_timeout = recording_timeout

    def abort(self):
        self.audio.clear()
        self.state = "idle"

    def accept(self, raw):
        if isinstance(raw, bytes):
            if not 0 < len(raw) <= 1275:
                raise ProtocolError("Invalid audio size")
            if self.state == "processing":
                return []  # bounded tail from the encoder after listen.stop
            if self.state != "listening":
                raise ProtocolError("Unexpected or oversized audio packet")
            if (
                len(self.audio) >= 1000
                or time.monotonic() - self.started > self.recording_timeout
            ):
                raise ProtocolError("Recording limit reached")
            self.audio.append(raw)
            return []
        if len(raw) > 65536:
            raise ProtocolError("Message too large")
        try:
            msg = json.loads(raw)
        except (ValueError, TypeError) as exc:
            raise ProtocolError("Invalid JSON") from exc
        if not isinstance(msg, dict):
            raise ProtocolError("Expected object")
        kind = msg.get("type")
        if kind == "hello":
            if (
                self.state != "new"
                or msg.get("version") != 1
                or msg.get("transport") != "websocket"
                or msg.get("audio_params") != AUDIO
            ):
                raise ProtocolError("Unsupported handshake")
            self.state = "idle"
            return [
                {
                    "type": "hello",
                    "version": 1,
                    "transport": "websocket",
                    "session_id": self.id,
                    "audio_params": AUDIO.copy(),
                    "features": {"mcp": False},
                }
            ]
        if self.state == "new":
            raise ProtocolError("Handshake required")
        if kind == "abort":
            self.abort()
            return [{"type": "tts", "state": "stop", "session_id": self.id}]
        if kind == "listen":
            state = msg.get("state")
            if (
                state == "start"
                and self.state == "idle"
                and msg.get("mode", "manual") in ("manual", "auto")
            ):
                voice = msg.get('voice')
                if voice is not None and not valid_voice(voice):
                    raise ProtocolError('Unsupported voice')
                style = msg.get('voice_style')
                locale = msg.get('locale', 'en')
                if (style is not None and not valid_style(style)) or locale not in ('en', 'zh-CN'):
                    raise ProtocolError('Unsupported voice style or locale')
                self.voice = voice
                self.voice_style = style
                self.locale = locale
                self.audio.clear()
                self.started = time.monotonic()
                self.state = "listening"
                return []
            if state == "stop" and self.state == "listening":
                if time.monotonic() - self.started > self.recording_timeout:
                    self.abort()
                    raise ProtocolError("Recording expired")
                self.state = "processing"
                return [{"type": "_respond"}]
        raise ProtocolError("Invalid message or session state")

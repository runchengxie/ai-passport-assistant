import json
import time
import uuid


class ProtocolError(ValueError):
    pass


AUDIO = {"format": "opus", "sample_rate": 16000, "channels": 1, "frame_duration": 60}


class Session:
    def __init__(self):
        self.id = uuid.uuid4().hex
        self.state = "new"
        self.audio = []
        self.history = []
        self.started = 0.0

    def abort(self):
        self.audio.clear()
        self.state = "idle"

    def accept(self, raw):
        if isinstance(raw, bytes):
            if self.state != "listening" or not 0 < len(raw) <= 1275:
                raise ProtocolError("Unexpected or oversized audio packet")
            if len(self.audio) >= 1000 or time.monotonic() - self.started > 60:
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
                self.audio.clear()
                self.started = time.monotonic()
                self.state = "listening"
                return []
            if state == "stop" and self.state == "listening":
                self.state = "processing"
                return [{"type": "_respond"}]
        raise ProtocolError("Invalid message or session state")

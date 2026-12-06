"""Bounded experimental USB message framing; no audio or transcript persistence."""
import struct
import zlib

MAGIC = b'\x00APU1'
MAX_PAYLOAD = 4096
FRAME_TIMEOUT_MS = 6000
_HEADER = 8
_OVERHEAD = 12


def encode(message: str | bytes) -> bytes:
    if not isinstance(message, (str, bytes)):
        raise TypeError('USB message must be text or bytes')
    payload = message.encode('utf-8') if isinstance(message, str) else message
    if len(payload) > MAX_PAYLOAD:
        raise ValueError('USB message exceeds limit')
    body = struct.pack('<BH', 1 if isinstance(message, str) else 2, len(payload)) + payload
    return MAGIC + body + struct.pack('<I', zlib.crc32(body))


class Decoder:
    def __init__(self):
        self._buffer = bytearray()
        self._started_ms = None
        self._last_ms = None

    @property
    def buffered(self):
        return len(self._buffer)

    @property
    def deadline_ms(self):
        return None if self._started_ms is None else self._started_ms + FRAME_TIMEOUT_MS

    def expire(self, now_ms: int):
        """Drop only pending framing on deadline or caller clock rollback."""
        if (self._last_ms is not None and now_ms < self._last_ms) or (
            self._started_ms is not None and now_ms - self._started_ms >= FRAME_TIMEOUT_MS
        ):
            self._buffer.clear()
            self._started_ms = None
        self._last_ms = now_ms

    def _drop(self, size):
        if size:
            del self._buffer[:size]
            self._started_ms = None

    def feed(self, data: bytes, now_ms: int):
        """Consume bytes at caller monotonic milliseconds; also expire while idle."""
        self.expire(now_ms)
        # Limit transient storage even if a caller supplies a huge noisy read.
        messages = []
        for offset in range(0, len(data), 256):
            self._buffer.extend(data[offset:offset + 256])
            while True:
                start = self._buffer.find(MAGIC)
                if start < 0:
                    # Retain only a possible prefix, matching the MCU decoder.
                    keep = min(len(self._buffer), len(MAGIC) - 1)
                    while keep and self._buffer[-keep:] != MAGIC[:keep]:
                        keep -= 1
                    self._drop(len(self._buffer) - keep)
                    break
                self._drop(start)
                if len(self._buffer) < _HEADER:
                    break
                kind, size = struct.unpack_from('<BH', self._buffer, len(MAGIC))
                if kind not in (1, 2) or size > MAX_PAYLOAD:
                    self._drop(1)
                    continue
                total = _OVERHEAD + size
                if len(self._buffer) < total:
                    break
                body = self._buffer[len(MAGIC):_HEADER + size]
                checksum, = struct.unpack_from('<I', self._buffer, _HEADER + size)
                if zlib.crc32(body) != checksum:
                    self._drop(1)
                    continue
                payload = bytes(self._buffer[_HEADER:_HEADER + size])
                self._drop(total)
                if kind == 1:
                    try:
                        payload = payload.decode('utf-8')
                    except UnicodeDecodeError:
                        continue
                messages.append(payload)
            if self._buffer and self._started_ms is None:
                self._started_ms = now_ms
        return messages


LINK_PREFIX = b'UL2'
LINK_OVERHEAD = 8


def wrap_link(message: str | bytes, link_id: int) -> bytes:
    if type(link_id) is not int or not 0 < link_id <= 0xffffffff:
        raise ValueError('Invalid USB link ID')
    payload = message.encode('utf-8') if isinstance(message, str) else message
    if not isinstance(payload, bytes) or len(payload) > MAX_PAYLOAD - LINK_OVERHEAD:
        raise ValueError('USB link message exceeds limit')
    return LINK_PREFIX + bytes([1 if isinstance(message, str) else 2]) + struct.pack('<I', link_id) + payload


def unwrap_link(message: str | bytes):
    if not isinstance(message, bytes) or not message.startswith(LINK_PREFIX):
        return 0, message
    if len(message) < LINK_OVERHEAD or message[3] not in (1, 2):
        raise ValueError('Invalid USB link envelope')
    link_id, = struct.unpack_from('<I', message, 4)
    if not link_id:
        raise ValueError('Invalid USB link ID')
    payload = message[LINK_OVERHEAD:]
    return link_id, payload.decode('utf-8') if message[3] == 1 else payload

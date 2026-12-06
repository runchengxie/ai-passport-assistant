"""Bounded experimental USB message framing; no audio or transcript persistence."""
import struct
import zlib

MAGIC = b'\x00APU1'
MAX_PAYLOAD = 4096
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

    @property
    def buffered(self):
        return len(self._buffer)

    def feed(self, data: bytes):
        # Limit transient storage even if a caller supplies a huge noisy read.
        messages = []
        for offset in range(0, len(data), 256):
            self._buffer.extend(data[offset:offset + 256])
            while True:
                start = self._buffer.find(MAGIC)
                if start < 0:
                    del self._buffer[:-len(MAGIC) + 1]
                    break
                del self._buffer[:start]
                if len(self._buffer) < _HEADER:
                    break
                kind, size = struct.unpack_from('<BH', self._buffer, len(MAGIC))
                if kind not in (1, 2) or size > MAX_PAYLOAD:
                    del self._buffer[0]
                    continue
                total = _OVERHEAD + size
                if len(self._buffer) < total:
                    break
                body = self._buffer[len(MAGIC):_HEADER + size]
                checksum, = struct.unpack_from('<I', self._buffer, _HEADER + size)
                if zlib.crc32(body) != checksum:
                    del self._buffer[0]
                    continue
                payload = bytes(self._buffer[_HEADER:_HEADER + size])
                del self._buffer[:total]
                if kind == 1:
                    try:
                        payload = payload.decode('utf-8')
                    except UnicodeDecodeError:
                        continue
                messages.append(payload)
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

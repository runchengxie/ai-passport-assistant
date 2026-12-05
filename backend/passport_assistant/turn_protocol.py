"""Optional negotiated turn framing; legacy raw Opus remains unchanged."""
import struct

MAGIC = b'PAT1'
MAX_OPUS_BYTES = 1275


def valid_request_id(value):
    return type(value) is int and 0 < value <= 0xFFFFFFFF


def encode_audio(request_id, payload):
    if not valid_request_id(request_id) or not 0 < len(payload) <= MAX_OPUS_BYTES:
        raise ValueError('Invalid turn audio')
    return MAGIC + struct.pack('!I', request_id) + payload


def decode_audio(packet):
    if not 8 < len(packet) <= MAX_OPUS_BYTES + 8 or packet[:4] != MAGIC:
        raise ValueError('Invalid turn audio envelope')
    request_id = struct.unpack_from('!I', packet, 4)[0]
    if not valid_request_id(request_id):
        raise ValueError('Invalid request ID')
    return request_id, packet[8:]

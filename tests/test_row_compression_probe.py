"""Malformed-input and reversible independent-row experiment checks."""
import struct
import pytest
from tools.row_compression_probe import decode_rle, encode_frame, decode_row, read_pack


@pytest.mark.parametrize('codec', ['rle', 'delta_rle', 'zlib'])
def test_lossless_and_random_row_access(codec):
    raw = bytes(range(24)) * 3
    encoded = encode_frame(raw, 8, 3, codec)
    for y in (2, 0, 1):
        assert decode_row(encoded, y) == raw[y * 16:(y + 1) * 16] + raw[48 + y * 8:48 + (y + 1) * 8]
    for y in (-1, 3):
        with pytest.raises(ValueError):
            decode_row(encoded, y)
    for bad in (encoded[:5], encoded[:-1], encoded + b'x'):
        with pytest.raises(ValueError):
            decode_row(bad, 0)


@pytest.mark.parametrize('data,width,count', [(b'\x80', 2, 1), (b'\x82\x01', 1, 2), (b'\x00\x01x', 1, 1), (b'', 1, 1)])
def test_rle_rejects_truncated_overrun_and_trailing(data, width, count):
    with pytest.raises(ValueError):
        decode_rle(data, width, count)


def test_bad_frame_metadata():
    data = bytearray(encode_frame(bytes(18), 3, 2, 'rle'))
    struct.pack_into('<I', data, 12, 0)
    with pytest.raises(ValueError):
        decode_row(data, 0)
    with pytest.raises(ValueError):
        read_pack(b'WHALE02\0')


@pytest.mark.parametrize('codec', ['rle', 'delta_rle', 'zlib'])
def test_corrupt_row_payload(codec):
    data = bytearray(encode_frame(bytes(18), 3, 2, codec))
    start = struct.unpack_from('<I', data, 12)[0]
    data[start:] = b'\xff' * (len(data) - start)
    with pytest.raises(ValueError):
        decode_row(data, 0)


def test_reject_invalid_shapes():
    for args in [(b'', 0, 1, 'rle'), (bytes(3), 1, 1, 'bad'), (bytes(2), 1, 1, 'rle')]:
        with pytest.raises(ValueError):
            encode_frame(*args)


def test_pack_shape_budget_rejects_before_decoding(monkeypatch):
    import tools.row_compression_probe as probe
    payload = struct.pack('<I', 2) + b'\x80\x00' + b'\x80\x00'
    total = 32 + 4*8 + 4*len(payload)
    header = b'WHALE02\0' + struct.pack('<HHBBHII', 4096, 4096, 5, 4, 1, total, 32) + bytes(8)
    index = b''.join(struct.pack('<II',64+i*len(payload),len(payload)) for i in range(4))
    def decoder(*args):
        raise AssertionError('Unsupported metadata must fail before expansion')
    monkeypatch.setattr(probe, 'decode_rle', decoder)
    with pytest.raises(ValueError):probe.read_pack(header+index+payload*4)


def test_large_row_dimensions_rejected_before_decompression():
    row = b'ROW\x02' + struct.pack('<HHI',4096,1,21) + struct.pack('<II',20,21) + b'x'
    with pytest.raises(ValueError,match='metadata|bounds'):
        decode_row(row,0)

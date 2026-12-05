"""Host-only reversible row codec probe; never changes production assets."""
import argparse
import hashlib
import json
import struct
import time
import tracemalloc
import zlib
from pathlib import Path
try:
    from .companion_pack import encode_values
except ImportError:
    from companion_pack import encode_values

CODECS = ('rle', 'delta_rle', 'zlib')
MAX_PACK_BYTES = 8 * 1024 * 1024
MAX_WIDTH, MAX_HEIGHT, MAX_FRAMES = 96, 112, 100


def decode_rle(data, width, count):
    if width not in (1, 2) or count <= 0:
        raise ValueError('Invalid RLE shape')
    out = bytearray()
    pos = 0
    while pos < len(data):
        command = data[pos]
        pos += 1
        n = (command & 127) + 1
        size = width if command & 128 else n * width
        if pos + size > len(data) or len(out) + n * width > count * width:
            raise ValueError('Truncated or overrun RLE')
        part = data[pos:pos + size]
        out.extend(part * n if command & 128 else part)
        pos += size
    if len(out) != count * width:
        raise ValueError('Incomplete RLE')
    return bytes(out)


def read_pack(data):
    if not 32 <= len(data) <= MAX_PACK_BYTES or data[:8] != b'WHALE02\0':
        raise ValueError('Invalid pack')
    w, h, fps, clips, frames, size, table = struct.unpack_from('<HHBBHII', data, 8)
    if not 0 < w <= MAX_WIDTH or not 0 < h <= MAX_HEIGHT or fps != 5 or clips != 4 or not 0 < frames <= MAX_FRAMES or size != len(data) or table != clips * frames * 8:
        raise ValueError('Invalid pack metadata')
    start = 32 + table
    if start > len(data):
        raise ValueError('Truncated pack index')
    output = []
    for index in range(clips * frames):
        offset, length = struct.unpack_from('<II', data, 32 + index * 8)
        if offset != start or length < 4 or offset + length > len(data):
            raise ValueError('Invalid frame extent')
        payload = data[offset:offset + length]
        color_size = int.from_bytes(payload[:4], 'little')
        output.append(decode_rle(payload[4:4 + color_size], 2, w * h) + decode_rle(payload[4 + color_size:], 1, w * h))
        start += length
    if start != len(data):
        raise ValueError('Trailing pack data')
    return w, h, output


def _values(data, width):
    return [int.from_bytes(data[i:i + width], 'little') for i in range(0, len(data), width)]


def _delta(data, width, inverse=False):
    values = _values(data, width)
    previous = 0
    out = bytearray()
    for value in values:
        decoded = value ^ previous
        out.extend(decoded.to_bytes(width, 'little'))
        previous = decoded if inverse else value
    return bytes(out)


def encode_frame(planar, w, h, codec):
    if not 0 < w <= MAX_WIDTH or not 0 < h <= MAX_HEIGHT or len(planar) != w * h * 3 or codec not in CODECS:
        raise ValueError('Invalid frame')
    rows = []
    for y in range(h):
        color = planar[y * w * 2:(y + 1) * w * 2]
        alpha = planar[w * h * 2 + y * w:w * h * 2 + (y + 1) * w]
        if codec == 'zlib':
            compressor = zlib.compressobj(1, zlib.DEFLATED, 9)
            row = compressor.compress(color + alpha) + compressor.flush()
        else:
            if codec == 'delta_rle':
                color, alpha = _delta(color, 2), _delta(alpha, 1)
            color = encode_values(_values(color, 2), 2)
            row = struct.pack('<H', len(color)) + color + encode_values(alpha, 1)
        rows.append(row)
    offset = 12 + (h + 1) * 4
    offsets = [offset]
    for row in rows:
        offset += len(row)
        offsets.append(offset)
    return struct.pack('<4sHHI', b'ROW' + bytes([CODECS.index(codec)]), w, h, offset) + struct.pack(f'<{h + 1}I', *offsets) + b''.join(rows)


def decode_row(data, y):
    if len(data) < 12:
        raise ValueError('Truncated row header')
    magic, w, h, size = struct.unpack_from('<4sHHI', data)
    if magic[:3] != b'ROW' or magic[3] >= len(CODECS) or not 0 < w <= MAX_WIDTH or not 0 < h <= MAX_HEIGHT or size != len(data) or not 0 <= y < h or 12 + (h + 1) * 4 > size:
        raise ValueError('Invalid row metadata or bounds')
    offsets = struct.unpack_from(f'<{h + 1}I', data, 12)
    if offsets[0] != 12 + (h + 1) * 4 or offsets[-1] != size or any(a >= b for a, b in zip(offsets, offsets[1:])):
        raise ValueError('Invalid row index')
    row = data[offsets[y]:offsets[y + 1]]
    codec = CODECS[magic[3]]
    if codec == 'zlib':
        try:
            decoder = zlib.decompressobj(9)
            raw = decoder.decompress(row, w * 3 + 1)
        except zlib.error as error:
            raise ValueError('Invalid zlib row') from error
        if len(raw) != w * 3 or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
            raise ValueError('Invalid zlib row extent')
        return raw
    if len(row) < 2:
        raise ValueError('Truncated row')
    split = 2 + int.from_bytes(row[:2], 'little')
    color, alpha = decode_rle(row[2:split], 2, w), decode_rle(row[split:], 1, w)
    if codec == 'delta_rle':
        color, alpha = _delta(color, 2, True), _delta(alpha, 1, True)
    return color + alpha


def benchmark(path):
    with path.open('rb') as stream:
        source = stream.read(MAX_PACK_BYTES + 1)
    w, h, frames = read_pack(source)
    report = {'source_sha256': hashlib.sha256(source).hexdigest(), 'original_pack_bytes': len(source), 'frames': len(frames), 'width': w, 'height': h, 'candidates': {}, 'scope': 'Host Python timings and traced allocations only; not embedded timing, peak RAM, decoder Flash or power. Each row independent; XOR is previous pixel within each plane, never previous frame. Container sizes include 32-byte pack header, 8-byte frame entries, 12-byte frame headers and uint32 row offsets. No production changes.'}
    for codec in CODECS:
        encoded = [encode_frame(frame, w, h, codec) for frame in frames]
        tracemalloc.start()
        begin = time.perf_counter()
        verified = 0
        for frame, data in zip(frames, encoded):
            for y in range(h):
                expected = frame[y * w * 2:(y + 1) * w * 2] + frame[w * h * 2 + y * w:w * h * 2 + (y + 1) * w]
                if decode_row(data, y) != expected:
                    raise ValueError('Lossless verification failed')
                verified += 1
        elapsed = time.perf_counter() - begin
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        report['candidates'][codec] = {'container_bytes': 32 + 8 * len(frames) + sum(map(len, encoded)), 'row_index_and_frame_header_bytes': len(frames) * (12 + (h + 1) * 4), 'verified_rows': verified, 'host_decode_verify_seconds_with_tracemalloc': elapsed, 'host_traced_peak_decode_bytes': peak, 'decoded_row_bytes': w * 3, 'max_encoded_row_bytes': max(max(b - a for a, b in zip(struct.unpack_from(f'<{h + 1}I', e, 12), struct.unpack_from(f'<{h + 1}I', e, 12)[1:])) for e in encoded)}
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pack', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = benchmark(args.pack)
    with args.output.open('x') as output:
        json.dump(result, output, indent=2)
        output.write('\n')
    print(json.dumps(result, indent=2))

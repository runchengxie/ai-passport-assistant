"""Synthetic tests for the experimental, non-rendering resumable decoder."""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_resumable_rle(tmp_path):
    source = tmp_path / 'check.cc'
    source.write_text(r'''
#include <cassert>
#include <cstdint>
#include "frame_rle_stream.h"
struct Reader {
 const uint8_t* data; size_t size; size_t pos = 0;
 bool Byte(uint8_t& v) { if(pos == size) return false; v=data[pos++]; return true; }
};
int main() {
 // A repeat and a literal both cross requested row boundaries.
 const uint8_t bytes[]={0x84,0x34,0x12,3,1,0,2,0,3,0,4,0};
 Reader r{bytes,sizeof(bytes)}; FrameRleCursor<Reader,uint16_t> c(r,9);
 uint16_t row[3]; assert(c.Read(row,3)); assert(row[2]==0x1234);
 assert(c.Skip(1)); assert(c.Read(row,3));
 assert(row[0]==0x1234 && row[1]==1 && row[2]==2);
 assert(!c.Finish()); // Early finish does not silently discard pixels.
 Reader r2{bytes,sizeof(bytes)}; FrameRleCursor<Reader,uint16_t> d(r2,9);
 assert(d.Skip(7)); assert(d.Read(row,2)); assert(row[0]==3 && row[1]==4);
 assert(d.Finish()); assert(d.Finish()); assert(!d.Read(row,1));
 const uint8_t alpha[]={0x83,255,1,10,20};
 Reader a{alpha,sizeof(alpha)}; FrameRleCursor<Reader,uint8_t> ac(a,6);
 uint8_t out[3]; assert(ac.Read(out,3)); assert(ac.Read(out,3));
 assert(out[0]==255 && out[1]==10 && out[2]==20); assert(ac.Finish());
 const uint8_t over[]={0x85,1}; Reader o{over,sizeof(over)};
 FrameRleCursor<Reader,uint8_t> oc(o,5); assert(!oc.Skip(1)); assert(!oc.Finish());
 const uint8_t trunc[]={1,1}; Reader t{trunc,sizeof(trunc)};
 FrameRleCursor<Reader,uint16_t> tc(t,2); assert(!tc.Read(row,1)); assert(!tc.Skip(1)); assert(!tc.Finish());
 const uint8_t tail[]={0x80,2,99}; Reader e{tail,sizeof(tail)};
 FrameRleCursor<Reader,uint8_t> ec(e,1); assert(ec.Skip(1)); assert(!ec.Finish());
 const uint8_t literal[]={2,11,12,13}; Reader l{literal,sizeof(literal)};
 FrameRleCursor<Reader,uint8_t> lc(l,3); assert(lc.Skip(2));
 assert(lc.Read(out,1)); assert(out[0]==13); assert(lc.Finish());
 Reader beyond{alpha,sizeof(alpha)}; FrameRleCursor<Reader,uint8_t> bc(beyond,6);
 assert(!bc.Skip(7)); assert(beyond.pos==0); assert(!bc.Read(out,1));
 Reader nullout{alpha,sizeof(alpha)}; FrameRleCursor<Reader,uint8_t> nc(nullout,6);
 assert(!nc.Read(nullptr,1)); assert(!nc.Finish());
 Reader empty{nullptr,0}; FrameRleCursor<Reader,uint8_t> z(empty,0); assert(!z.Finish());
}
''')
    binary = tmp_path / 'check'
    subprocess.run(['g++', '-std=c++17', '-Wall', '-Wextra', '-Werror', '-I',
                    str(ROOT / 'firmware/main/local_terminal'), str(source), '-o', str(binary)], check=True)
    subprocess.run([str(binary)], check=True)


def test_probe_two_streams_and_exclusive_report(tmp_path):
    import json
    import struct

    binary = tmp_path / 'probe'
    subprocess.run(['g++', '-std=c++17', '-Wall', '-Wextra', '-Werror', '-I',
                    str(ROOT / 'firmware/main/local_terminal'),
                    str(ROOT / 'tools/streaming_frame_probe.cc'), '-o', str(binary)], check=True)
    pixels = 96 * 112
    colors = bytes([255, 0x34, 0x12]) * (pixels // 128)
    alpha = bytes([255, 173]) * (pixels // 128)
    frame = struct.pack('<I', len(colors)) + colors + alpha

    def pack(payload):
        table = b''.join(struct.pack('<II', 64, len(payload)) for _ in range(4))
        header = struct.pack('<8sHHBBHII8x', b'WHALE02\0', 96, 112, 5, 4, 1,
                             64 + len(payload), len(table))
        return header + table + payload

    source = tmp_path / 'whale.pack'
    source.write_bytes(pack(frame))
    output = tmp_path / 'result.json'
    command = [str(binary), '--pack', str(source), '--output', str(output)]
    subprocess.run(command, check=True)
    report = json.loads(output.read_text())
    assert report['frames_verified'] == 4
    assert report['rows_verified'] == 448
    assert report['rgb565_a8_equal']
    assert report['stream_workspace_sizeof_host_bytes'] < report['source_frame_bytes']
    before = output.read_bytes()
    assert subprocess.run(command, capture_output=True).returncode != 0
    assert output.read_bytes() == before
    for malformed in (
        struct.pack('<I', 0) + colors + alpha,
        struct.pack('<I', len(colors) + 1) + colors + alpha,
        frame[:-1],  # truncated alpha
        frame + b'\0',  # alpha tail
        struct.pack('<I', len(colors) + 1) + colors + b'\0' + alpha,  # color tail
        struct.pack('<I', 2) + b'\x80\x34' + alpha,  # truncated color value
    ):
        source.write_bytes(pack(malformed))
        rejected = tmp_path / 'rejected.json'
        assert subprocess.run([str(binary), '--pack', str(source), '--output', str(rejected)],
                              capture_output=True).returncode != 0
        assert not rejected.exists()

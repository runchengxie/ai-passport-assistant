import subprocess
from pathlib import Path
from tools.companion_pack import encode_pixels, encode_alpha_frame, combine_assets
import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_frame_decoder_matches_encoder_and_rejects_overflow(tmp_path):
    pixels = [0x1234] * 200 + list(range(200)) + [0xffff] * 100
    packed = encode_pixels(pixels)
    values = ','.join(map(str, packed))
    expected = ','.join(map(str, pixels))
    source = tmp_path / 'rle.cc'
    source.write_text(f'''
#include "frame_rle.h"
#include <cassert>
#include <cstddef>
struct Reader {{ const unsigned char* p; size_t size; size_t pos=0;
 bool Byte(unsigned char& v) {{ if(pos>=size)return false;v=p[pos++];return true; }} }};
int main(){{
 const unsigned char packed[] = {{{values}}};
 const unsigned short expected[] = {{{expected}}};
 unsigned short out[500]{{}};
 Reader good{{packed,sizeof(packed)}};
 assert(DecodeFrameRle(good,out,500));
 for(int i=0;i<500;i++)assert(out[i]==expected[i]);
 Reader truncated{{packed,sizeof(packed)-1}};
 assert(!DecodeFrameRle(truncated,out,500));
 Reader overflow{{packed,sizeof(packed)}};
 assert(!DecodeFrameRle(overflow,out,499));
}}
''')
    binary = tmp_path / 'rle'
    subprocess.run(['g++', '-std=c++17', '-Wall', '-Wextra', '-Werror', '-I', str(ROOT/'firmware/main/local_terminal'), str(source), '-o', str(binary)], check=True)
    subprocess.run([str(binary)], check=True)


def test_combined_assets_reject_overlap_and_partition_overflow():
    combined = combine_assets(b'base', b'pet')
    assert combined[:4] == b'base' and combined[0x200000:] == b'pet'
    with pytest.raises(ValueError):
        combine_assets(bytes(0x200001), b'pet')
    with pytest.raises(ValueError):
        combine_assets(b'base', bytes(0x2a0001))


def test_real_frame_source_rejects_bad_index_and_reads_bounded_flash(tmp_path):
    import struct
    frame = encode_alpha_frame(bytes([16,68,160,255]) * (96 * 112))
    size = 64 + len(frame)
    header = struct.pack('<8sHHBBHII8x', b'WHALE02\0', 96,112,5,4,1,size,32)
    pack = header + struct.pack('<II',64,len(frame)) * 4 + frame
    (tmp_path/'pack.bin').write_bytes(pack)
    (tmp_path/'esp_partition.h').write_text(r'''
#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <vector>
#define ESP_OK 0
#define ESP_PARTITION_TYPE_DATA 1
#define ESP_PARTITION_SUBTYPE_ANY 0xff
struct esp_partition_t {size_t size;};
extern std::vector<uint8_t> flash;
inline const esp_partition_t* esp_partition_find_first(int,int,const char*) {static esp_partition_t p{0x4a0000};return &p;}
inline int esp_partition_read(const esp_partition_t*,size_t pos,void* out,size_t size) {
 if(pos>flash.size() || size>flash.size()-pos)return -1;
 std::memcpy(out,flash.data()+pos,size);return 0;}
''')
    (tmp_path/'check.cc').write_text(r'''
#include "companion_frames.h"
#include <fstream>
#include <iterator>
#include <cassert>
std::vector<uint8_t> flash(0x200000,0xff);
int main(int argc,char** argv) {
 assert(argc==2);
 std::ifstream input(argv[1],std::ios::binary);
 flash.insert(flash.end(),std::istreambuf_iterator<char>(input),{});
 CompanionFrames source;
 assert(source.Initialize());
 uint16_t pixels[96*112]{};uint8_t alpha[96*112]{};
 assert(source.Load(0,999,pixels,alpha));
 assert(pixels[0]==0x1234 && pixels[96*112-1]==0x1234 && alpha[0]==255);
 assert(!source.Load(4,0,pixels,alpha));
 flash[0x200000+32]=0xff;flash[0x200000+33]=0xff;flash[0x200000+34]=0xff;flash[0x200000+35]=0x7f;
 assert(!source.Load(0,0,pixels,alpha));
}
''')
    binary = tmp_path/'check'
    subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-I',str(tmp_path),'-I',str(ROOT/'firmware/main/local_terminal'),str(tmp_path/'check.cc'),'-o',str(binary)],check=True)
    subprocess.run([str(binary),str(tmp_path/'pack.bin')],check=True)


def test_transparent_frame_preserves_alpha_and_rejects_truncation(tmp_path):
    from tools.companion_pack import encode_alpha_frame
    rgba = bytes([12,80,130,0, 12,80,130,127, 12,80,130,255])
    packed = encode_alpha_frame(rgba)
    src=tmp_path/'alpha.cc'
    src.write_text('''
#include "frame_rle.h"
#include <cassert>
struct Reader {const unsigned char*p;unsigned size,pos=0;bool Byte(unsigned char&v){if(pos>=size)return false;v=p[pos++];return true;}};
int main(){const unsigned char b[]={'''+','.join(map(str,packed))+'''};
 unsigned short rgb[3]{};unsigned char alpha[4]={1,1,1,99};
 Reader r{b,sizeof(b)};assert(DecodeAlphaFrame(r,rgb,alpha,3));
 assert(rgb[0]==0 && alpha[0]==0 && alpha[1]==127 && alpha[2]==255 && alpha[3]==99);
 Reader bad{b,sizeof(b)-1};assert(!DecodeAlphaFrame(bad,rgb,alpha,3));
}
''')
    binary=tmp_path/'alpha'
    subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-I',str(ROOT/'firmware/main/local_terminal'),str(src),'-o',str(binary)],check=True)
    subprocess.run([str(binary)],check=True)

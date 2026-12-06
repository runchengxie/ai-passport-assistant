import subprocess
from pathlib import Path


def test_checked_cache_without_exceptions_and_sticky_failures(tmp_path):
    root=Path(__file__).resolve().parents[1];source=tmp_path/'cache.cc';binary=tmp_path/'cache'
    source.write_text(r'''
#include "firmware/main/local_terminal/frame_sample_cache.h"
#include <cassert>
#include <cstdint>
#include <vector>
struct Reader{std::vector<uint8_t> data;size_t at=0;bool Byte(uint8_t& out){if(at==data.size())return false;out=data[at++];return true;}};
int main(){
 Reader c{{0x85,0x34,0x12}},a{{0x85,0x80}};
 FrameSampleCache<Reader,2,3> cache(c,a);
 uint16_t color=0;uint8_t alpha=0;
 assert(cache.Read(1,0,color,alpha)&&color==0x1234&&alpha==0x80);
 assert(cache.Read(0,1,color,alpha));assert(cache.Read(1,2,color,alpha));
 color=7;alpha=8;assert(!cache.Read(0,0,color,alpha));assert(color==7&&alpha==8);
 assert(cache.Failed());assert(!cache.Read(0,2,color,alpha));assert(!cache.Finish());
 Reader c2{{0x85,0x34,0x12}},bad{{0x85}};
 FrameSampleCache<Reader,2,3> rejected(c2,bad);assert(!rejected.Read(0,0,color,alpha));assert(rejected.Failed());
 Reader c3{{0x85,0x34,0x12}},a3{{0x85,0x80,0}};
 FrameSampleCache<Reader,2,3> trailing(c3,a3);assert(trailing.Read(0,0,color,alpha));assert(!trailing.Finish());
 Reader c4{{0x85,0x34,0x12}},a4{{0x85,0x80}};
 FrameSampleCache<Reader,2,3> valid(c4,a4);assert(valid.Read(1,1,color,alpha));assert(valid.Finish());assert(valid.Finish());
 assert(!valid.Read(0,0,color,alpha)); // in-bounds read after Finish
 assert(valid.Failed());
 Reader cx{{0x85,0x34,0x12}},ax{{0x85,0x80}};
 FrameSampleCache<Reader,2,3> invalid_x(cx,ax);
 color=7;alpha=8;assert(!invalid_x.Read(2,0,color,alpha));
 assert(invalid_x.Failed()&&color==7&&alpha==8&&cx.at==0&&ax.at==0);
 Reader cy{{0x85,0x34,0x12}},ay{{0x85,0x80}};
 FrameSampleCache<Reader,2,3> invalid_y(cy,ay);
 assert(!invalid_y.Read(0,3,color,alpha));
 assert(invalid_y.Failed()&&color==7&&alpha==8&&cy.at==0&&ay.at==0);
}
''')
    subprocess.run(['c++','-std=c++23','-fno-exceptions','-fno-rtti','-Wall','-Wextra','-Werror','-I',str(root),str(source),'-o',str(binary)],check=True)
    subprocess.run([str(binary)],check=True)

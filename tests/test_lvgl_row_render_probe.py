"""Host-only pinned LVGL experiment and malformed-stream boundaries."""
import importlib.util
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('lvgl_probe', ROOT / 'tools/lvgl_row_render_probe.py')
PROBE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PROBE)


def test_balanced_extraction():
    assert PROBE.function('prefix int f(int a) { if(a) { return 1; } return 0; } tail', 'int f(').endswith('return 0; }')


@pytest.fixture(scope='module')
def sampler(tmp_path_factory):
    directory = tmp_path_factory.mktemp('sample-stream')
    source = directory / 'test.cc'
    source.write_text(r'''
#include "frame_sample_stream.h"
#include <vector>
struct Reader { std::vector<uint8_t> bytes; size_t at=0; bool Byte(uint8_t& b) { if(at==bytes.size()) return false; b=bytes[at++]; return true; } };
int main(int argc,char**) {
 Reader c{{0x85,42,0}},a{{0x85,127}};
 if(argc==2) a.bytes.pop_back();
 if(argc==3) a.bytes.push_back(1);
 FrameSampleStream<Reader,2,3> s(c,a);
 try {
  if(s.Color(0,0)!=42 || s.Alpha(0,0)!=127 || s.Color(1,1)!=42 || s.Color(0,0)!=42) return 2;
  if(argc==5) { s.Color(2,0); return 5; }
  if(argc==6) { s.Alpha(0,3); return 6; }
  if(s.Color(1,2)!=42) return 3;
  if(argc==4) { s.Color(0,0); return 4; }
  return s.Finish()?0:1;
 } catch(const std::exception&) { return 1; }
}
''')
    binary = directory / 'test'
    subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-I',str(ROOT / 'firmware/main/local_terminal'),str(source),'-o',str(binary)],check=True)
    return binary


@pytest.mark.parametrize('args,valid', [([],True),(['truncated'],False),(['extra','tail'],False),(['old','row','request'],False),(['invalid','x','boundary','request'],False),(['invalid','y','boundary','sample','request'],False)])
def test_stream_cache_boundaries(sampler,args,valid):
    assert (subprocess.run([str(sampler),*args]).returncode == 0) == valid


def test_pinned_generation_requires_expected_load_expressions(tmp_path):
    (tmp_path / 'src/draw/sw').mkdir(parents=True)
    (tmp_path / 'src/misc').mkdir(parents=True)
    (tmp_path / 'src/draw/sw/lv_draw_sw_transform.c').write_text('invalid vendor revision')
    (tmp_path / 'src/misc/lv_color.c').write_text('')
    with pytest.raises(ValueError):
        PROBE.generate(tmp_path)


@pytest.fixture(scope='module')
def pinned_binary():
    import os
    path = os.environ.get('LVGL_ROW_PROBE_BINARY')
    if not path:
        pytest.skip('set LVGL_ROW_PROBE_BINARY to run generated pinned-LVGL pack tests')
    return Path(path)


def synthetic_pack():
    import struct
    # Repeats cross row boundaries, including the final partial 128-pixel run.
    n = 96 * 112
    colors = b''.join(bytes([0x80 | (min(128, n-i)-1), 0x34, 0x12]) for i in range(0,n,128))
    alpha = b''.join(bytes([0x80 | (min(128, n-i)-1), 127]) for i in range(0,n,128))
    frame = struct.pack('<I',len(colors)) + colors + alpha
    table = b''.join(struct.pack('<II',64+i*len(frame),len(frame)) for i in range(4))
    header = struct.pack('<8sHHBBHII8s',b'WHALE02\0',96,112,5,4,1,64+len(frame)*4,32,b'\0'*8)
    return header + table + frame*4


@pytest.mark.parametrize('damage', ['none','short-header','truncated','invalid-index','zero-color-length','truncated-alpha','extra-alpha'])
def test_pinned_pack_input_validation(pinned_binary,tmp_path,damage):
    import struct
    data = bytearray(synthetic_pack())
    if damage == 'short-header':
        data = data[:20]
    elif damage == 'truncated':
        data.pop()
    elif damage == 'invalid-index':
        struct.pack_into('<I',data,32,len(data)+1)
    elif damage == 'zero-color-length':
        struct.pack_into('<I',data,64,0)
    elif damage == 'truncated-alpha':
        # Preserve the container length, break the final alpha command value.
        data[-1] = 0
        data[-2] = 0x7f
    elif damage == 'extra-alpha':
        data.append(0)
        struct.pack_into('<I',data,16,len(data))
        struct.pack_into('<I',data,60,struct.unpack_from('<I',data,60)[0]+1)
    path=tmp_path / 'input.pack'
    path.write_bytes(data)
    result=subprocess.run([str(pinned_binary),str(path)],capture_output=True,text=True)
    assert (result.returncode == 0) == (damage == 'none'), result.stderr


def test_existing_artifact_directory_is_preserved(tmp_path,monkeypatch):
    marker=tmp_path / 'report.json'
    marker.write_text('retained report')
    monkeypatch.setattr('sys.argv',['probe','--lvgl',str(tmp_path/'absent-vendor'),'--pack',str(tmp_path/'absent-pack'),'--output-dir',str(tmp_path)])
    with pytest.raises(FileExistsError):
        PROBE.main()
    assert marker.read_text() == 'retained report'


def test_oversized_sparse_pack_is_rejected_before_verification(pinned_binary,tmp_path):
    import struct
    size=8*1024*1024+1
    data=bytearray(synthetic_pack())
    struct.pack_into('<I',data,16,size)
    path=tmp_path/'oversized.pack'
    path.write_bytes(data)
    with path.open('r+b') as stream:stream.truncate(size)
    result=subprocess.run([str(pinned_binary),str(path)],capture_output=True,text=True)
    assert result.returncode != 0

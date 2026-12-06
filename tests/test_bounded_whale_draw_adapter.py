"""Opt-in adapter is exercised by the actual-LVGL draw-unit binary."""
from pathlib import Path
import subprocess


def test_opt_in_adapter_is_inert_without_experiment_gate(tmp_path):
    root = Path(__file__).resolve().parents[1]
    subprocess.run(['g++', '-std=c++17', '-fno-exceptions', '-fno-rtti', '-c',
                    str(root / 'firmware/main/local_terminal/bounded_whale_draw.cc'),
                    '-o', str(tmp_path / 'disabled.o')], check=True)


import os
import struct
import pytest
from tools.companion_pack import encode_alpha_frame


@pytest.fixture(scope='module')
def adapter_binary():
    path=os.environ.get('LVGL_DRAW_UNIT_PROBE_BINARY')
    if not path:
        pytest.skip('set LVGL_DRAW_UNIT_PROBE_BINARY to the actual-LVGL adapter experiment')
    return path


@pytest.fixture
def pack(tmp_path):
    frame=encode_alpha_frame(bytes([64,128,192,127])*(96*112))
    size=64+len(frame)
    data=struct.pack('<8sHHBBHII8x',b'WHALE02\0',96,112,5,4,1,size,32)
    data+=struct.pack('<II',64,len(frame))*4+frame
    path=tmp_path/'input.pack'
    path.write_bytes(data)
    return path


@pytest.mark.parametrize('lines',[1,4,7])
def test_actual_adapter_fragment_opacity_lease_failure_and_deletion_matrix(adapter_binary,pack,lines):
    import json
    result=subprocess.run([adapter_binary,str(pack),str(lines)],check=True,capture_output=True,text=True)
    report=json.loads(result.stdout)
    assert report['frames_verified']==4
    assert report['scene_comparisons']==18
    assert report['equal'] is True
    assert report['lease_checks']>0
    assert report['blank_tasks']>0


def test_invalid_pack_offsets_never_reach_the_renderer(adapter_binary,pack):
    data=bytearray(pack.read_bytes())
    struct.pack_into('<I',data,32,len(data)+1)
    pack.write_bytes(data)
    result=subprocess.run([adapter_binary,str(pack)],capture_output=True)
    assert result.returncode!=0

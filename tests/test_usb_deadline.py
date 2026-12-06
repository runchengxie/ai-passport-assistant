"""Identical explicit millisecond traces exercise both actual wire decoders."""
import subprocess
from pathlib import Path

import pytest
from passport_assistant.usb_wire import Decoder, encode


@pytest.fixture
def cpp_decoder(tmp_path):
    root = Path(__file__).resolve().parents[1]
    source = tmp_path / 'deadline.cc'
    source.write_text(r'''
#include "firmware/main/local_terminal/usb_wire.h"
#include <iostream>
#include <string>
int main(){UsbWire::Decoder decoder;uint64_t now;std::string hex;
 while(std::cin>>now>>hex){decoder.Expire(now);
  if(hex!="-")for(size_t i=0;i<hex.size();i+=2){auto byte=std::stoul(hex.substr(i,2),nullptr,16);
   decoder.Byte(uint8_t(byte),now,[&](uint8_t kind,const uint8_t*p,size_t n){
    uint8_t out[UsbWire::kMaxPayload+UsbWire::kOverhead];auto size=UsbWire::Encode(kind,p,n,out,sizeof out);
    for(size_t j=0;j<size;++j){std::printf("%02x",out[j]);}std::printf("\n");});}
  std::printf("buffer %zu\n",decoder.buffered());
 }
}
''')
    binary = tmp_path / 'deadline'
    subprocess.run(['c++', '-std=c++23', '-Wall', '-Wextra', '-Werror', '-I', str(root),
                    str(source), '-o', str(binary)], check=True)
    return binary


@pytest.mark.parametrize('trace,expected', [
    ([(100, encode(b'legal')[:9]), (6099, encode(b'legal')[9:])], [b'legal']),
    ([(100, b'\x00APU1\x02\x00\x10'), (6100, b''), (6101, encode(b'fresh'))], [b'fresh']),
    ([(100, b'\x00APU1\x02\x00\x10'), (3000, b'x'), (6099, b'x'),
      (6100, b'x'), (6101, encode(b'fresh'))], [b'fresh']),
    ([(100, encode(b'old')[:9]), (2000, b'x'), (1500, b''),
      (1501, encode(b'fresh'))], [b'fresh']),
    ([(100, encode(b'complete')), (6100, b''), (6200, encode(b'next'))], [b'complete', b'next']),
    ([(0, b'\x00'), (6000, encode(b'fresh'))], [b'fresh']),
    ([(0, b'noise'), (5900, encode(b'legal')[:9]), (6001, encode(b'legal')[9:])], [b'legal']),
    ([(0, encode(b'x' * 4096))], [b'x' * 4096]),
])
def test_python_cpp_deadline_parity(cpp_decoder, trace, expected):
    decoder = Decoder()
    messages = []
    expected_lines = []
    for now, chunk in trace:
        decoder.expire(now)
        completed = decoder.feed(chunk, now)
        messages.extend(completed)
        expected_lines.extend(encode(message).hex() for message in completed)
        assert decoder.buffered <= 4108
        expected_lines.append(f'buffer {decoder.buffered}')
    assert messages == expected
    commands = ''.join(f'{now} {chunk.hex() or "-"}\n' for now, chunk in trace)
    result = subprocess.run([str(cpp_decoder)], input=commands, text=True, capture_output=True, check=True)
    assert result.stdout.splitlines() == expected_lines

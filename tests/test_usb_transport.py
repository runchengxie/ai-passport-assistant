import struct
import zlib
import pytest
from passport_assistant.usb_wire import Decoder, encode, MAX_PAYLOAD

@pytest.mark.parametrize('message',['{"type":"hello"}', '你好肥鱼', bytes(range(256)), b''])
def test_fragmented_messages(message):
    wire=encode(message)
    decoder=Decoder(); out=[]
    for byte in wire:out.extend(decoder.feed(bytes([byte]), 0))
    assert out==[message]

def test_corrupt_noise_oversize_and_unknown_recover():
    good=encode(b'last')
    bad=bytearray(encode(b'damaged'));bad[-1]^=1
    invalid=b'\x00APU1'+bytes([9])+struct.pack('<H',0)+b'xxxx'
    oversize=b'\x00APU1\x02'+struct.pack('<H',65535)
    decoder=Decoder()
    assert decoder.feed(b'boot log\n'+bytes(bad)+invalid+oversize+good, 0)==[b'last']
    assert decoder.buffered<=MAX_PAYLOAD+12

def test_invalid_utf8_is_rejected():
    body=b'\x01\x01\x00\xff'
    wire=b'\x00APU1'+body+struct.pack('<I',zlib.crc32(body))
    assert Decoder().feed(wire+encode('valid'), 0)==['valid']

def test_size_limit_and_large_input():
    with pytest.raises(ValueError):encode(b'x'*(MAX_PAYLOAD+1))
    decoder=Decoder()
    assert decoder.feed(b'x'*1000000+encode(b'y'), 0)==[b'y']
    assert decoder.buffered==0
    assert Decoder().feed(encode(b'x'*MAX_PAYLOAD), 0)==[b'x'*MAX_PAYLOAD]

def test_portable_cpp_codec_matches_python_and_recovers(tmp_path):
    import subprocess
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    source=tmp_path/'probe.cc'
    source.write_text(r'''
#include "firmware/main/local_terminal/usb_wire.h"
#include <cstdio>
int main() {
    UsbWire::Decoder decoder;
    int byte; unsigned calls=0;
    while ((byte=std::getchar())!=EOF) decoder.Byte(uint8_t(byte), 0, [&](uint8_t kind,const uint8_t* p,size_t n) {
        ++calls;
        std::array<uint8_t,UsbWire::kMaxPayload+UsbWire::kOverhead> out;
        auto size=UsbWire::Encode(kind,p,n,out.data(),out.size());
        std::fwrite(out.data(),1,size,stdout);
    });
    std::fprintf(stderr,"%u",calls);
}
''')
    binary=tmp_path/'probe'
    subprocess.run(['c++','-std=c++23','-Wall','-Wextra','-Werror','-I',str(root),str(source),'-o',str(binary)],check=True)
    messages=['你好肥鱼',b'',bytes(range(256))*16]
    wire=b''.join(encode(m) for m in messages)
    corrupt=bytearray(encode(b'bad'));corrupt[-1]^=128
    invalid=[]
    for payload in (b'\xff',b'\xc0\x80',b'\xed\xa0\x80',b'\xf4\x90\x80\x80',b'\xe2\x82'):
        body=struct.pack('<BH',1,len(payload))+payload
        invalid.append(b'\x00APU1'+body+struct.pack('<I',zlib.crc32(body)))
    result=subprocess.run([str(binary)],input=b'boot'+bytes(corrupt)+b''.join(invalid)+wire,capture_output=True,check=True)
    assert result.stderr==b'3'
    assert result.stdout==wire
    assert Decoder().feed(result.stdout, 0)==messages

@pytest.mark.parametrize('message',['你好肥鱼',b'packet',b''])
def test_link_envelope_preserves_type_and_nonce(message):
    from passport_assistant.usb_wire import wrap_link,unwrap_link
    assert unwrap_link(wrap_link(message,123))==(123,message)
    assert unwrap_link(message)==(0,message)
    for nonce in (0,False,-1,2**32):
        with pytest.raises(ValueError):wrap_link(message,nonce)
    with pytest.raises(ValueError):wrap_link(b'x'*4089,1)


def test_cpp_link_envelope_matches_python_and_rejects_old_nonce(tmp_path):
    import subprocess
    from pathlib import Path
    from passport_assistant.usb_wire import wrap_link
    root=Path(__file__).resolve().parents[1];source=tmp_path/'link.cc';binary=tmp_path/'link'
    source.write_text(r'''
#include "firmware/main/local_terminal/usb_link_envelope.h"
#include <cassert>
#include <cstdio>
int main(){
    uint8_t output[UsbWire::kMaxPayload+UsbWire::kOverhead];
    const uint8_t text[]={0xe4,0xbd,0xa0,0xe5,0xa5,0xbd};
    auto n=UsbLinkEnvelope::Encode(0x12345678,false,text,sizeof text,output,sizeof output);
    assert(n);std::fwrite(output,1,n,stdout);
    UsbWire::Decoder decoder;int calls=0;
    for(size_t i=0;i<n;++i)decoder.Byte(output[i],0,[&](uint8_t kind,const uint8_t* p,size_t size){
        bool binary=false;auto original=p;auto original_size=size;
        assert(!UsbLinkEnvelope::Decode(5,kind,p,size,binary));
        assert(p==original&&size==original_size);
        assert(UsbLinkEnvelope::Decode(0x12345678,kind,p,size,binary));
        assert(!binary&&size==sizeof text&&std::memcmp(p,text,size)==0);++calls;
    });assert(calls==1);
}
''')
    subprocess.run(['c++','-std=c++23','-Wall','-Wextra','-Werror','-I',str(root),str(source),'-o',str(binary)],check=True)
    output=subprocess.run([str(binary)],capture_output=True,check=True).stdout
    assert output==encode(wrap_link('你好',0x12345678))

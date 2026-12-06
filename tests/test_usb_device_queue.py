import subprocess
from pathlib import Path


def test_usb_tx_queue_is_bounded_and_releases_payloads(tmp_path):
    root=Path(__file__).resolve().parents[1]
    src=tmp_path/'queue.cc'
    src.write_text(r'''
#include "firmware/main/local_terminal/usb_tx_queue.h"
#include <cassert>
int main(){
    UsbTxQueue q;
    for(int i=0;i<8;++i) assert(q.Push("x",false));
    assert(!q.Push("x",false));
    for(int i=0;i<8;++i){auto v=q.Pop();assert(v&&v->payload=="x");}
    assert(!q.Pop());assert(q.bytes()==0);
    assert(!q.Push(std::string(4097,'x'),true));
    assert(q.Push(std::string(4096,'a'),true));assert(q.Push(std::string(4096,'b'),true));
    assert(!q.Push("x",false));
    q.Clear();assert(q.bytes()==0);assert(!q.Pop());assert(q.Push("ok",false));
}
''')
    subprocess.run(['c++','-std=c++23','-Wall','-Wextra','-Werror','-I',str(root),str(src),'-o',str(tmp_path/'queue')],check=True)
    subprocess.run([str(tmp_path/'queue')],check=True)

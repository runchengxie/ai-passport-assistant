import subprocess
from pathlib import Path


def test_server_hello_and_message_allowlist(tmp_path):
    p = tmp_path / "policy.cc"
    p.write_text("""
#include "local_terminal/server_policy.h"
#include <cassert>
int main(){
 assert(ValidServerAudio("websocket","opus",16000,1,60));
 assert(!ValidServerAudio(nullptr,"opus",16000,1,60));
 assert(!ValidServerAudio("websocket",nullptr,16000,1,60));
 assert(!ValidServerAudio("websocket","opus",24000,1,60));
 assert(!ValidServerAudio("websocket","opus",16000,2,60));
 assert(!ValidServerAudio("websocket","opus",16000,1,20));
 assert(AllowLocalMessage("tts") && !AllowLocalMessage("notify") && !AllowLocalMessage("mcp") && !AllowLocalMessage("system"));
}
""")
    out = tmp_path / "policy"
    subprocess.run(
        [
            "g++",
            "-std=c++17",
            "-I",
            str(Path("firmware/main").resolve()),
            str(p),
            "-o",
            str(out),
        ],
        check=True,
    )
    subprocess.run([str(out)], check=True)

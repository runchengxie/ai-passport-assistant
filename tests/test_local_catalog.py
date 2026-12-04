import subprocess
from pathlib import Path


def test_catalog_has_runtime_language_fallback_and_endpoint_guards(tmp_path):
    src = tmp_path / "check.cc"
    src.write_text("""
#include "local_terminal/catalog.h"
#include "local_terminal/endpoint.h"
#include <cassert>
#include <cstring>
int main(){
 assert(std::strcmp(LocalText(LocalKey::Listening,false),"Listening")==0);
 assert(std::strcmp(LocalText(LocalKey::Listening,true),"聆听中")==0);
 assert(ValidLocalEndpoint("ws://192.168.1.9:18791/xiaozhi/v1/"));
 assert(!ValidLocalEndpoint("ws://evil.example/xiaozhi/v1/"));
 assert(!ValidLocalEndpoint("ws://8.8.8.8/xiaozhi/v1/"));
 assert(!ValidLocalEndpoint("ws://192.168.1.9:18791/xiaozhi/v1/?token=x"));
 assert(!ValidLocalEndpoint("ws://192.168.1.9:0/xiaozhi/v1/"));
}
""")
    out = tmp_path / "check"
    subprocess.run(
        [
            "g++",
            "-std=c++17",
            "-I",
            str(Path("firmware/main").resolve()),
            str(src),
            "-o",
            str(out),
        ],
        check=True,
    )
    subprocess.run([str(out)], check=True)

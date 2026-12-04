import re, subprocess, os
from pathlib import Path


def method(source, name):
    match = re.search(r"^.*WebSocket::" + name + r"\([^;]*?\)\s*\{", source, re.M)
    assert match
    depth = 0
    for token in re.finditer(
        r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|[{}]', source[match.start() :], re.S
    ):
        if token[0] == "{":
            depth += 1
        if token[0] == "}":
            depth -= 1
            if depth == 0:
                return source[match.start() : match.start() + token.end()]
    raise AssertionError(name)


def test_actual_frame_assembler_rejects_declared_and_fragmented_oversize(tmp_path):
    source = Path("firmware/vendor/esp-ml307/src/web_socket.cc").read_text()
    body = method(source, "OnTcpData")
    unit = r"""
#include <string>
#include <vector>
#include <functional>
#include <cstring>
#include <cstdint>
#include <cassert>
#define ESP_LOGE(...)
#define HANDSHAKE_SUCCESS_BIT 1
#define HANDSHAKE_FAILED_BIT 2
inline void xEventGroupSetBits(int,int){}
class WebSocket {public:
 std::string receive_buffer_;bool handshake_completed_=true,connected_=true;
 int handshake_event_group_=0;bool is_fragmented_=false,is_binary_=false,limit_failed_=false;
 size_t receive_buffer_size_=2048,max_message_size_=4096;
 std::vector<char> current_message_;
 std::function<void()> on_disconnected_;
 std::function<void(const char*,size_t,bool)> on_data_;
 std::function<void(const char*,size_t)> on_pong_;
 bool SendControlFrame(uint8_t,const void*,size_t){return true;}
 void OnTcpData(const std::string&);
};
// BODY
std::string frame(unsigned opcode,size_t n,bool fin=true){std::string s;s+=char((fin?128:0)|opcode);s+=char(126);s+=char(n>>8);s+=char(n);s+=std::string(n,'x');return s;}
int main(){
 WebSocket normal;int received=0;
 normal.on_data_=[&](const char*,size_t n,bool){received+=n;};normal.OnTcpData(frame(2,60));assert(received==60);
 WebSocket huge;int closed=0;huge.on_disconnected_=[&](){closed++;};
 std::string header="\x82\x7f\x00\x00\x00\x01\x00\x00\x00\x00"s;
 huge.OnTcpData(header);assert(closed==1 && huge.receive_buffer_.empty());
 WebSocket fragmented;int delivered=0;fragmented.on_data_=[&](const char*,size_t,bool){delivered++;};
 fragmented.OnTcpData(frame(2,3000,false));fragmented.OnTcpData(frame(0,3000,true));
 assert(!fragmented.connected_ && delivered==0 && fragmented.current_message_.empty());
 WebSocket handshake;handshake.handshake_completed_=false;
 for(int i=0;i<20;i++)handshake.OnTcpData(std::string(1000,'a'));
 assert(handshake.receive_buffer_.size()<=6160 && !handshake.connected_);
}
""".replace("// BODY", body).replace(
        "int main(){", "using namespace std::string_literals;\nint main(){"
    )
    cpp = tmp_path / "bounds.cc"
    cpp.write_text(unit)
    binary = tmp_path / "bounds"
    subprocess.run(
        [
            "g++",
            "-std=c++17",
            "-fsanitize=address,undefined",
            str(cpp),
            "-o",
            str(binary),
        ],
        check=True,
    )
    subprocess.run(
        [str(binary)], check=True, env={**os.environ, "ASAN_OPTIONS": "detect_leaks=0"}
    )

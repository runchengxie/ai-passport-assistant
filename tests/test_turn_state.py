import subprocess
from pathlib import Path


def test_pending_turn_blocks_capture_and_cancel_blocks_playback(tmp_path):
    source = tmp_path / "turn.cc"
    source.write_text("""
#include "local_terminal/turn_state.h"
#include <cassert>
int main(){ LocalTurn t;
 assert(t.CanRecord() && !t.CanPlay());
 t.Submit();assert(t.Pending() && !t.CanRecord());
 t.BeginReply();assert(!t.Pending() && t.CanPlay());
 t.Cancel();assert(!t.CanPlay() && t.CanRecord());
 t.Submit();t.RequestCancel();assert(!t.CanRecord() && !t.CanPlay() && !t.AllowCapture(true));t.Cancel();assert(!t.Pending());
 assert(!t.AllowCapture(false) && t.AllowCapture(true));
 t.Submit();assert(!t.AllowCapture(true));
}
""")
    binary = tmp_path / "turn"
    subprocess.run(
        [
            "g++",
            "-std=c++17",
            "-I",
            str(Path("firmware/main").resolve()),
            str(source),
            "-o",
            str(binary),
        ],
        check=True,
    )
    subprocess.run([str(binary)], check=True)

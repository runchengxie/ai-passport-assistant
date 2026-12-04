from pathlib import Path
import subprocess
import re
from passport_assistant.voices import VOICES

ROOT = Path(__file__).resolve().parents[1]


def test_recording_clock_does_not_restart_on_repeated_status_and_handles_wrap(tmp_path):
    source = tmp_path / 'clock.cc'
    source.write_text(r'''
#include "companion_state.h"
#include "companion_layout.h"
#include "voices.h"
#include <cassert>
int main() {
    assert(CompanionLayout::kSceneY+CompanionLayout::kSceneHeight<=CompanionLayout::kDialogY);
    CompanionState s;
    s.Set(CompanionPhase::Listening, 1000);
    s.Set(CompanionPhase::Listening, 4000);
    assert(s.Seconds(5000) == 4);
    assert(s.Seconds(99999) == 60);
    s.Set(CompanionPhase::Thinking, 99999);
    assert(s.Seconds(100000) == 0);
    s.Set(CompanionPhase::Listening, 0xffffff00U);
    assert(s.Seconds(0x00000ab8U) == 3);
    assert(std::strcmp(LocalVoices::ValidOrDefault("injected"), "sage") == 0);
    assert(std::strcmp(LocalVoices::Next("verse"), "marin") == 0);
}
''')
    binary = tmp_path / 'clock'
    subprocess.run(['g++', '-std=c++17', '-Wall', '-Wextra', '-Werror',
                    '-I', str(ROOT / 'firmware/main/local_terminal'), str(source), '-o', str(binary)], check=True)
    subprocess.run([str(binary)], check=True)


def test_voice_catalogs_and_pixel_bounds_match_embedded_contract():
    header = (ROOT / 'firmware/main/local_terminal/voices.h').read_text()
    assert tuple(re.findall(r'"([a-z]+)"', re.search(r'kNames\[\]\s*=\s*\{([^}]+)\}', header, re.S).group(1))) == VOICES

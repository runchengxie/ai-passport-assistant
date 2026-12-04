from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def test_actual_setup_override_attaches_only_after_base_widgets_exist(tmp_path):
    text = (ROOT/'firmware/main/local_terminal/local_display.h').read_text()
    marker = 'void SetupUI() override'
    start = text.find(marker)
    assert start >= 0, 'Companion must attach through the deferred SetupUI lifecycle'
    brace = text.index('{', start)
    depth = 1
    end = brace + 1
    while depth:
        depth += (text[end] == '{') - (text[end] == '}')
        end += 1
    method = text[start:end]
    src = tmp_path/'lifecycle.cc'
    src.write_text('''
#include <cassert>
class SpiLcdDisplay { protected: bool ready=false; public:
 virtual void SetupUI(){ready=true;}
 bool IsSetupUICalled() const {return ready;}
};
class LocalDisplay: public SpiLcdDisplay {public:
 bool attached=false; int attaches=0;
 void InitializeCompanion(){assert(ready);if(!attached){attached=true;++attaches;}}
''' + method + '''
};
int main(){LocalDisplay d;assert(!d.attached);d.SetupUI();assert(d.attached);d.SetupUI();assert(d.attaches==1);}
''')
    binary=tmp_path/'lifecycle'
    subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror',str(src),'-o',str(binary)],check=True)
    subprocess.run([str(binary)],check=True)

"""Compile product policy and production handler on the host, without ESP hardware."""
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def compile_run(tmp_path, source):
    src = tmp_path / 'wake.cc'
    src.write_text(source)
    binary = tmp_path / 'wake'
    subprocess.run(['g++', '-std=c++17', '-Wall', '-Wextra', '-Werror',
                    '-I', str(ROOT / 'firmware/main'), str(src), '-o', str(binary)], check=True)
    subprocess.run([str(binary)], check=True)


def test_wake_policy_requires_every_idle_guard(tmp_path):
    compile_run(tmp_path, r'''
#include "local_terminal/wake_policy.h"
#include <cassert>
int main() {
 LocalWakeContext c{true,true,true,true,true,true,true,true};
 assert(CanArmLocalWake(c));
 bool LocalWakeContext::* fields[] = {&LocalWakeContext::enabled, &LocalWakeContext::network_ready,
 &LocalWakeContext::configured, &LocalWakeContext::idle, &LocalWakeContext::turn_ready,
 &LocalWakeContext::menu_closed, &LocalWakeContext::playback_idle, &LocalWakeContext::error_free};
 for(auto field:fields) {c.*field=false;assert(!CanArmLocalWake(c));c.*field=true;}
}
''')


def method(text, signature):
    start = text.index(signature)
    brace = text.index('{', start)
    depth, end = 1, brace + 1
    while depth:
        depth += (text[end] == '{') - (text[end] == '}')
        end += 1
    return text[start:end]


def test_actual_local_handler_never_uses_vendor_wake_upload(tmp_path):
    text = (ROOT / 'firmware/main/application.cc').read_text()
    handler = method(text, 'void Application::HandleWakeWordDetectedEvent()')
    compile_run(tmp_path, r'''
#define CONFIG_LOCAL_VOICE_TERMINAL 1
#include <cassert>
class Application {public:
 bool allowed=false; int starts=0;
 bool CanUseLocalWake() {return allowed;}
 void HandleStartListeningEvent() {++starts;}
 void HandleWakeWordDetectedEvent();
};
''' + handler + r'''
int main(){Application a;a.HandleWakeWordDetectedEvent();assert(a.starts==0);
 a.allowed=true;a.HandleWakeWordDetectedEvent();assert(a.starts==1);}
''')


def test_failed_wake_model_preserves_manual_audio_and_latches_failure(tmp_path):
    text = (ROOT / 'firmware/main/audio/engines/lite_audio_engine.cc').read_text()
    initialize = method(text, 'bool LiteAudioEngine::Initialize(')
    restore = method(text, 'bool LiteAudioEngine::CreateWakeWordLocked()')
    compile_run(tmp_path, r'''
#define CONFIG_USE_ESP_WAKE_WORD 1
#define CONFIG_LOCAL_VOICE_TERMINAL 1
#define ESP_LOGI(...) ((void)0)
#define ESP_LOGE(...) ((void)0)
#define ESP_LOGW(...) ((void)0)
#define ESP_WN_PREFIX "wn"
#include <cassert>
#include <vector>
#include <mutex>
#include <memory>
#include <string>
struct AudioCodec{}; struct srmodel_list_t{};
inline const char* esp_srmodel_filter(srmodel_list_t*,const char*,void*){return "wn9s";}
class EspWakeWord {public:
 inline static int attempts=0;
 template<class F> void OnWakeWordDetected(F){}
 bool Initialize(AudioCodec*,srmodel_list_t*){++attempts;return false;}
};
class LiteAudioEngine {public:
 AudioCodec* codec_=nullptr;srmodel_list_t* models_list_=nullptr;int frame_samples_=0;
 std::vector<int> output_buffer_;bool should_have_wake_word_=false,wake_word_enabled_=false;
 bool wake_word_failed_=false;std::mutex wake_word_mutex_;std::unique_ptr<EspWakeWord> wake_word_;
 void (*wake_word_detected_callback_)(const std::string&)=nullptr;
 bool Initialize(AudioCodec*,int,srmodel_list_t*);
 bool CreateWakeWordLocked();
};
''' + initialize + '\n' + restore + r'''
int main(){LiteAudioEngine e;AudioCodec c;srmodel_list_t m;
 assert(e.Initialize(&c,60,&m)); assert(e.frame_samples_==960);
 assert(!e.wake_word_ && EspWakeWord::attempts==0);
 assert(!e.CreateWakeWordLocked());
 assert(!e.CreateWakeWordLocked());assert(EspWakeWord::attempts==1);}
''')


def test_cpu_percent_handles_wrap_and_zero_interval(tmp_path):
    compile_run(tmp_path, r'''
#include "local_terminal/performance_sample.h"
#include <cassert>
int main(){
 assert(RuntimeShare(25,100)==25);
 assert(RuntimeShare(1,0)==0);
 assert(RuntimeShare(200,100)==100);
 assert(RuntimeShare(0xffffffffU,0xffffffffU)==100);
 assert(RuntimeDelta(20,0xfffffff0U)==36);
}
''')


def test_capture_boundary_rejects_inflight_idle_and_previous_turn_frames(tmp_path):
    compile_run(tmp_path, r'''
#include "local_terminal/capture_boundary.h"
#include <cassert>
int main(){
 CaptureBoundary b;
 auto idle=b.BeginRead();
 {auto change=b.Transition();assert(change.owns_lock());}
 {auto frame=b.Accept(idle);assert(!frame.owns_lock());}
 auto capture=b.BeginRead();
 {auto frame=b.Accept(capture);assert(frame.owns_lock());}
 {auto stop=b.Transition();}
 {auto restart=b.Transition();}
 {auto old=b.Accept(capture);assert(!old.owns_lock());}
 auto fresh=b.BeginRead();{auto frame=b.Accept(fresh);assert(frame.owns_lock());}
}
''')

"""Compile actual runtime methods; inject failure at every integrity boundary."""
import subprocess

import pytest

from test_standalone_terminal import ROOT, method


PRELUDE = r'''
#include <cassert>
#include <atomic>
#include <cstdint>
#include <cstdlib>
#include <cstdio>
#include <functional>
#include <memory>
#include <string>
#include <vector>
struct Abort {};
std::vector<std::string> events;
int fail_at=0, checks=0;bool exit_on_abort=false;
#if CONFIG_LOCAL_HEAP_CHECKS
int esp_rom_printf(const char* format, unsigned stage, const char* label) {
 assert(std::string(format)=="PassportHeap stage=%u label=%s\n");
 events.push_back(std::to_string(stage)+":"+label);return 0;
}
bool heap_caps_check_integrity_all(bool print_errors) {
 assert(print_errors);return ++checks != fail_at;
}
[[noreturn]] void esp_system_abort(const char* reason) {
 assert(std::string(reason)=="Local heap integrity check failed");
 if(exit_on_abort){for(const auto& e:events)std::puts(e.c_str());std::fflush(stdout);std::_Exit(23);}
 throw Abort{};
}
#endif
#include "local_terminal/heap_checks.h"
void op(const char* s){events.emplace_back(s);}
namespace Lang::Strings {constexpr auto SERVER_ERROR="error",SERVER_NOT_CONNECTED="offline",
 CONNECTING="connecting",LISTENING="listening";}
enum class TurnPhase {Recording, Other};
struct Turn {TurnPhase phase(){return TurnPhase::Recording;}bool CanStart(){return true;}
 unsigned Start(bool){return 1;}};
enum {kDeviceStateListening,kDeviceStateConnecting,kListeningModeManualStop};
bool ValidLocalEndpoint(const std::string&){return true;}
enum class LocalKey{Missing};const char*LocalText(LocalKey,bool){return "missing";}
enum class PowerSaveLevel{PERFORMANCE};
struct Settings{explicit Settings(const char*){} std::string GetString(const char*){return std::string(32,'a');} bool GetBool(const char*,bool){return false;}};
struct Display{void ClearChatMessages(){op("clear");}void SetStatus(const char*){op("status");}
 void SetEmotion(const char*){op("emotion");}};
struct Board{static Board& GetInstance(){static Board b;return b;}
 Display* GetDisplay(){static Display d;return &d;}void SetPowerSaveLevel(PowerSaveLevel) {}};
struct Audio{bool IsPlaybackIdle(){return true;}void EnableWakeWordDetection(bool){op("disable");}
 void ReleaseWakeWordResources(){op("release");}void ResetCapture(){op("reset");}
 void EnableVoiceProcessing(bool){op("enable");}};
struct Protocol{bool IsAudioChannelOpened(){return true;}void SetRequestId(unsigned){}
 bool SupportsEndpointing(){return false;}void SendStartListening(int){op("send");}
 void SetTraceBoot(unsigned){} void Start(){}};
using WebsocketProtocol=Protocol;
long esp_timer_get_time(){return 1;}
constexpr int pdPASS=1;
int xTaskCreate(void(*)(void*),const char*,int,void*,int,void*){return pdPASS;}
class Application{public:
 Turn turn_;Audio audio_service_;std::shared_ptr<Protocol>protocol_=std::make_shared<Protocol>();
 std::atomic<bool>connecting_worker_=false;bool menu_active_=false,network_ready_=true;
 bool automatic_stop_=false,endpoint_requested_=false,first_audio_=false;
 unsigned request_id_=0,connection_=0,armed_wake_token_=0,trace_boot_=0;long turn_started_=0,wake_detected_=0;
 struct ConnectJob{Application*app;std::shared_ptr<Protocol>p;unsigned connection,token;};
 static void ConnectTask(void*){}void ConfigureProtocol(unsigned){}void NotifyInteraction(){}
 void DismissAlert(){}void CancelTurn(){}void Trace(const char*,long=0){}
 void Fail(const char*){assert(false);}bool SetDeviceState(int){return true;}
 void StartCapture();void StartAudio();};
'''


def compile_run(tmp_path, code, enabled):
    # Disabled build deliberately has no SDK declarations/definitions at all.
    for name in ('sdkconfig.h', 'esp_rom_sys.h', 'esp_heap_caps.h', 'esp_system.h'):
        (tmp_path / name).write_text('#pragma once\n')
    source = tmp_path / 'heap.cc'
    source.write_text(PRELUDE + code)
    binary = tmp_path / 'heap'
    subprocess.run([
        'g++', '-std=c++23', '-Wall', '-Wextra', '-Werror', '-pthread',
        f'-DCONFIG_LOCAL_HEAP_CHECKS={int(enabled)}', '-DCONFIG_LOCAL_STANDALONE=1',
        '-DCONFIG_IDF_TARGET_ESP32C3=1', '-DCONFIG_LOCAL_USB_TRANSPORT=0',
        '-I', str(tmp_path), '-I', str(ROOT / 'firmware/main'),
        str(source), '-o', str(binary),
    ], check=True)
    subprocess.run([str(binary)], check=True, timeout=10)
    return binary


CAPTURE = [
    '100:capture_before_disable', 'disable', '101:capture_after_disable',
    '102:capture_before_release', 'release', '103:capture_after_release',
    '104:capture_before_reset', 'reset', '105:capture_after_reset',
]
AUDIO = [
    '200:audio_before_reset', 'reset', '201:audio_after_reset',
    '202:audio_before_send', 'send', '203:audio_after_send',
    '204:audio_before_enable', 'enable', '205:audio_after_enable',
    '206:audio_before_clear', 'clear', '207:audio_after_clear',
    '208:audio_before_status', 'status', '209:audio_after_status',
    '210:audio_before_emotion', 'emotion', '211:audio_after_emotion',
]


@pytest.mark.parametrize('which, expected', [('capture', CAPTURE), ('audio', AUDIO)])
@pytest.mark.parametrize('enabled', [True, False])
def test_actual_runtime_boundaries_stop_before_next_operation(tmp_path, which, expected, enabled):
    text = (ROOT / 'firmware/main/local_terminal/runtime.cc').read_text()
    if which == 'capture':
        methods = method(text, 'void Application::StartCapture()')
        # Isolate StartCapture boundaries from StartAudio, tested separately.
        methods += '\nvoid Application::StartAudio() {}\n'
        call = 'a.StartCapture();'
    else:
        methods = method(text, 'void Application::StartAudio()')
        call = 'a.StartAudio();'
    visible = expected if enabled else [item for item in expected if ':' not in item]
    literal = ','.join('"' + item + '"' for item in visible)
    compile_run(tmp_path, methods + r'''
int main(){
 const std::vector<std::string> expected={''' + literal + r'''};
 Application a;
 ''' + call + r'''
 assert(events==expected);
#if CONFIG_LOCAL_HEAP_CHECKS
 const int count=checks;assert(count>0);
 // Corruption at any boundary must abort before the next SDK/UI operation.
 for(int failure=1;failure<=count;++failure){
  events.clear();checks=0;fail_at=failure;bool aborted=false;
  try {''' + call + r'''}catch(const Abort&){aborted=true;}
  assert(aborted&&checks==failure);
  assert(events==std::vector<std::string>(expected.begin(),expected.begin()+events.size()));
  assert(events.back().find(':')!=std::string::npos);
 }
#else
 assert(checks==0);
#endif
}
''', enabled)


MODEL = [
    '300:model_before_init', 'model_init', '301:model_after_init',
    '302:wakenet_before_create', 'create', '303:wakenet_after_create',
    '304:wakenet_before_destroy', 'destroy', '305:wakenet_after_destroy',
    '306:model_before_deinit', 'model_deinit', '307:model_after_deinit',
]


@pytest.mark.parametrize('enabled', [True, False])
def test_actual_wakenet_lifecycle_boundaries(tmp_path, enabled):
    text = (ROOT / 'firmware/main/audio/wake_words/esp_wake_word.cc').read_text()
    methods = method(text, 'bool EspWakeWord::Initialize(')
    methods += method(text, 'EspWakeWord::~EspWakeWord()')
    visible = MODEL if enabled else [item for item in MODEL if ':' not in item]
    literal = ','.join('"' + item + '"' for item in visible)
    binary = compile_run(tmp_path, r'''
#define TAG "host"
#define ESP_LOGE(...) ((void)0)
#define ESP_LOGI(...) ignore_log(__VA_ARGS__)
template<class... T> void ignore_log(T...) {}
#define ESP_WN_PREFIX "wn"
#define DET_MODE_95 95
using AudioCodec=Audio;
struct srmodel_list_t{int num=1;};
struct model_iface_data_t{};
srmodel_list_t* esp_srmodel_init(const char*){op("model_init");static srmodel_list_t m;return &m;}
void esp_srmodel_deinit(srmodel_list_t*){op("model_deinit");}
char* esp_srmodel_filter(srmodel_list_t*,const char*,void*){static char name[]="fixed";return name;}
struct esp_wn_iface_t{
 model_iface_data_t* create(const char*,int){op("create");static model_iface_data_t d;return &d;}
 void destroy(model_iface_data_t*){op("destroy");}
 int get_samp_rate(model_iface_data_t*){return 16000;}
 int get_samp_chunksize(model_iface_data_t*){return 160;}
};
void* esp_wn_handle_from_name(const char*){static esp_wn_iface_t iface;return &iface;}
class EspWakeWord{public:
 AudioCodec*codec_=nullptr;srmodel_list_t*wakenet_model_=nullptr;bool owns_models_=false;
 esp_wn_iface_t*wakenet_iface_=nullptr;model_iface_data_t*wakenet_data_=nullptr;
 bool Initialize(AudioCodec*,srmodel_list_t*);~EspWakeWord();};
''' + methods + r'''
int main(int argc,char**argv){
 if(argc==2){fail_at=std::atoi(argv[1]);exit_on_abort=true;}
 auto* w=new EspWakeWord;Audio codec;assert(w->Initialize(&codec,nullptr));delete w;
 const std::vector<std::string>expected={''' + literal + r'''};
 assert(events==expected);
}
''', enabled)
    if enabled:
        for failure in range(1, 9):
            result = subprocess.run([str(binary), str(failure)], text=True, capture_output=True, timeout=10)
            assert result.returncode == 23
            observed = result.stdout.splitlines()
            assert observed == MODEL[:len(observed)]
            assert observed[-1] == [item for item in MODEL if ':' in item][failure - 1]


@pytest.mark.parametrize('settings, accepted', [
    ({}, True),  # Kconfig default off: no diagnostic SDK headers or symbols needed.
    ({'CONFIG_LOCAL_HEAP_CHECKS': 1, 'CONFIG_LOCAL_STANDALONE': 0,
      'CONFIG_IDF_TARGET_ESP32C3': 1}, False),
    ({'CONFIG_LOCAL_HEAP_CHECKS': 1, 'CONFIG_LOCAL_STANDALONE': 1,
      'CONFIG_IDF_TARGET_ESP32C3': 0}, False),
    ({'CONFIG_LOCAL_HEAP_CHECKS': 1, 'CONFIG_LOCAL_STANDALONE': 1,
      'CONFIG_IDF_TARGET_ESP32C3': 1, 'CONFIG_LOCAL_USB_TRANSPORT': 1}, False),
])
def test_disabled_helper_needs_no_sdk_and_enabled_helper_rejects_unsupported_builds(
    tmp_path, settings, accepted
):
    (tmp_path / 'sdkconfig.h').write_text('#pragma once\n')
    source = tmp_path / 'gate.cc'
    source.write_text('#include "local_terminal/heap_checks.h"\n'
                      'int main(){LocalHeapChecks::Check(LocalHeapChecks::Stage::CaptureBeforeDisable);}\n')
    result = subprocess.run([
        'g++', '-std=c++23', '-Wall', '-Wextra', '-Werror',
        *[f'-D{key}={value}' for key, value in settings.items()],
        '-I', str(tmp_path), '-I', str(ROOT / 'firmware/main'),
        str(source), '-o', str(tmp_path / 'gate'),
    ], capture_output=True, text=True)
    if accepted:
        assert result.returncode == 0, result.stderr
        subprocess.run([str(tmp_path / 'gate')], check=True)
    else:
        assert result.returncode != 0
        assert 'Local heap checks require the ESP32-C3 standalone Wi-Fi application' in result.stderr

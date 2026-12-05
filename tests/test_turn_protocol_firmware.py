from test_standalone_terminal import compile_run


def test_turn_audio_framing_and_cancel_ack_lifecycle(tmp_path):
    compile_run(tmp_path,r'''
#include "local_terminal/turn_protocol.h"
#include "local_terminal/turn_controller.h"
#include <cassert>
#include <vector>
int main(){
 std::vector<uint8_t> raw={1,2,3},wire;
 assert(TurnAudio::Encode(0x12345678,raw,wire));
 assert(wire==std::vector<uint8_t>({'P','A','T','1',0x12,0x34,0x56,0x78,1,2,3}));
 uint32_t id=0;size_t offset=0;
 assert(TurnAudio::Decode(wire.data(),wire.size(),id,offset)&&id==0x12345678&&offset==8);
 assert(!TurnAudio::Encode(0,raw,wire));
 auto bad=wire;bad[0]='X';assert(!TurnAudio::Decode(bad.data(),bad.size(),id,offset));
 assert(!TurnAudio::Decode(wire.data(),8,id,offset));
 TurnController t;t.Start(true);t.Submit();t.Commit();t.BeginReply();
 assert(t.RequestCancel()&&!t.CanPlay()&&!t.CanStart());
 assert(!t.EndReply());assert(!t.RequestCancel());
 assert(t.CancelAcknowledged()&&t.CanStart());assert(!t.CancelAcknowledged());
 t.Start(false);assert(!t.RequestCancel());t.Cancel();assert(t.CanStart());
}
''')


def test_wake_migration_unknown_charging_and_idle_policy(tmp_path):
    compile_run(tmp_path,r'''
#include "local_terminal/power_policy.h"
#include <cassert>
int main(){
 assert(ReadWakeMode(-1,false)==WakeMode::Off);
 assert(ReadWakeMode(-1,true)==WakeMode::Always);
 assert(ReadWakeMode(99,true)==WakeMode::Off);
 assert(WakeAllowed(WakeMode::Always,false,false));
 assert(!WakeAllowed(WakeMode::Charging,false,true));
 assert(!WakeAllowed(WakeMode::Charging,true,false));
 assert(WakeAllowed(WakeMode::Charging,true,true));
 assert(!WakeAllowed(WakeMode::Off,true,true));
 assert(NextWakeMode(WakeMode::Always,false)==WakeMode::Off);
 assert(NextWakeMode(WakeMode::Always,true)==WakeMode::Charging);
 assert(!ShouldDim(0,999999,true));assert(!ShouldDim(30,30000,false));
 assert(!ShouldDim(30,29999,true));assert(ShouldDim(30,30000,true));
 assert(NextScreenTimeout(0)==30&&NextScreenTimeout(120)==0);
}
''')


def test_production_correlated_cancel_requires_ack_and_rejects_stale_ids(tmp_path):
    from test_standalone_terminal import ROOT, method
    source=(ROOT/'firmware/main/local_terminal/runtime.cc').read_text()
    methods='\n'.join(method(source,name) for name in (
        'bool Application::MatchesReply(', 'void Application::CancelCurrentTurn()',
        'void Application::HandleCancelAcknowledged()'))
    compile_run(tmp_path, r'''
#include "local_terminal/turn_controller.h"
#include <cassert>
#include <string>
#include <atomic>
#include <memory>
namespace Lang {namespace Strings {constexpr const char* SERVER_ERROR="error",*STANDBY="ready";}}
enum class LocalKey {Cancelling};const char* LocalText(LocalKey,bool){return "cancel";}
struct Settings {Settings(const char*){}bool GetBool(const char*,bool d){return d;}};
struct Display {void SetStatus(const char*){}};
enum class PowerSaveLevel {LOW_POWER};enum {kDeviceStateIdle};enum {kAbortReasonNone};
struct Board {Display d;static Board& GetInstance(){static Board b;return b;}
 Display* GetDisplay(){return &d;}void SetPowerSaveLevel(PowerSaveLevel){}};
long esp_timer_get_time(){return 100;}
struct Audio {int reset=0;void EnableWakeWordDetection(bool){}void EnableVoiceProcessing(bool){}
 void ResetCapture(){++reset;}void ResetDecoder(){++reset;}};
struct Protocol {bool ids=true;int aborts=0;bool SupportsTurnIds(){return ids;}
 bool IsAudioChannelOpened(){return true;}void SendAbortSpeaking(int){++aborts;}};
class Application {public:
 void TraceFault(const char*){}
 TurnController turn_;std::shared_ptr<Protocol> protocol_=std::make_shared<Protocol>();
 uint64_t connection_=3;uint32_t request_id_=7;int failed=0,hard=0;
 std::atomic<uint32_t> armed_wake_token_{1};Audio audio_service_;long turn_started_=0;
 void Fail(const char*){++failed;}void Trace(const char*){}void NotifyInteraction(){}
 void SetDeviceState(int){}void CancelTurn(){++hard;turn_.Cancel();}
 bool MatchesReply(uint64_t,uint32_t);void CancelCurrentTurn();void HandleCancelAcknowledged();
};
''' + methods + r'''
int main(){Application a;a.turn_.Start(true);a.turn_.Submit();a.turn_.Commit();
 a.CancelCurrentTurn();assert(a.turn_.phase()==TurnPhase::Cancelling);
 assert(a.protocol_->aborts==1 && a.hard==0 && a.audio_service_.reset==2);
 assert(!a.turn_.EndReply()); // Natural stop cannot acknowledge a cancellation.
 a.CancelCurrentTurn();assert(a.protocol_->aborts==1);
 assert(!a.MatchesReply(2,7)&&!a.MatchesReply(3,6));assert(a.failed==0);
 assert(!a.MatchesReply(3,8)&&a.failed==1);
 assert(!a.MatchesReply(3,0)&&a.failed==2);
 assert(a.MatchesReply(3,7));a.HandleCancelAcknowledged();assert(a.turn_.CanStart());
 assert(a.protocol_->aborts==1 && a.connection_==3);
 a.protocol_->ids=false;a.turn_.Start(true);a.CancelCurrentTurn();assert(a.hard==1);
}
''')


def test_shared_protocol_keeps_legacy_controls_untagged(tmp_path):
    from test_standalone_terminal import ROOT, method
    source=(ROOT/'firmware/main/protocols/protocol.cc').read_text()
    methods='\n'.join(method(source,name) for name in (
        'std::string Protocol::TurnFields()', 'void Protocol::SendStartListening(',
        'void Protocol::SendStopListening()', 'void Protocol::SendAbortSpeaking('))
    compile_run(tmp_path, r'''
#include <cassert>
#include <string>
#include <cstdint>
enum ListeningMode {kListeningModeManualStop,kListeningModeRealtime,kListeningModeAutoStop};
enum AbortReason {kAbortReasonNone,kAbortReasonWakeWordDetected};
class Protocol {public:
 bool ids=false;uint32_t request_id_=7;std::string session_id_="session",message;
 bool SupportsTurnIds() const{return ids;}std::string TurnFields() const;
 void SendText(const std::string&s){message=s;}
 void SendStartListening(ListeningMode);void SendStopListening();void SendAbortSpeaking(AbortReason);
};
''' + methods + r'''
int main(){Protocol p;p.SendStartListening(kListeningModeManualStop);
 assert(p.message=="{\"session_id\":\"session\",\"type\":\"listen\",\"state\":\"start\",\"mode\":\"manual\"}");
 p.SendStopListening();assert(p.message.find("request_id")==std::string::npos);
 p.SendAbortSpeaking(kAbortReasonNone);assert(p.message.find("request_id")==std::string::npos);
 p.ids=true;p.SendStopListening();assert(p.message.find("\"request_id\":7")!=std::string::npos);
 p.SendAbortSpeaking(kAbortReasonNone);assert(p.message.find("\"request_id\":7")!=std::string::npos);
}
''')


def test_backlight_fast_restore_cancels_pending_fade_before_first_tick(tmp_path):
    from test_standalone_terminal import ROOT, method
    source=(ROOT/'firmware/main/boards/common/backlight.cc').read_text()
    implementation=method(source,'void Backlight::SetBrightness(')
    timer=method(source,'void Backlight::OnTransitionTimer()')
    compile_run(tmp_path,r'''
#include <cstdint>
#include <cassert>
#include <mutex>
#define ESP_LOGI(...)
#define TAG "backlight"
int esp_timer_start_periodic(void*,int){return 0;}int esp_timer_stop(void*){return 0;}
struct Settings {Settings(const char*,bool){}void SetInt(const char*,int){}};
class Backlight {public:
 uint8_t brightness_=75,target_brightness_=75,step_=1;void* transition_timer_=(void*)1;
 std::mutex transition_mutex_;
 void SetBrightness(uint8_t,bool=false);void OnTransitionTimer();void SetBrightnessImpl(uint8_t){}
};
''' + implementation+timer+r'''
int main(){Backlight b;b.SetBrightness(0);assert(b.target_brightness_==0);
 b.SetBrightness(75); // No timer tick yet: cancel the pending fade anyway.
 for(int n=0;n<100;n++)b.OnTransitionTimer();
 assert(b.brightness_==75&&b.target_brightness_==75);
 b.SetBrightness(0);b.OnTransitionTimer();assert(b.brightness_==74);
 b.SetBrightness(75);b.OnTransitionTimer();assert(b.brightness_==75);}
''')


def test_automatic_stop_commits_before_queued_reply_and_discards_encoder_tail(tmp_path):
    from test_standalone_terminal import ROOT, method
    source=(ROOT/'firmware/main/local_terminal/runtime.cc').read_text()
    implementation=method(source,'void Application::HandleAutomaticStop()')
    compile_run(tmp_path,r'''
#include "local_terminal/turn_controller.h"
#include <cassert>
#include <cstdint>
struct Settings {Settings(const char*){}bool GetBool(const char*,bool d){return d;}};
enum class LocalKey {Thinking};const char* LocalText(LocalKey,bool){return "thinking";}
struct Display {void SetStatus(const char*){}};
struct Board {Display d;static Board& GetInstance(){static Board b;return b;}Display* GetDisplay(){return &d;}};
long esp_timer_get_time(){return 1;}enum {kDeviceStateIdle};
struct Audio {int resets=0;void EnableVoiceProcessing(bool){}void ResetCapture(){++resets;}};
class Application {public:
 void TraceFault(const char*){}
 bool endpoint_requested_=true,automatic_stop_=false;long turn_started_=0;
 TurnController turn_;Audio audio_service_;void Trace(const char*){}void SetDeviceState(int){}
 void HandleAutomaticStop();
};
''' + implementation+r'''
int main(){Application a;a.turn_.Start(true);a.HandleAutomaticStop();
 assert(a.turn_.phase()==TurnPhase::Pending&&a.automatic_stop_&&a.audio_service_.resets==1);
 assert(a.turn_.BeginReply()); // Queued TTS start must be accepted immediately.
 a.HandleAutomaticStop();assert(a.audio_service_.resets==1&&a.turn_.CanPlay());
 Application b;b.turn_.Start(true);b.turn_.Submit(); // Manual stop racing an automatic ack.
 b.HandleAutomaticStop();assert(b.turn_.phase()==TurnPhase::Pending&&b.audio_service_.resets==1);
 Application c;c.endpoint_requested_=false;c.turn_.Start(true);c.HandleAutomaticStop();
 assert(c.turn_.phase()==TurnPhase::Recording&&c.audio_service_.resets==0);}
''')

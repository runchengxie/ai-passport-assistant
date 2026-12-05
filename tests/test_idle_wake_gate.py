from test_standalone_terminal import compile_run,method,ROOT


def test_wake_waits_for_worker_release_without_replacing_pending_token(tmp_path):
    source=(ROOT/'firmware/main/local_terminal/runtime.cc').read_text()
    update=method(source,'void Application::UpdateWake()')
    compile_run(tmp_path,r'''
#include <atomic>
#include <cstdint>
#include <cassert>
struct Audio {bool ready=false,running=false,processing=false;int requests=0,loads=0;
 bool IsWakeWordRunning(){return running;}bool IsAudioProcessorRunning(){return processing;}
 bool PrepareWakeResources(){++requests;return ready;}
 void EnableWakeWordDetection(bool n){running=n;if(n)++loads;}void ReleaseWakeWordResources(){}};
class Application {public:
 Audio audio_service_;bool eligible=true;uint32_t next_wake_token_=0;
 std::atomic<uint32_t> armed_wake_token_{0};bool CanUseLocalWake(){return eligible;}
 void UpdateWake();
};
''' + update+r'''
int main(){Application a;a.UpdateWake();assert(a.audio_service_.requests==1);
 assert(a.audio_service_.loads==0&&a.armed_wake_token_==0);
 a.audio_service_.ready=true;a.UpdateWake();assert(a.audio_service_.loads==1&&a.armed_wake_token_!=0);
 auto token=a.armed_wake_token_.load();a.audio_service_.running=false;a.UpdateWake();
 assert(a.armed_wake_token_==token&&a.audio_service_.loads==1); // Wake callback pending.
 a.eligible=false;a.UpdateWake();assert(a.armed_wake_token_==0);
}
''')

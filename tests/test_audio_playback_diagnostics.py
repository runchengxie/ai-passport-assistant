from test_standalone_terminal import ROOT, compile_run, method


def test_production_output_observation_tracks_calls_and_resets_per_reply(tmp_path):
    body = method((ROOT/'firmware/main/audio/audio_service.cc').read_text(),
                  'void AudioService::ObserveOutputWrite(')
    compile_run(tmp_path, r'''
#include <cassert>
#include <cstddef>
#include <cstdint>
#define CONFIG_LOCAL_PERFORMANCE_MONITOR 1
int logs=0;
template<class... T> void CaptureLog(T...){++logs;}
#define ESP_LOGI(...) CaptureLog(__VA_ARGS__)
class AudioService{public:
 bool output_observation_started_=false,output_observation_logged_=false;
 uint32_t output_observation_id_=0,output_observation_frames_=0;
 uint64_t output_observation_samples_=0;
 int64_t output_observation_completed_=0,output_observation_last_log_=0;
 int64_t output_observation_max_write_=0,output_observation_max_gap_=0;
 void ObserveOutputWrite(uint32_t,size_t,int64_t,int64_t);
};
''' + body + r'''
int main(){AudioService a;
 a.ObserveOutputWrite(7,960,1000000,1060000);
 assert(logs==0&&a.output_observation_max_gap_==0&&a.output_observation_max_write_==60000);
 a.ObserveOutputWrite(7,960,1260001,1320001);
 assert(logs==1&&a.output_observation_max_gap_==200001&&a.output_observation_samples_==1920);
 a.ObserveOutputWrite(7,960,1520002,1720002);assert(logs==1); // slow logs rate limited
 a.ObserveOutputWrite(8,480,9000000,9030000);
 assert(a.output_observation_frames_==1&&a.output_observation_samples_==480);
 assert(a.output_observation_max_gap_==0&&a.output_observation_max_write_==30000);
 for(int i=1;i<64;++i){auto begin=9030000LL+(i-1)*60000;a.ObserveOutputWrite(8,960,begin,begin+60000);}
 assert(logs==2&&a.output_observation_frames_==64);
}
''')


def test_production_decode_rejection_logs_numeric_snapshot_and_rate_limits(tmp_path):
    body = method((ROOT/'firmware/main/audio/audio_service.cc').read_text(),
                  'bool AudioService::PushPacketToDecodeQueue(')
    compile_run(tmp_path, r'''
#include <atomic>
#include <cassert>
#include <condition_variable>
#include <cstdint>
#include <deque>
#include <memory>
#include <mutex>
#include <vector>
#define MAX_DECODE_PACKETS_IN_QUEUE 2
int64_t now=100;
int64_t esp_timer_get_time(){return now;}
std::vector<unsigned> snapshot;int logs=0;
template<class... T> void CaptureLog(const char*,const char*,T... values){
 snapshot={static_cast<unsigned>(values)...};++logs;
}
#define ESP_LOGW(...) CaptureLog(__VA_ARGS__)
struct AudioStreamPacket{};
class AudioService{public:
 std::mutex audio_queue_mutex_;std::condition_variable audio_queue_cv_;
 std::deque<std::unique_ptr<AudioStreamPacket>> audio_decode_queue_;
 std::deque<int> audio_playback_queue_;
 uint32_t playback_generation_=1;
 std::atomic<bool>service_stopped_=false;
 bool encode_in_flight_=false,decode_in_flight_=true,output_in_flight_=true;
 bool playback_drained_notified_=true;
 int64_t last_decode_full_log_time_=0;
 bool PushPacketToDecodeQueue(std::unique_ptr<AudioStreamPacket>,bool);
};
''' + body + r'''
int main(){AudioService a;
 a.audio_decode_queue_.push_back(std::make_unique<AudioStreamPacket>());
 a.audio_decode_queue_.push_back(std::make_unique<AudioStreamPacket>());
 a.audio_playback_queue_.push_back(1);
 assert(!a.PushPacketToDecodeQueue(std::make_unique<AudioStreamPacket>(),false));
 assert(logs==1&&(snapshot==std::vector<unsigned>{2,2,1,0,1,1}));
 now+=999999;
 assert(!a.PushPacketToDecodeQueue(std::make_unique<AudioStreamPacket>(),false)&&logs==1);
 ++now;
 assert(!a.PushPacketToDecodeQueue(std::make_unique<AudioStreamPacket>(),false)&&logs==2);
 a.audio_decode_queue_.pop_front();
 assert(a.PushPacketToDecodeQueue(std::make_unique<AudioStreamPacket>(),false));
 assert(a.audio_decode_queue_.size()==2&&!a.playback_drained_notified_&&logs==2);
}
''')

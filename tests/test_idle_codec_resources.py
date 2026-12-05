from test_standalone_terminal import ROOT, compile_run as compile_cpp, method


def compile_run(tmp_path, code):
    compile_cpp(tmp_path, r"""
#define CONFIG_LOCAL_PERFORMANCE_MONITOR 1
#define TAG "test"
#define ESP_LOGI(...) log_values(__VA_ARGS__)
#define MALLOC_CAP_INTERNAL 1
#define MALLOC_CAP_8BIT 2
unsigned heap_caps_get_free_size(unsigned){return 10000;}
unsigned heap_caps_get_largest_free_block(unsigned){return 8000;}
template<class... T> void log_values(T...) {}
""" + code)



def test_production_wake_resource_gate_is_nonblocking_and_worker_releases(tmp_path):
    text = (ROOT/'firmware/main/audio/audio_service.cc').read_text()
    gate = method(text, 'bool AudioService::PrepareWakeResources()')
    eligible = method(text, 'bool AudioService::CanReleaseCodecResourcesLocked() const')
    release = method(text, 'void AudioService::ReleaseCodecResources()')
    compile_run(tmp_path, r'''
#include <cassert>
#include <mutex>
#include <condition_variable>
#include <deque>
#define CONFIG_LOCAL_STANDALONE 1
#define ESP_LOGI(...) log_values(__VA_ARGS__)
int enc_closed=0,dec_closed=0;
void esp_opus_enc_close(void*){++enc_closed;}
void esp_opus_dec_close(void*){++dec_closed;}
class AudioService {public:
 std::mutex audio_queue_mutex_,decoder_mutex_;std::condition_variable audio_queue_cv_;
 std::deque<int> audio_encode_queue_,audio_decode_queue_;
 bool encode_in_flight_=false,decode_in_flight_=false;
 bool codec_release_requested_=false,codec_resources_released_=false,codec_resources_releasing_=false;
 void* opus_encoder_=this;void* opus_decoder_=this;
 bool PrepareWakeResources();bool CanReleaseCodecResourcesLocked() const;
 void ReleaseCodecResources();
};
''' + gate + eligible + release + r'''
int main(){AudioService a;
 a.encode_in_flight_=true;assert(!a.PrepareWakeResources());
 assert(a.codec_release_requested_&&!a.CanReleaseCodecResourcesLocked());
 a.encode_in_flight_=false;a.audio_decode_queue_.push_back(1);
 assert(!a.CanReleaseCodecResourcesLocked());a.audio_decode_queue_.clear();
 assert(a.CanReleaseCodecResourcesLocked());
 a.codec_resources_releasing_=true;assert(!a.PrepareWakeResources());
 assert(!a.CanReleaseCodecResourcesLocked());a.ReleaseCodecResources();
 assert(!a.PrepareWakeResources()); // SDK closes alone do not acknowledge completion
 a.codec_resources_released_=true;a.codec_resources_releasing_=false;a.codec_release_requested_=false;
 assert(enc_closed==1&&dec_closed==1&&a.PrepareWakeResources());
 assert(!a.codec_release_requested_&&!a.opus_encoder_&&!a.opus_decoder_);
 a.ReleaseCodecResources();assert(enc_closed==1&&dec_closed==1);
 a.audio_encode_queue_.push_back(1);assert(!a.PrepareWakeResources());
}
''')


def test_production_lazy_encoder_retries_failed_open_without_leaking(tmp_path):
    body = method((ROOT/'firmware/main/audio/audio_service.cc').read_text(),
                  'bool AudioService::EnsureEncoder()')
    compile_run(tmp_path, r'''
#include <cassert>
#include <cstdint>
#define ESP_LOGE(tag,fmt,value) ((void)(value))
#define AS_OPUS_ENC_CONFIG() {}
#define ESP_AUDIO_ERR_OK 0
struct esp_opus_enc_config_t {};
int opened=0,closed=0,frame_result=0;bool fail=true;
int esp_opus_enc_open(void*,unsigned,void**h){++opened;*h=(void*)1;return fail?-1:0;}
void esp_opus_enc_close(void*){++closed;}
int esp_opus_enc_get_frame_size(void*,int*i,int*o){*i=1920;*o=1275;return frame_result;}
class AudioService {public:void* opus_encoder_=nullptr;
 int encoder_frame_size_=0,encoder_outbuf_size_=0;bool EnsureEncoder();};
''' + body + r'''
int main(){AudioService a;assert(!a.EnsureEncoder()&&!a.opus_encoder_&&closed==1);
 fail=false;assert(a.EnsureEncoder()&&opened==2&&a.encoder_frame_size_==960);
 assert(a.EnsureEncoder()&&opened==2);esp_opus_enc_close(a.opus_encoder_);a.opus_encoder_=nullptr;
 frame_result=-1;assert(!a.EnsureEncoder()&&!a.opus_encoder_&&closed==3);
 frame_result=0;assert(a.EnsureEncoder()&&opened==4);}
''')


def test_production_decoder_reopens_same_format_after_release(tmp_path):
    body = method((ROOT/'firmware/main/audio/audio_service.cc').read_text(),
                  'void AudioService::SetDecodeSampleRate(')
    compile_run(tmp_path, r'''
#include <cassert>
#include <mutex>
#define ESP_LOGE(tag,fmt,value) ((void)(value))
#define ESP_LOGI(...) log_values(__VA_ARGS__)
#define OPUS_DEC_CFG(a,b) esp_opus_dec_cfg_t{}
#define RATE_CVT_CFG(a,b,c) esp_ae_rate_cvt_cfg_t{}
#define ESP_AUDIO_MONO 1
#define ESP_AUDIO_ERR_OK 0
struct esp_opus_dec_cfg_t{};struct esp_ae_rate_cvt_cfg_t{};
int opens=0,closes=0;bool fail=true;
int esp_opus_dec_open(void*,unsigned,void**p){++opens;*p=fail?nullptr:(void*)1;return fail?-1:0;}
void esp_opus_dec_close(void*){++closes;}
void esp_ae_rate_cvt_close(void*){}
int esp_ae_rate_cvt_open(void*,void**){return 0;}
struct Codec{int output_sample_rate(){return 16000;}};
struct Board{static Board& GetInstance(){static Board b;return b;} Codec* GetAudioCodec(){static Codec c;return &c;}};
class AudioService{public:std::mutex decoder_mutex_;void* opus_decoder_=nullptr;void* output_resampler_=nullptr;
 int decoder_sample_rate_=16000,decoder_duration_ms_=60,decoder_frame_size_=0;
 void SetDecodeSampleRate(int,int);};
''' + body + r'''
int main(){AudioService a;a.SetDecodeSampleRate(16000,60);assert(opens==1&&!a.opus_decoder_);
 fail=false;a.SetDecodeSampleRate(16000,60);assert(opens==2&&a.opus_decoder_&&a.decoder_frame_size_==960);
 a.SetDecodeSampleRate(16000,60);assert(opens==2);
 esp_opus_dec_close(a.opus_decoder_);a.opus_decoder_=nullptr;
 a.SetDecodeSampleRate(16000,60);assert(opens==3&&a.opus_decoder_);}
''')


def test_production_lite_buffer_release_and_disabled_feed(tmp_path):
    text = (ROOT/'firmware/main/audio/engines/lite_audio_engine.cc').read_text()
    enable = method(text, 'void LiteAudioEngine::EnableVoiceProcessing(')
    output = method(text, 'void LiteAudioEngine::OutputRawAudio(')
    compile_run(tmp_path, r'''
#include <cassert>
#include <atomic>
#include <functional>
#include <mutex>
#include <vector>
#include <cstdint>
#define CONFIG_LOCAL_STANDALONE 1
struct Codec{int input_channels(){return 1;}};
class LiteAudioEngine{public:std::mutex output_mutex_;std::atomic<bool>voice_processing_enabled_=false;
 int frame_samples_=960;std::vector<int16_t>output_buffer_;Codec codec;Codec*codec_=&codec;
 std::function<void(std::vector<int16_t>&&)>output_callback_=[](auto&&){};
 void EnableVoiceProcessing(bool);void OutputRawAudio(const std::vector<int16_t>&);};
''' + enable + output + r'''
int main(){LiteAudioEngine a;a.EnableVoiceProcessing(true);assert(a.output_buffer_.capacity()>=960);
 a.OutputRawAudio(std::vector<int16_t>(160));assert(a.output_buffer_.size()==160);
 a.EnableVoiceProcessing(false);assert(a.output_buffer_.capacity()==0);
 a.OutputRawAudio(std::vector<int16_t>(160));assert(a.output_buffer_.capacity()==0);
 a.EnableVoiceProcessing(true);a.OutputRawAudio(std::vector<int16_t>(160));assert(a.output_buffer_.size()==160);}
''')


def test_production_worker_release_predicate_does_not_spin_behind_playback(tmp_path):
    text = (ROOT/'firmware/main/audio/audio_service.cc').read_text()
    start = text.index('return service_stopped_.load() ||', text.index('void AudioService::OpusCodecTask()'))
    predicate = text[start:text.index(';', start)+1]
    compile_run(tmp_path, r'''
#include <cassert>
#include <atomic>
#include <deque>
#define MAX_PLAYBACK_TASKS_IN_QUEUE 2
class AudioService{public:std::atomic<bool>service_stopped_=false;
 bool codec_release_requested_=true,encode_in_flight_=false,decode_in_flight_=false;
 std::deque<int>audio_encode_queue_,audio_decode_queue_,audio_playback_queue_;
 bool CanReleaseCodecResourcesLocked()const{return audio_encode_queue_.empty()&&audio_decode_queue_.empty()&&!encode_in_flight_&&!decode_in_flight_;}
 bool Ready(){
''' + predicate + r'''
 }};
int main(){AudioService a;a.audio_decode_queue_.push_back(1);
 a.audio_playback_queue_.push_back(1);a.audio_playback_queue_.push_back(2);
 assert(!a.Ready());a.audio_playback_queue_.pop_front();assert(a.Ready());
 a.audio_decode_queue_.clear();assert(a.Ready());a.codec_release_requested_=false;
 assert(!a.Ready());a.audio_encode_queue_.push_back(1);assert(a.Ready());}
''')


def test_production_release_ack_handles_concurrent_enqueue_without_blocking_main(tmp_path):
    text = (ROOT/'firmware/main/audio/audio_service.cc').read_text()
    gate = method(text, 'bool AudioService::PrepareWakeResources()')
    eligible = method(text, 'bool AudioService::CanReleaseCodecResourcesLocked() const')
    release = method(text, 'void AudioService::ReleaseCodecResources()')
    worker_start = text.index('void AudioService::OpusCodecTask()')
    branch = method(text[worker_start:],
                    'if (codec_release_requested_ && CanReleaseCodecResourcesLocked())')
    compile_run(tmp_path, r'''
#include <cassert>
#include <chrono>
#include <condition_variable>
#include <deque>
#include <functional>
#include <mutex>
#include <thread>
#define CONFIG_LOCAL_STANDALONE 1
std::mutex close_mutex;
std::condition_variable close_cv;
bool close_entered=false,allow_close=false;
int enc_closed=0,dec_closed=0;
void esp_opus_enc_close(void*) {
 std::unique_lock<std::mutex> lock(close_mutex);
 close_entered=true;close_cv.notify_all();
 close_cv.wait(lock,[]{return allow_close;});
 ++enc_closed;
}
void esp_opus_dec_close(void*) {++dec_closed;}
class AudioService {public:
 std::mutex audio_queue_mutex_,decoder_mutex_;std::condition_variable audio_queue_cv_;
 std::deque<int> audio_encode_queue_,audio_decode_queue_;
 bool encode_in_flight_=false,decode_in_flight_=false;
 bool codec_release_requested_=false,codec_resources_released_=false,codec_resources_releasing_=false;
 void* opus_encoder_=this;void* opus_decoder_=this;
 struct {std::function<void()> on_send_queue_available;} callbacks_;
 bool PrepareWakeResources();bool CanReleaseCodecResourcesLocked() const;
 void ReleaseCodecResources();void WorkerReleaseStep();
};
''' + gate + eligible + release + r'''
void AudioService::WorkerReleaseStep() {
 // Run exactly one production worker branch, retaining its actual continue.
 for (int step=0;step<1;++step) {
  std::unique_lock<std::mutex> lock(audio_queue_mutex_);
''' + branch + r'''
 }
}
int main() {
 AudioService a;int callbacks=0;
 a.callbacks_.on_send_queue_available=[&]{
  // This locks the queue mutex: completion would deadlock if callback still owned it.
  assert(!a.PrepareWakeResources());++callbacks;
 };
 assert(!a.PrepareWakeResources());
 std::thread worker([&]{a.WorkerReleaseStep();});
 {
  std::unique_lock<std::mutex> lock(close_mutex);
  assert(close_cv.wait_for(lock,std::chrono::seconds(2),[]{return close_entered;}));
 }
 assert(!a.PrepareWakeResources());
 {
  // Close is still blocked. Enqueue must acquire this mutex immediately.
  std::lock_guard<std::mutex> lock(a.audio_queue_mutex_);
  assert(a.codec_resources_releasing_&&!a.codec_resources_released_);
  a.audio_encode_queue_.push_back(17);
 }
 assert(!a.PrepareWakeResources());
 {
  std::lock_guard<std::mutex> lock(close_mutex);allow_close=true;
 }
 close_cv.notify_all();worker.join();
 assert(enc_closed==1&&dec_closed==1&&callbacks==1);
 {
  std::lock_guard<std::mutex> lock(a.audio_queue_mutex_);
  assert(a.codec_resources_released_&&!a.codec_resources_releasing_);
  assert(a.audio_encode_queue_.front()==17);
 }
 assert(!a.PrepareWakeResources()); // acknowledgment cannot hide newly queued work
 {
  std::lock_guard<std::mutex> lock(a.audio_queue_mutex_);
  a.audio_encode_queue_.clear(); // cancellation drains pending work without new handles
 }
 assert(a.PrepareWakeResources());
}
''')

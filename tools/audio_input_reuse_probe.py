"""Compile the actual input task, read path and Lite Feed against deterministic host stubs.

Host allocation counts describe PCM scratch churn, not ESP heap fragmentation or timing.
"""
from pathlib import Path
import argparse
import json
import hashlib
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def method(path, signature):
    text = path.read_text()
    start = text.index(signature)
    brace = text.index('{', start)
    depth = 1
    end = brace + 1
    while depth:
        depth += (text[end] == '{') - (text[end] == '}')
        end += 1
    return text[start:end]


PREFIX = r'''
#include <vector>
#include <cstdint>
#include <mutex>
#include <atomic>
#include <chrono>
#include <cstdlib>
#include <cstdio>
#include <new>
#include <stdexcept>
#include <utility>
static size_t allocations=0, allocated_bytes=0, live=0, peak=0;
void* operator new(size_t n) { void* p=std::malloc(n+sizeof(size_t)); if(!p) throw std::bad_alloc(); *static_cast<size_t*>(p)=n; ++allocations; allocated_bytes+=n; live+=n; if(live>peak) peak=live; return static_cast<size_t*>(p)+1; }
void operator delete(void* p) noexcept { if(p) { auto base=static_cast<size_t*>(p)-1; live-=*base; std::free(base); } }
void operator delete(void* p,size_t) noexcept { ::operator delete(p); }
#define CONFIG_LOCAL_VOICE_TERMINAL 1
#ifndef CONFIG_LOCAL_STANDALONE
#define CONFIG_LOCAL_STANDALONE 1
#endif
#define CONFIG_USE_AUDIO_DEBUGGER 0
#define ESP_LOGW(...) ((void)0)
#define pdFALSE 0
#define portMAX_DELAY 0
#define pdMS_TO_TICKS(x) (x)
constexpr int AS_EVENT_AUDIO_TESTING_RUNNING=1, AS_EVENT_WAKE_WORD_RUNNING=2, AS_EVENT_AUDIO_PROCESSOR_RUNNING=4, AS_EVENT_AUDIO_INPUT_STOP_REQUEST=8;
constexpr int OPUS_FRAME_DURATION_MS=60,AUDIO_POWER_CHECK_INTERVAL_MS=1000,kAudioTaskTypeEncodeToTestingQueue=0;
using EventBits_t=int;
static int event_bits=0, step=0, cycles=100, frames=100, scenario=0, idle_checks=0;
static std::atomic<bool>* stop_atomic=nullptr;
static size_t idle_live=0;
EventBits_t xEventGroupGetBits(int) { return event_bits; }
void xEventGroupClearBits(int,int bits) {event_bits &= ~bits;}
EventBits_t xEventGroupWaitBits(int,int,int,int,int) {
    int phase=step++%(frames+1);
    if(step>cycles*(frames+1) || (scenario==9 && step==cycles*(frames+1))) {stop_atomic->store(true); event_bits=8; return 8;}
    if(phase==frames) {event_bits=8; return 8;}
    if(phase==0 && step>1) { ++idle_checks; if(live>idle_live) idle_live=live; }
    event_bits=scenario==3?1:(scenario==7?2:4);
    return event_bits;
}
void vTaskDelay(int) {}
void esp_timer_stop(int) {}
void esp_timer_start_periodic(int,int) {}
using esp_ae_sample_t=void*;
int esp_ae_rate_cvt_get_max_out_sample_num(void*,uint32_t n,uint32_t* out) {*out=n/3;return 0;}
int esp_ae_rate_cvt_process(void*,void* in,uint32_t,void* out,uint32_t* n) {auto* a=static_cast<int16_t*>(in);auto* b=static_cast<int16_t*>(out);for(uint32_t i=0;i<*n;i++)b[i]=a[i*3];return 0;}
struct Codec { bool enabled=false;int count=0; bool input_enabled(){return enabled;} void EnableInput(bool b){enabled=b;} int input_sample_rate(){return scenario==2?48000:16000;} int input_channels(){return scenario==4?2:1;} bool InputData(std::vector<int16_t>& data){++count;for(auto& x:data)x=static_cast<int16_t>(count);return !(scenario==5 && count%9==0);} };
struct Boundary {int generation=0;int BeginRead(){return generation++;}struct Guard {bool valid;bool owns_lock(){return valid;}}; Guard Accept(int g){return {!(scenario==6 && g%7==0)};} };
struct Wake {int fed=0;void Feed(const std::vector<int16_t>& d) {if(d.empty())throw std::runtime_error("empty wake input");++fed;}};
struct LiteAudioEngine {std::mutex wake_word_mutex_;bool wake_word_enabled_=true,voice_processing_enabled_=true;Wake wake;Wake* wake_word_=&wake;int fed=0;int last=0;void Feed(std::vector<int16_t>&&);void OutputRawAudio(const std::vector<int16_t>& d){if(d.empty()||d[0]<=last)throw std::runtime_error("stale PCM");for(auto x:d)if(x!=d[0])throw std::runtime_error("changed PCM");last=d[0];++fed;if(scenario==8)event_bits=0;} };
struct Engine {LiteAudioEngine lite;void Feed(std::vector<int16_t>&& d){if(scenario==1){std::vector<int16_t> owned=std::move(d);lite.Feed(std::move(owned));}else lite.Feed(std::move(d));}};
struct Queue {bool full(){return false;}};
struct AudioService {Codec codec;Codec* codec_=&codec;Engine engine;Engine* audio_engine_=&engine;int event_group_=0,audio_power_timer_=0;std::atomic<bool> service_stopped_{false},audio_input_need_warmup_{false};void* input_resampler_=nullptr;std::mutex input_resampler_mutex_,audio_queue_mutex_;Queue audio_testing_queue_;Boundary capture_boundary_;std::chrono::steady_clock::time_point last_input_time_;struct {int input_count=0;} debug_statistics_;bool ReadAudioData(std::vector<int16_t>&,int,int);void AudioInputTask();void EnableAudioTesting(bool){} void PushTaskToEncodeQueue(int,std::vector<int16_t>&& d){std::vector<int16_t> owned=std::move(d);if(owned.empty())throw std::runtime_error("empty testing data");}};
'''
SUFFIX = r'''
int main(int argc,char** argv) {scenario=argc>1?std::atoi(argv[1]):0;AudioService a;stop_atomic=&a.service_stopped_;a.engine.lite.voice_processing_enabled_=scenario!=7;if(scenario==2)a.input_resampler_=reinterpret_cast<void*>(1);a.AudioInputTask();std::printf("{\"scenario\":%d,\"allocations\":%zu,\"allocated_bytes\":%zu,\"peak_pcm_bytes\":%zu,\"live_after_stop\":%zu,\"idle_pcm_bytes\":%zu,\"fed\":%d,\"reads\":%d,\"wake_feeds\":%d}\n",scenario,allocations,allocated_bytes,peak,live,idle_live,a.engine.lite.fed,a.codec.count,a.engine.lite.wake.fed);return live!=0;}
'''


def run_probe(output=None, standalone=True):
    if output and Path(output).exists():
        raise FileExistsError(f'Refusing to replace existing probe output: {output}')
    service = ROOT / 'firmware/main/audio/audio_service.cc'
    lite = ROOT / 'firmware/main/audio/engines/lite_audio_engine.cc'
    source = PREFIX + '\n' + method(lite, 'void LiteAudioEngine::Feed(') + '\n' + method(service, 'bool AudioService::ReadAudioData(') + '\n' + method(service, 'void AudioService::AudioInputTask(') + SUFFIX
    with tempfile.TemporaryDirectory(prefix='audio-reuse-') as temp:
        src = Path(temp)/'probe.cc'
        exe = Path(temp)/'probe'
        src.write_text(source)
        subprocess.run(['g++', '-std=c++23', '-O2', '-Wall', '-Wextra', '-Werror', f'-DCONFIG_LOCAL_STANDALONE={int(standalone)}', str(src), '-o', str(exe)], check=True)
        results = [json.loads(subprocess.check_output([str(exe), str(i)], text=True)) for i in range(10)]
    report = {'standalone': standalone, 'source_sha256': hashlib.sha256(source.encode()).hexdigest(), 'scope': 'Actual AudioInputTask, ReadAudioData and LiteAudioEngine::Feed; deterministic codec/event/resampler/capture-boundary/queue stubs; 100 cycles of 100 reads plus idle stop, single thread. No ESP heap or power claim.', 'results': results}
    if output:
        with Path(output).open('x') as result_file:
            result_file.write(json.dumps(report, indent=2)+'\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output')
    parser.add_argument('--legacy', action='store_true')
    args = parser.parse_args()
    print(json.dumps(run_probe(args.output, standalone=not args.legacy), indent=2))

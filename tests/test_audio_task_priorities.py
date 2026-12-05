import pytest
from test_standalone_terminal import ROOT, compile_run, method


@pytest.mark.parametrize('standalone', [0, 1])
@pytest.mark.parametrize('processor', [0, 1])
def test_production_task_creation_uses_selected_audio_priorities(tmp_path, standalone, processor):
    body = method((ROOT/'firmware/main/audio/audio_service.cc').read_text(),
                  'void AudioService::Start()')
    include = '#include "local_terminal/audio_task_priorities.h"\n'
    compile_run(tmp_path, f'''
#define CONFIG_LOCAL_STANDALONE {standalone}
#define CONFIG_USE_AUDIO_PROCESSOR {processor}
''' + include + r'''
#include <atomic>
#include <cassert>
#include <map>
#include <string>
#define AS_EVENT_AUDIO_TESTING_RUNNING 1
#define AS_EVENT_WAKE_WORD_RUNNING 2
#define AS_EVENT_AUDIO_PROCESSOR_RUNNING 4
#define AS_EVENT_AUDIO_INPUT_STOP_REQUEST 8
std::map<std::string,unsigned> priorities,stacks;
void xEventGroupClearBits(int,unsigned){}
void esp_timer_start_periodic(int,unsigned){}
void vTaskDelete(void*){}
void xTaskCreate(void(*)(void*),const char*name,unsigned stack,void*,unsigned priority,int*){
 priorities[name]=priority;stacks[name]=stack;
}
void xTaskCreatePinnedToCore(void(*fn)(void*),const char*name,unsigned stack,void*arg,unsigned priority,int*out,int){
 xTaskCreate(fn,name,stack,arg,priority,out);
}
class AudioService {public:
 std::atomic<bool>service_stopped_=true;int event_group_=0,audio_power_timer_=0;
 int audio_input_task_handle_=0,audio_output_task_handle_=0,opus_codec_task_handle_=0;
 void AudioInputTask(){}void AudioOutputTask(){}void OpusCodecTask(){}void Start();
};
''' + body + f'''
int main(){{AudioService a;a.Start();assert(!a.service_stopped_);
 assert(priorities.size()==3&&priorities["audio_input"]==8);
 assert(priorities["audio_output"]=={12 if standalone else 4});
 assert(priorities["opus_codec"]=={11 if standalone else 2});
 assert(stacks["opus_codec"]==24576);
 assert(stacks["audio_input"]=={6144 if processor else 4096});
 assert(stacks["audio_output"]=={4096 if processor else 2048});
}}
''')

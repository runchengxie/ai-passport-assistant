from test_standalone_terminal import ROOT, compile_run, method


def test_recording_label_updates_once_per_second_but_animation_stays_five_fps(tmp_path):
    tick = method((ROOT/'firmware/main/local_terminal/companion_scene.h').read_text(), 'void Tick()')
    compile_run(tmp_path, r'''
#include "local_terminal/companion_state.h"
#include "local_terminal/catalog.h"
#include <cassert>
#include <cstdint>
unsigned now=0,labels=0,images=0;
bool hidden=false;
constexpr int LV_OBJ_FLAG_HIDDEN=1;
bool lv_obj_has_flag(void*,int){return hidden;}
uint32_t lv_tick_get(){return now;}
void lv_obj_invalidate(void*){++images;}
void lv_label_set_text_fmt(void*,const char*,const char*,unsigned,unsigned){++labels;}
void lv_label_set_text(void*,const char*){++labels;}
#define ESP_LOGW(...)
struct Frames{bool Load(unsigned,unsigned,uint16_t*,uint8_t*){return true;}};
class Scene {public:
 void *root_=nullptr,*status_=reinterpret_cast<void*>(1),*image_=nullptr;
 CompanionState state_;Frames frames_;unsigned frame_=0,last_seconds_=~0U;
 bool valid_=true,zh_=false;uint16_t *pixels_=nullptr;uint8_t* Alpha(){return nullptr;}
''' + tick + r'''
};
int main(){Scene s;s.state_.Set(CompanionPhase::Listening,0);
 for(unsigned n=0;n<5;++n){now=n*200;s.Tick();}
 assert(labels==1&&images==5);now=1000;s.Tick();assert(labels==2&&images==6);
 now=1200;s.Tick();assert(labels==2&&images==7);
 hidden=true;now=2000;s.Tick();assert(labels==2&&images==7);
 hidden=false;s.Tick();assert(labels==3&&images==8);
}
''')

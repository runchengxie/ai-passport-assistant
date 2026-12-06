"""Actual LVGL regression for display-owned subtitle animation during sleep."""
import os
from pathlib import Path
import subprocess
import pytest
from test_standalone_terminal import method, ROOT


def test_sleep_stops_subtitle_redraw_and_wake_preserves_content(tmp_path):
    vendor = os.environ.get('LVGL_TEST_ROOT')
    library = os.environ.get('LVGL_TEST_LIBRARY_DIR')
    if not vendor or not library:
        pytest.skip('set LVGL_TEST_ROOT and LVGL_TEST_LIBRARY_DIR for actual LVGL sleep regression')
    vendor, library = Path(vendor), Path(library)
    original = (ROOT/'firmware/main/local_terminal/local_display.h').read_text()
    methods = '\n'.join(method(original, signature).replace(signature, replacement, 1)
        for signature, replacement in [
            ('    void PlaceSubtitle()', 'void LocalDisplay::PlaceSubtitle()'),
            ('    void SetPowerSaveMode(bool enabled) override', 'void LocalDisplay::SetPowerSaveMode(bool enabled)'),
            ('    void SetChatMessage(const char* role, const char* content) override', 'void LocalDisplay::SetChatMessage(const char* role, const char* content)'),
        ])
    source = tmp_path/'sleep.cc'
    source.write_text(r'''
#include "lvgl.h"
#include "companion_layout.h"
#include <cassert>
#include <cstring>
#include <cstdio>
static unsigned flushes=0;
static void flush(lv_display_t* d,const lv_area_t*,uint8_t*) {++flushes;lv_display_flush_ready(d);}
struct Scene {bool visible=true;void Visible(bool v){visible=v;}};
struct DisplayLockGuard {explicit DisplayLockGuard(void*){}}; // OS_NONE, sole test thread
struct SpiLcdDisplay {
 lv_obj_t* chat_message_label_=nullptr;
 void SetChatMessage(const char*,const char* content){lv_label_set_text(chat_message_label_,content);}
};
class LocalDisplay:public SpiLcdDisplay {public:
 bool menu_=false,power_save_=false,transient_hint_=false,has_reply_=false;
 lv_obj_t* bottom_bar_=nullptr;Scene* scene_=nullptr;
 void PlaceSubtitle();void SetPowerSaveMode(bool);void SetChatMessage(const char*,const char*);
};
''' + methods + r'''
static void advance(unsigned ms) {for(unsigned i=0;i<ms;i+=20){lv_tick_inc(20);lv_timer_handler();}}
int main(){
 lv_init();auto* display=lv_display_create(240,320);
 static uint8_t buffer[240*10*2];lv_display_set_color_format(display,LV_COLOR_FORMAT_RGB565);
 lv_display_set_buffers(display,buffer,nullptr,sizeof(buffer),LV_DISPLAY_RENDER_MODE_PARTIAL);
 lv_display_set_flush_cb(display,flush);
 LocalDisplay d;Scene scene;d.scene_=&scene;
 d.bottom_bar_=lv_obj_create(lv_screen_active());
 d.chat_message_label_=lv_label_create(d.bottom_bar_);
 const char* text="A deliberately long spoken answer with enough characters to scroll across this small screen and keep repeating while the device is idle.";
 d.SetChatMessage("assistant",text);advance(2400);
 assert(lv_anim_count_running()>0);unsigned awake=flushes;advance(1200);assert(flushes>awake);
 d.SetPowerSaveMode(true);advance(100);
 assert(!scene.visible);assert(lv_anim_count_running()==0);
 unsigned asleep=flushes;advance(1800);assert(flushes==asleep);
 assert(std::strcmp(lv_label_get_text(d.chat_message_label_),text)==0);
 const char* late="Another long answer arriving while asleep must keep its full content without restarting hidden scrolling animations or repeated display redraws.";
 d.SetChatMessage("assistant",late);advance(100);asleep=flushes;
 advance(1800);assert(flushes==asleep);assert(lv_anim_count_running()==0);
 d.SetPowerSaveMode(false);advance(2400);assert(scene.visible);
 assert(std::strcmp(lv_label_get_text(d.chat_message_label_),late)==0);
 assert(lv_anim_count_running()>0);unsigned restored=flushes;advance(1200);assert(flushes>restored);
 d.menu_=true;d.PlaceSubtitle();d.SetPowerSaveMode(true);d.SetPowerSaveMode(false);advance(100);
 assert(!scene.visible);assert(lv_anim_count_running()==0);
 lv_display_delete(display);lv_deinit();
 std::puts("awake scrolling, sleeping/late-update quiescence, wake content and static menu verified");
}
''')
    binary = tmp_path/'sleep'
    subprocess.run(['g++','-std=c++17','-O2','-Wall','-Wextra','-Werror',
        f'-DLV_CONF_PATH="{library.resolve()/"lv_conf.h"}"',
        '-I',str(vendor),'-I',str(ROOT/'firmware/main/local_terminal'),
        str(source),str(library/'liblvgl.a'),'-lm','-o',str(binary)],check=True)
    subprocess.run([str(binary)],check=True,timeout=15)

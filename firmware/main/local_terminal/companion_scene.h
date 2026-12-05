#pragma once
#include <esp_heap_caps.h>
#include <esp_log.h>
#include <lvgl.h>
#include "catalog.h"
#include "companion_frames.h"
#include "companion_layout.h"
#include "companion_state.h"

// All calls, including destruction, require the display lock. LVGL owns the timer.
class CompanionScene {
    lv_obj_t *root_ = nullptr, *image_ = nullptr, *status_ = nullptr;
    lv_timer_t* timer_ = nullptr;
    lv_image_dsc_t image_descriptor_{};
    CompanionState state_;
    CompanionFrames frames_;
    uint16_t* pixels_ = nullptr;
    unsigned frame_ = 0, last_seconds_ = ~0U;
    bool zh_ = false, valid_ = false;
    uint8_t* Alpha() {
        return reinterpret_cast<uint8_t*>(pixels_) +
               CompanionFrames::kWidth * CompanionFrames::kHeight * 2;
    }
    void Tick() {
        if (lv_obj_has_flag(root_, LV_OBJ_FLAG_HIDDEN))
            return;
        auto phase = state_.Phase();
        unsigned mode = phase == CompanionPhase::Thinking   ? 1
                        : phase == CompanionPhase::Speaking ? 2
                        : phase == CompanionPhase::Error    ? 3
                                                            : 0;
        if (valid_) {
            if (frames_.Load(mode, frame_++, pixels_, Alpha()))
                lv_obj_invalidate(image_);
            else {
                valid_ = false;
                ESP_LOGW("Companion", "Animation frame rejected; voice remains available");
            }
        }
        if (phase == CompanionPhase::Listening && status_) {
            const auto seconds = state_.Seconds(lv_tick_get());
            if (seconds != last_seconds_) {
                lv_label_set_text_fmt(status_, "%s %02u:%02u", LocalText(LocalKey::Listening, zh_),
                                      seconds / 60, seconds % 60);
                last_seconds_ = seconds;
            }
        } else if (!valid_ && status_) {
            lv_label_set_text(status_, LocalText(LocalKey::AssetMissing, zh_));
        }
    }

public:
    CompanionScene(lv_obj_t* parent, lv_obj_t* status) : status_(status) {
        root_ = lv_obj_create(parent);
        lv_obj_remove_style_all(root_);
        lv_obj_set_size(root_, 240, CompanionLayout::kSceneHeight);
        lv_obj_remove_flag(root_, LV_OBJ_FLAG_SCROLLABLE);
        image_ = lv_image_create(root_);
        pixels_ = static_cast<uint16_t*>(heap_caps_malloc(
            CompanionFrames::kWidth * CompanionFrames::kHeight * 3, MALLOC_CAP_8BIT));
        valid_ = pixels_ && frames_.Initialize() && frames_.Load(0, 0, pixels_, Alpha());
        ESP_LOGI("Companion", "Animation initialized: %s; buffer bytes: %u", valid_ ? "yes" : "no",
                 unsigned(CompanionFrames::kWidth * CompanionFrames::kHeight * 3));
        if (valid_) {
            image_descriptor_.header.magic = LV_IMAGE_HEADER_MAGIC;
            image_descriptor_.header.cf = LV_COLOR_FORMAT_RGB565A8;
            image_descriptor_.header.w = CompanionFrames::kWidth;
            image_descriptor_.header.h = CompanionFrames::kHeight;
            image_descriptor_.header.stride = CompanionFrames::kWidth * 2;
            image_descriptor_.data_size = CompanionFrames::kWidth * CompanionFrames::kHeight * 3;
            image_descriptor_.data = reinterpret_cast<const uint8_t*>(pixels_);
            lv_image_set_src(image_, &image_descriptor_);
            lv_image_set_scale(image_, 384);
            lv_obj_set_pos(image_, 72, 28);
        }
        timer_ = lv_timer_create(
            [](lv_timer_t* t) { static_cast<CompanionScene*>(lv_timer_get_user_data(t))->Tick(); },
            200, this);
        Tick();
    }
    ~CompanionScene() {
        if (timer_)
            lv_timer_delete(timer_);
        if (root_)
            lv_obj_delete(root_);
        if (pixels_)
            heap_caps_free(pixels_);
    }
    void Set(CompanionPhase phase, bool zh) {
        zh_ = zh;
        // SetStatus may have replaced the shared label even in the same phase.
        last_seconds_ = ~0U;
        if (state_.Phase() != phase)
            frame_ = 0;
        state_.Set(phase, lv_tick_get());
        Tick();
    }
    void Visible(bool visible) {
        if (visible) {
            lv_obj_remove_flag(root_, LV_OBJ_FLAG_HIDDEN);
            lv_timer_resume(timer_);
        } else {
            lv_obj_add_flag(root_, LV_OBJ_FLAG_HIDDEN);
            lv_timer_pause(timer_);
        }
    }
};

#pragma once
#include <cstring>
#include "assets/lang_config.h"
#include "catalog.h"
#include "companion_scene.h"
#include "display/lcd_display.h"
#include "settings.h"
#include "voices.h"

class LocalDisplay : public SpiLcdDisplay {
    bool zh_ = false, menu_ = false, has_reply_ = false;
    int selection_ = 0;
    std::string last_status_;
    CompanionPhase phase_ = CompanionPhase::Idle;
    std::unique_ptr<CompanionScene> scene_;
    lv_obj_t* hint_ = nullptr;

    void PlaceSubtitle() {
        if (!bottom_bar_ || !chat_message_label_)
            return;
        lv_obj_set_size(bottom_bar_, 224, menu_ ? 148 : 58);
        lv_obj_align(bottom_bar_, LV_ALIGN_BOTTOM_MID, 0, menu_ ? -40 : -24);
        lv_obj_set_style_pad_all(bottom_bar_, 8, 0);
        lv_obj_set_style_radius(bottom_bar_, 9, 0);
        lv_obj_set_style_bg_color(bottom_bar_, lv_color_hex(0xffffff), 0);
        lv_obj_set_style_border_width(bottom_bar_, 1, 0);
        lv_obj_set_style_border_color(bottom_bar_, lv_color_hex(0xcfdfed), 0);
        lv_obj_set_size(chat_message_label_, 206, menu_ ? 128 : 40);
        lv_label_set_long_mode(chat_message_label_, LV_LABEL_LONG_SCROLL_CIRCULAR);
        lv_obj_align(chat_message_label_, LV_ALIGN_TOP_LEFT, 0, 0);
        lv_obj_set_style_text_align(chat_message_label_, LV_TEXT_ALIGN_LEFT, 0);
        lv_obj_set_style_text_color(chat_message_label_, lv_color_hex(0x294461), 0);
    }
    void ApplyLayout() {
        lv_obj_set_style_bg_color(lv_screen_active(), lv_color_hex(0xedf8ff), 0);
        if (container_)
            lv_obj_set_style_bg_color(container_, lv_color_hex(0xedf8ff), 0);
        if (top_bar_)
            lv_obj_set_style_bg_color(top_bar_, lv_color_hex(0xedf8ff), 0);
        for (auto* label :
             {network_label_, battery_label_, mute_label_, status_label_, notification_label_})
            if (label)
                lv_obj_set_style_text_color(label, lv_color_hex(0x294461), 0);
        if (status_bar_)
            lv_obj_align(status_bar_, LV_ALIGN_TOP_MID, 0, 24);
        if (emoji_box_) {
            lv_obj_set_size(emoji_box_, 240, 196);
            lv_obj_align(emoji_box_, LV_ALIGN_TOP_MID, 0, 40);
        }
        PlaceSubtitle();
    }
    void UpdateHint() {
        if (!hint_)
            return;
        auto key = menu_                                 ? LocalKey::MenuHint
                   : phase_ == CompanionPhase::Listening ? LocalKey::HintRecord
                   : phase_ == CompanionPhase::Thinking  ? LocalKey::HintCancel
                   : phase_ == CompanionPhase::Speaking  ? LocalKey::HintReply
                                                         : LocalKey::HintIdle;
        lv_label_set_text(hint_, LocalText(key, zh_));
    }

public:
    using SpiLcdDisplay::SpiLcdDisplay;
    ~LocalDisplay() {
        DisplayLockGuard lock(this);
        scene_.reset();
        if (hint_)
            lv_obj_delete(hint_);
    }
    void InitializeCompanion() {
        DisplayLockGuard lock(this);
        if (scene_ || !IsSetupUICalled() || emoji_box_ == nullptr)
            return;
        zh_ = Settings("terminal").GetBool("zh", false);
        gif_controller_.reset();
        if (emoji_label_)
            lv_obj_add_flag(emoji_label_, LV_OBJ_FLAG_HIDDEN);
        if (emoji_image_)
            lv_obj_add_flag(emoji_image_, LV_OBJ_FLAG_HIDDEN);
        scene_ = std::make_unique<CompanionScene>(emoji_box_);
        hint_ = lv_label_create(lv_screen_active());
        lv_obj_set_width(hint_, 236);
        lv_obj_align(hint_, LV_ALIGN_BOTTOM_MID, 0, -3);
        lv_obj_set_style_text_align(hint_, LV_TEXT_ALIGN_CENTER, 0);
        lv_obj_set_style_text_color(hint_, lv_color_hex(0x52778f), 0);
        ApplyLayout();
        scene_->Set(phase_, zh_);
        UpdateHint();
        ESP_LOGI("Companion", "Attached to initialized main display");
    }
    void SetupUI() override {
        if (!IsSetupUICalled())
            SpiLcdDisplay::SetupUI();
        InitializeCompanion();
    }
    bool MenuActive() const { return menu_; }
    void SetTheme(Theme* theme) override {
        SpiLcdDisplay::SetTheme(theme);
        if (scene_) {
            DisplayLockGuard lock(this);
            ApplyLayout();
        }
    }
    void SetStatus(const char* status) override {
        last_status_ = status ? status : "";
        if (menu_)
            return;
        zh_ = Settings("terminal").GetBool("zh", false);
        auto text = status;
        if (std::strcmp(status, Lang::Strings::STANDBY) == 0) {
            text = LocalText(LocalKey::Idle, zh_);
            phase_ = CompanionPhase::Idle;
        } else if (std::strcmp(status, Lang::Strings::CONNECTING) == 0) {
            text = LocalText(LocalKey::Connecting, zh_);
            phase_ = CompanionPhase::Connecting;
        } else if (std::strcmp(status, Lang::Strings::LISTENING) == 0) {
            text = LocalText(LocalKey::Listening, zh_);
            phase_ = CompanionPhase::Listening;
        } else if (std::strcmp(status, Lang::Strings::SPEAKING) == 0) {
            text = LocalText(LocalKey::Speaking, zh_);
            phase_ = CompanionPhase::Speaking;
        } else if (std::strcmp(status, LocalText(LocalKey::Thinking, false)) == 0 ||
                   std::strcmp(status, LocalText(LocalKey::Thinking, true)) == 0)
            phase_ = CompanionPhase::Thinking;
        SpiLcdDisplay::SetStatus(text);
        if (scene_) {
            DisplayLockGuard lock(this);
            scene_->Set(phase_, zh_);
            UpdateHint();
        }
    }
    void SetEmotion(const char* emotion) override {
        if (!scene_) {
            SpiLcdDisplay::SetEmotion(emotion);
            return;
        }
        if (emotion && (std::strcmp(emotion, "sad") == 0 || std::strcmp(emotion, "angry") == 0))
            phase_ = CompanionPhase::Error;
        DisplayLockGuard lock(this);
        scene_->Set(phase_, zh_);
        UpdateHint();
    }
    void SetChatMessage(const char* role, const char* content) override {
        if (menu_)
            return;
        if (std::strcmp(role, "assistant") == 0 && content && *content)
            has_reply_ = true;
        SpiLcdDisplay::SetChatMessage(role, content);
        if (scene_) {
            DisplayLockGuard lock(this);
            PlaceSubtitle();
        }
    }
    void ClearChatMessages() override {
        if (!menu_ && !has_reply_)
            SpiLcdDisplay::ClearChatMessages();
    }
    void OpenMenu() {
        menu_ = true;
        selection_ = 0;
        if (scene_) {
            DisplayLockGuard lock(this);
            scene_->Visible(false);
        }
        Render();
    }
    void MoveMenu(int d) {
        selection_ = (selection_ + d + 5) % 5;
        Render();
    }
    int Selection() const { return selection_; }
    void ToggleLocale() {
        zh_ = !zh_;
        Settings("terminal", true).SetBool("zh", zh_);
        Render();
    }
    void CycleVoice() {
        {
            Settings settings("terminal", true);
            settings.SetString(
                "voice",
                LocalVoices::Next(settings.GetString("voice", LocalVoices::kDefaultVoice).c_str()));
        }
        Render();
    }
    void CycleStyle() {
        {
            Settings settings("terminal", true);
            const auto current = settings.GetString("voice_style", LocalVoices::kDefaultStyle);
            settings.SetString("voice_style", current == "natural"  ? "bright"
                                              : current == "bright" ? "soft"
                                                                    : "natural");
        }
        Render();
    }
    void CloseMenu() {
        menu_ = false;
        has_reply_ = false;
        SpiLcdDisplay::ClearChatMessages();
        if (scene_) {
            DisplayLockGuard lock(this);
            scene_->Visible(true);
        }
        SetStatus(last_status_.c_str());
    }
    void Render() {
        SpiLcdDisplay::SetStatus(LocalText(LocalKey::Settings, zh_));
        Settings settings("terminal");
        const auto voice = LocalVoices::ValidOrDefault(
            settings.GetString("voice", LocalVoices::kDefaultVoice).c_str());
        const auto style = settings.GetString("voice_style", LocalVoices::kDefaultStyle);
        const LocalKey keys[] = {LocalKey::Language, LocalKey::Voice, LocalKey::Style,
                                 LocalKey::Wifi, LocalKey::Back};
        std::string text;
        for (int i = 0; i < 5; ++i) {
            text += selection_ == i ? "> " : "  ";
            text += LocalText(keys[i], zh_);
            if (i == 1)
                text += voice;
            if (i == 2)
                text += LocalText(style == "bright" ? LocalKey::Bright
                                  : style == "soft" ? LocalKey::Soft
                                                    : LocalKey::Natural,
                                  zh_);
            text += '\n';
        }
        SpiLcdDisplay::SetChatMessage("system", text.c_str());
        if (scene_) {
            DisplayLockGuard lock(this);
            PlaceSubtitle();
            UpdateHint();
        }
    }
};

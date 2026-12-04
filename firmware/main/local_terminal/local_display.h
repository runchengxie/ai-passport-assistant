#pragma once
#include <cstring>
#include "assets/lang_config.h"
#include "catalog.h"
#include "display/lcd_display.h"
#include "settings.h"
class LocalDisplay : public SpiLcdDisplay {
    bool zh_ = false, menu_ = false;
    int selection_ = 0;
    std::string last_status_;
    bool has_reply_ = false;

public:
    using SpiLcdDisplay::SpiLcdDisplay;
    bool MenuActive() const { return menu_; }
    void SetStatus(const char* status) override {
        last_status_ = status;
        if (menu_)
            return;
        zh_ = Settings("terminal").GetBool("zh", false);
        auto text = status;
        if (std::strcmp(status, Lang::Strings::STANDBY) == 0)
            text = LocalText(LocalKey::Idle, zh_);
        else if (std::strcmp(status, Lang::Strings::CONNECTING) == 0)
            text = LocalText(LocalKey::Connecting, zh_);
        else if (std::strcmp(status, Lang::Strings::LISTENING) == 0)
            text = LocalText(LocalKey::Listening, zh_);
        else if (std::strcmp(status, Lang::Strings::SPEAKING) == 0)
            text = LocalText(LocalKey::Speaking, zh_);
        SpiLcdDisplay::SetStatus(text);
    }
    void SetChatMessage(const char* role, const char* content) override {
        if (!menu_) {
            if (std::strcmp(role, "assistant") == 0 && content && *content)
                has_reply_ = true;
            SpiLcdDisplay::SetChatMessage(role, content);
        }
    }
    void ClearChatMessages() override {
        // Keep the last answer readable after playback returns to idle.
        if (!menu_ && !has_reply_)
            SpiLcdDisplay::ClearChatMessages();
    }
    void OpenMenu() {
        menu_ = true;
        selection_ = 0;
        Render();
    }
    void MoveMenu(int d) {
        selection_ = (selection_ + d + 3) % 3;
        Render();
    }
    int Selection() const { return selection_; }
    void ToggleLocale() {
        zh_ = !zh_;
        Settings("terminal", true).SetBool("zh", zh_);
        Render();
    }
    void CloseMenu() {
        menu_ = false;
        has_reply_ = false;
        SpiLcdDisplay::ClearChatMessages();
        SetStatus(last_status_.c_str());
    }
    void Render() {
        SpiLcdDisplay::SetStatus(LocalText(LocalKey::Settings, zh_));
        std::string text;
        const LocalKey keys[] = {LocalKey::Language, LocalKey::Wifi, LocalKey::Back};
        for (int i = 0; i < 3; i++) {
            text += (selection_ == i ? "> " : "  ");
            text += LocalText(keys[i], zh_);
            text += '\n';
        }
        SpiLcdDisplay::SetChatMessage("system", text.c_str());
    }
};

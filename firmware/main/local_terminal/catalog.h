#pragma once
#include <cstddef>
enum class LocalKey {
    Idle,
    Connecting,
    Listening,
    Speaking,
    Settings,
    Language,
    Wifi,
    Back,
    Offline,
    Missing,
    Thinking,
    Count
};
inline const char* LocalText(LocalKey key, bool zh) {
    static constexpr const char* en[] = {"Ready",
                                         "Connecting",
                                         "Listening",
                                         "Speaking",
                                         "Settings",
                                         "Language: English",
                                         "Wi-Fi setup",
                                         "Back",
                                         "Offline playback test",
                                         "Configure backend first",
                                         "Thinking... OK cancels"};
    static constexpr const char* cn[] = {"就绪",
                                         "连接中",
                                         "聆听中",
                                         "播报中",
                                         "设置",
                                         "语言：简体中文",
                                         "配置网络",
                                         "返回",
                                         "离线语音测试",
                                         "请先配置电脑后端",
                                         "思考中，按 OK 取消"};
    auto i = static_cast<size_t>(key);
    if (i >= static_cast<size_t>(LocalKey::Count))
        return "";
    return zh ? cn[i] : en[i];
}

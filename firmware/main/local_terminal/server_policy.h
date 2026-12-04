#pragma once
#include <cstring>
inline bool ValidServerAudio(const char* transport, const char* format, int rate, int channels,
                             int duration) {
    return transport && format && std::strcmp(transport, "websocket") == 0 &&
           std::strcmp(format, "opus") == 0 && rate == 16000 && channels == 1 && duration == 60;
}
inline bool AllowLocalMessage(const char* type) {
    return type && (std::strcmp(type, "tts") == 0 || std::strcmp(type, "stt") == 0 ||
                    std::strcmp(type, "llm") == 0 || std::strcmp(type, "alert") == 0);
}

#pragma once
#include <cstddef>
#include <cstring>
namespace LocalVoices {
inline constexpr const char* kDefaultVoice = "sage";
inline constexpr const char* kDefaultStyle = "bright";
inline constexpr const char* kNames[] = {"marin", "coral",  "shimmer", "cedar", "alloy",
                                         "ash",   "ballad", "echo",    "sage",  "verse"};
inline constexpr const char* kStyles[] = {"natural", "bright", "soft"};
inline const char* ValidStyle(const char* value) {
    for (auto* style : kStyles)
        if (value && std::strcmp(value, style) == 0)
            return style;
    return kDefaultStyle;
}
inline constexpr size_t kCount = sizeof(kNames) / sizeof(kNames[0]);
inline const char* ValidOrDefault(const char* value) {
    for (const auto* name : kNames)
        if (value && std::strcmp(name, value) == 0)
            return name;
    return kDefaultVoice;
}
inline const char* Next(const char* value) {
    for (size_t i = 0; i < kCount; ++i)
        if (value && std::strcmp(kNames[i], value) == 0)
            return kNames[(i + 1) % kCount];
    return kDefaultVoice;
}
}  // namespace LocalVoices

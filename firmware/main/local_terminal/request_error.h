#pragma once
#include <string_view>
#include "catalog.h"

// Stable protocol codes only. Unknown/older alerts use a localized generic message.
inline LocalKey RequestErrorKey(std::string_view code) {
    if (code == "no_speech")
        return LocalKey::NoSpeech;
    if (code == "recording_too_short")
        return LocalKey::NoRecording;
    if (code == "invalid_opus")
        return LocalKey::CaptureInvalid;
    if (code == "recording_timeout")
        return LocalKey::CaptureTimeout;
    if (code == "recording_too_long")
        return LocalKey::RecordLimit;
    return LocalKey::RequestFailed;
}

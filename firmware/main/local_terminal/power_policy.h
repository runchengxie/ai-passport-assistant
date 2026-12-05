#pragma once
#include <cstdint>

enum class WakeMode { Off = 0, Always = 1, Charging = 2 };
inline WakeMode ReadWakeMode(int stored, bool legacy) {
    if (stored < 0)
        return legacy ? WakeMode::Always : WakeMode::Off;
    return stored <= 2 ? static_cast<WakeMode>(stored) : WakeMode::Off;
}
inline bool WakeAllowed(WakeMode mode, bool charging_known, bool charging) {
    return mode == WakeMode::Always || (mode == WakeMode::Charging && charging_known && charging);
}
inline WakeMode NextWakeMode(WakeMode mode, bool charging_supported) {
    if (mode == WakeMode::Off)
        return WakeMode::Always;
    return mode == WakeMode::Always && charging_supported ? WakeMode::Charging : WakeMode::Off;
}
inline unsigned NextScreenTimeout(unsigned seconds) {
    return seconds == 0 ? 30 : seconds == 30 ? 60 : seconds == 60 ? 120 : 0;
}
inline bool ShouldDim(unsigned seconds, uint64_t idle_ms, bool eligible) {
    return eligible && (seconds == 30 || seconds == 60 || seconds == 120) &&
           idle_ms >= uint64_t(seconds) * 1000;
}

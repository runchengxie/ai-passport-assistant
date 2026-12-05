#pragma once

// Product eligibility, independent of FreeRTOS, network transport and board drivers.
struct LocalWakeContext {
    bool enabled;
    bool network_ready;
    bool configured;
    bool idle;
    bool turn_ready;
    bool menu_closed;
    bool playback_idle;
    bool error_free;
};

inline bool CanArmLocalWake(const LocalWakeContext& c) {
    return c.enabled && c.network_ready && c.configured && c.idle && c.turn_ready &&
           c.menu_closed && c.playback_idle && c.error_free;
}

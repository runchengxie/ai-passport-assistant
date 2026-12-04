#pragma once
#include <cstdint>
enum class CompanionPhase { Idle, Connecting, Listening, Thinking, Speaking, Error };
class CompanionState {
    CompanionPhase phase_ = CompanionPhase::Idle;
    uint32_t started_ = 0;

public:
    void Set(CompanionPhase phase, uint32_t now) {
        if (phase == phase_)
            return;
        phase_ = phase;
        if (phase == CompanionPhase::Listening)
            started_ = now;
    }
    CompanionPhase Phase() const { return phase_; }
    unsigned Seconds(uint32_t now) const {
        if (phase_ != CompanionPhase::Listening)
            return 0;
        const auto seconds = static_cast<uint32_t>(now - started_) / 1000;
        return seconds > 60 ? 60 : seconds;
    }
};

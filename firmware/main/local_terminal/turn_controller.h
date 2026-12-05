#pragma once
#include <cstdint>

enum class TurnPhase {
    Idle,
    Connecting,
    Recording,
    Submitting,
    Pending,
    Playing,
    Draining,
    Cancelling
};

// Main-task-owned product lifecycle, independent of hardware and transport.
class TurnController {
    TurnPhase phase_ = TurnPhase::Idle;
    uint64_t generation_ = 0;

public:
    TurnPhase phase() const { return phase_; }
    bool CanStart() const { return phase_ == TurnPhase::Idle; }
    bool CanUpload() const {
        return phase_ == TurnPhase::Recording || phase_ == TurnPhase::Submitting;
    }
    bool CanPlay() const { return phase_ == TurnPhase::Playing; }
    uint64_t Start(bool channel_open) {
        if (!CanStart())
            return 0;
        ++generation_;
        phase_ = channel_open ? TurnPhase::Recording : TurnPhase::Connecting;
        return generation_;
    }
    bool Connected(uint64_t generation) {
        if (generation != generation_ || phase_ != TurnPhase::Connecting)
            return false;
        phase_ = TurnPhase::Recording;
        return true;
    }
    bool Submit() {
        if (phase_ != TurnPhase::Recording)
            return false;
        phase_ = TurnPhase::Submitting;
        return true;
    }
    bool Commit() {
        if (phase_ != TurnPhase::Submitting)
            return false;
        phase_ = TurnPhase::Pending;
        return true;
    }
    bool BeginReply() {
        if (phase_ != TurnPhase::Pending)
            return false;
        phase_ = TurnPhase::Playing;
        return true;
    }
    bool EndReply() {
        if (phase_ != TurnPhase::Pending && phase_ != TurnPhase::Playing)
            return false;
        phase_ = TurnPhase::Draining;
        return true;
    }
    bool Drained() {
        if (phase_ != TurnPhase::Draining)
            return false;
        phase_ = TurnPhase::Idle;
        return true;
    }
    bool RequestCancel() {
        if (phase_ == TurnPhase::Idle || phase_ == TurnPhase::Connecting ||
            phase_ == TurnPhase::Cancelling)
            return false;
        ++generation_;
        phase_ = TurnPhase::Cancelling;
        return true;
    }
    bool CancelAcknowledged() {
        if (phase_ != TurnPhase::Cancelling)
            return false;
        phase_ = TurnPhase::Idle;
        return true;
    }
    void Cancel() {
        ++generation_;
        phase_ = TurnPhase::Idle;
    }
};

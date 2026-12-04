#pragma once
#include <atomic>
class LocalTurn {
    std::atomic<bool> pending_{false};
    std::atomic<bool> playing_{false};
    std::atomic<bool> cancelling_{false};

public:
    bool Pending() const { return pending_.load(); }
    bool CanRecord() const { return !pending_.load() && !playing_.load() && !cancelling_.load(); }
    bool CanPlay() const { return playing_.load(); }
    bool AllowCapture(bool listening) const {
        return listening && !pending_.load() && !playing_.load() && !cancelling_.load();
    }
    bool Cancelling() const { return cancelling_.load(); }
    void RequestCancel() {
        pending_ = false;
        playing_ = false;
        cancelling_ = true;
    }
    void Submit() {
        playing_ = false;
        pending_ = true;
    }
    void BeginReply() {
        pending_ = false;
        playing_ = true;
    }
    void Cancel() {
        pending_ = false;
        playing_ = false;
        cancelling_ = false;
    }
};

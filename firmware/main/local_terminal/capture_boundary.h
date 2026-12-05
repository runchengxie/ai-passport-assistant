#pragma once
#include <cstdint>
#include <mutex>

// Serialize only hand-off with capture transitions; never lock during microphone reads.
class CaptureBoundary {
    std::mutex mutex_;
    uint64_t generation_ = 0;

public:
    uint64_t BeginRead() {
        std::lock_guard<std::mutex> lock(mutex_);
        return generation_;
    }
    std::unique_lock<std::mutex> Transition() {
        std::unique_lock<std::mutex> lock(mutex_);
        ++generation_;
        return lock;
    }
    std::unique_lock<std::mutex> Accept(uint64_t generation) {
        std::unique_lock<std::mutex> lock(mutex_);
        if (generation != generation_)
            lock.unlock();
        return lock;
    }
};

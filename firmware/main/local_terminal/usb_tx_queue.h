#pragma once
#include <array>
#include <optional>
#include <string>
#include <utility>

// The owner supplies synchronization. Pop transfers ownership to one worker.
class UsbTxQueue {
public:
    struct Message {
        std::string payload;
        bool binary;
    };
    bool Push(std::string payload, bool binary) {
        if (size_ == slots_.size() || payload.size() > 4096 || payload.size() > 8192 - bytes_)
            return false;
        bytes_ += payload.size();
        slots_[(first_ + size_) % slots_.size()].emplace(Message{std::move(payload), binary});
        ++size_;
        return true;
    }
    std::optional<Message> Pop() {
        if (!size_)
            return std::nullopt;
        auto result = std::move(slots_[first_]);
        slots_[first_].reset();
        bytes_ -= result->payload.size();
        first_ = (first_ + 1) % slots_.size();
        --size_;
        return result;
    }
    void Clear() {
        while (Pop()) {
        }
    }
    size_t bytes() const { return bytes_; }

private:
    std::array<std::optional<Message>, 8> slots_{};
    size_t first_ = 0, size_ = 0, bytes_ = 0;
};

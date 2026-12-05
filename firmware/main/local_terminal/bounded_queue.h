#pragma once
#include <array>
#include <optional>
#include <utility>

// Caller supplies synchronization. Storage is fixed and supports move-only ownership.
template <class T, size_t Capacity>
class BoundedQueue {
    static_assert(Capacity > 0);
    std::array<std::optional<T>, Capacity> values_{};
    size_t begin_ = 0, size_ = 0;

public:
    bool Full() const { return size_ == Capacity; }
    bool Push(T&& value) {
        if (size_ == Capacity)
            return false;
        values_[(begin_ + size_) % Capacity].emplace(std::move(value));
        ++size_;
        return true;
    }
    std::optional<T> Pop() {
        if (!size_)
            return std::nullopt;
        auto result = std::move(values_[begin_]);
        values_[begin_].reset();
        begin_ = (begin_ + 1) % Capacity;
        --size_;
        return result;
    }
};

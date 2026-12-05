#pragma once
#include <cstdint>

inline uint32_t RuntimeDelta(uint32_t current, uint32_t previous) {
    return current - previous;  // Runtime counters wrap modulo 2^32.
}
inline unsigned RuntimeShare(uint32_t elapsed, uint32_t total) {
    if (!total)
        return 0;
    const uint64_t percent = uint64_t(elapsed) * 100 / total;
    return percent > 100 ? 100 : static_cast<unsigned>(percent);
}

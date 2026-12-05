#pragma once
#include <cstddef>
#include <cstdint>
#include <vector>

namespace TurnAudio {
constexpr size_t kHeader = 8, kMaxOpus = 1275;
inline bool Encode(uint32_t id, const std::vector<uint8_t>& payload, std::vector<uint8_t>& wire) {
    if (!id || payload.empty() || payload.size() > kMaxOpus)
        return false;
    wire.resize(kHeader + payload.size());
    wire[0] = 'P';
    wire[1] = 'A';
    wire[2] = 'T';
    wire[3] = '1';
    for (unsigned i = 0; i < 4; ++i)
        wire[4 + i] = static_cast<uint8_t>(id >> (24 - 8 * i));
    for (size_t i = 0; i < payload.size(); ++i)
        wire[kHeader + i] = payload[i];
    return true;
}
inline bool Decode(const void* data, size_t size, uint32_t& id, size_t& offset) {
    if (!data || size <= kHeader || size > kHeader + kMaxOpus)
        return false;
    const auto* p = static_cast<const uint8_t*>(data);
    if (p[0] != 'P' || p[1] != 'A' || p[2] != 'T' || p[3] != '1')
        return false;
    id = uint32_t(p[4]) << 24 | uint32_t(p[5]) << 16 | uint32_t(p[6]) << 8 | p[7];
    offset = kHeader;
    return id != 0;
}
inline bool ValidId(double value) {
    return value >= 1 && value <= 4294967295.0 && value == static_cast<uint32_t>(value);
}
}  // namespace TurnAudio

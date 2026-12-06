#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>

// Experimental wire codec only: not selected by the production runtime.
namespace UsbWire {
inline constexpr size_t kMaxPayload = 4096, kOverhead = 12;
inline constexpr uint64_t kFrameTimeoutMs = 6000;
inline constexpr uint8_t kMagic[] = {0, 'A', 'P', 'U', '1'};
inline uint32_t Crc(const uint8_t* data, size_t size) {
    uint32_t crc = 0xffffffff;
    while (size--) {
        crc ^= *data++;
        for (int bit = 0; bit < 8; ++bit)
            crc = (crc >> 1) ^ (0xedb88320U & (0U - (crc & 1U)));
    }
    return ~crc;
}
inline bool ValidText(const uint8_t* data, size_t size) {
    size_t i = 0;
    while (i < size) {
        const uint8_t first = data[i++];
        if (first < 0x80)
            continue;
        const unsigned count = first >= 0xc2 && first <= 0xdf   ? 1
                               : first >= 0xe0 && first <= 0xef ? 2
                               : first >= 0xf0 && first <= 0xf4 ? 3
                                                                : 0;
        if (!count || count > size - i)
            return false;
        uint32_t code = first & ((1U << (6 - count)) - 1);
        for (unsigned part = 0; part < count; ++part) {
            const uint8_t next = data[i++];
            if ((next & 0xc0) != 0x80)
                return false;
            code = (code << 6) | (next & 0x3f);
        }
        const uint32_t minimum = count == 1 ? 0x80 : count == 2 ? 0x800 : 0x10000;
        if (code < minimum || code > 0x10ffff || (code >= 0xd800 && code <= 0xdfff))
            return false;
    }
    return true;
}
inline size_t Encode(uint8_t kind, const uint8_t* payload, size_t size, uint8_t* out,
                     size_t capacity) {
    if ((kind != 1 && kind != 2) || size > kMaxPayload || capacity < size + kOverhead || !out ||
        (size && !payload))
        return 0;
    if (kind == 1 && !ValidText(payload, size))
        return 0;
    std::memcpy(out, kMagic, sizeof(kMagic));
    out[5] = kind;
    out[6] = uint8_t(size);
    out[7] = uint8_t(size >> 8);
    if (size)
        std::memcpy(out + 8, payload, size);
    const uint32_t crc = Crc(out + 5, size + 3);
    for (int i = 0; i < 4; ++i)
        out[8 + size + i] = uint8_t(crc >> (8 * i));
    return size + kOverhead;
}
class Decoder {
    std::array<uint8_t, kMaxPayload + kOverhead> buffer_{};
    size_t used_ = 0;
    uint64_t started_ms_ = 0, last_ms_ = 0;
    bool clock_seen_ = false;
    void Drop(size_t size) {
        started_ms_ = last_ms_;
        used_ -= size;
        std::memmove(buffer_.data(), buffer_.data() + size, used_);
    }

public:
    void Reset() {
        used_ = 0;
        clock_seen_ = false;
    }
    // Caller supplies monotonic milliseconds and also polls Expire while idle.
    void Expire(uint64_t now_ms) {
        if ((clock_seen_ && now_ms < last_ms_) ||
            (used_ && now_ms - started_ms_ >= kFrameTimeoutMs))
            used_ = 0;
        last_ms_ = now_ms;
        clock_seen_ = true;
    }
    size_t buffered() const { return used_; }
    // Callback borrows payload until return; caller validates JSON and must not reenter.
    template <typename Callback>
    void Byte(uint8_t byte, uint64_t now_ms, Callback&& callback) {
        Expire(now_ms);
        if (!used_)
            started_ms_ = now_ms;
        buffer_[used_++] = byte;
        while (used_) {
            const size_t prefix = used_ < sizeof(kMagic) ? used_ : sizeof(kMagic);
            if (std::memcmp(buffer_.data(), kMagic, prefix) != 0) {
                Drop(1);
                continue;
            }
            if (used_ < 8)
                return;
            const auto kind = buffer_[5];
            const size_t size = buffer_[6] | size_t(buffer_[7]) << 8;
            if ((kind != 1 && kind != 2) || size > kMaxPayload) {
                Drop(1);
                continue;
            }
            const size_t total = size + kOverhead;
            if (used_ < total)
                return;
            uint32_t crc = 0;
            for (int i = 0; i < 4; ++i)
                crc |= uint32_t(buffer_[8 + size + i]) << (8 * i);
            if (Crc(buffer_.data() + 5, size + 3) != crc) {
                Drop(1);
                continue;
            }
            if (kind == 2 || ValidText(buffer_.data() + 8, size))
                callback(kind, buffer_.data() + 8, size);
            Drop(total);
        }
    }
};
}  // namespace UsbWire

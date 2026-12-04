#pragma once
#include <cstddef>
#include <cstdint>
// Reader exposes Byte(uint8_t&). No allocation; every command advances output.
template <class Reader>
bool DecodeFrameRle(Reader& reader, uint16_t* output, size_t count) {
    size_t written = 0;
    while (written < count) {
        uint8_t command = 0;
        if (!reader.Byte(command))
            return false;
        const size_t run = (command & 0x7f) + 1;
        if (run > count - written)
            return false;
        if (command & 0x80) {
            uint8_t lo = 0, hi = 0;
            if (!reader.Byte(lo) || !reader.Byte(hi))
                return false;
            const uint16_t value = lo | static_cast<uint16_t>(hi) << 8;
            for (size_t i = 0; i < run; ++i)
                output[written++] = value;
        } else {
            for (size_t i = 0; i < run; ++i) {
                uint8_t lo = 0, hi = 0;
                if (!reader.Byte(lo) || !reader.Byte(hi))
                    return false;
                output[written++] = lo | static_cast<uint16_t>(hi) << 8;
            }
        }
    }
    uint8_t extra = 0;
    return !reader.Byte(extra);
}

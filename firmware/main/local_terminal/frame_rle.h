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

// Alpha frames contain a length-bounded RGB565 stream and a separate A8 stream.
template <class Reader>
class FrameSliceReader {
    Reader& parent_;
    uint32_t remaining_;

public:
    FrameSliceReader(Reader& parent, uint32_t length) : parent_(parent), remaining_(length) {}
    bool Byte(uint8_t& value) {
        if (!remaining_)
            return false;
        if (!parent_.Byte(value))
            return false;
        --remaining_;
        return true;
    }
};

template <class Reader>
bool DecodeAlphaFrame(Reader& reader, uint16_t* colors, uint8_t* alpha, size_t count) {
    uint32_t color_bytes = 0;
    for (unsigned i = 0; i < 4; ++i) {
        uint8_t byte = 0;
        if (!reader.Byte(byte))
            return false;
        color_bytes |= uint32_t(byte) << (i * 8);
    }
    if (color_bytes == 0 || color_bytes > count * 3)
        return false;
    FrameSliceReader<Reader> color_reader(reader, color_bytes);
    if (!DecodeFrameRle(color_reader, colors, count))
        return false;
    size_t written = 0;
    while (written < count) {
        uint8_t command = 0;
        if (!reader.Byte(command))
            return false;
        const size_t run = (command & 0x7f) + 1;
        if (run > count - written)
            return false;
        if (command & 0x80) {
            uint8_t value = 0;
            if (!reader.Byte(value))
                return false;
            for (size_t i = 0; i < run; ++i)
                alpha[written++] = value;
        } else {
            for (size_t i = 0; i < run; ++i)
                if (!reader.Byte(alpha[written++]))
                    return false;
        }
    }
    uint8_t extra = 0;
    return !reader.Byte(extra);
}

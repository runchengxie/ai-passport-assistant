#pragma once
#include <array>
#include "frame_rle_stream.h"

// Checked scale-only source access. Caller resets the cache per draw fragment and
// checks Failed() before blending a row. Reader I/O failure remains caller-owned.
template <class Reader, size_t Width, size_t Height>
class FrameSampleCache {
    static_assert(Width && Height && Width <= SIZE_MAX / Height);
    FrameRleCursor<Reader, uint16_t> colors_;
    FrameRleCursor<Reader, uint8_t> alpha_;
    std::array<std::array<uint16_t, Width>, 2> colors{};
    std::array<std::array<uint8_t, Width>, 2> alpha{};
    size_t decoded_ = 0;
    bool failed_ = false, finished_ = false;
    bool Fail() {
        failed_ = true;
        return false;
    }
    bool Ensure(size_t y) {
        if (failed_ || y >= Height || (decoded_ > y && decoded_ - y > 2))
            return Fail();
        while (decoded_ <= y) {
            const size_t slot = decoded_ % 2;
            if (!colors_.Read(colors[slot].data(), Width) ||
                !alpha_.Read(alpha[slot].data(), Width))
                return Fail();
            ++decoded_;
        }
        return true;
    }

public:
    FrameSampleCache(Reader& c, Reader& a)
        : colors_(c, Width * Height), alpha_(a, Width * Height) {}
    bool Read(size_t x, size_t y, uint16_t& color, uint8_t& opacity) {
        if (finished_ || x >= Width || !Ensure(y))
            return Fail();
        color = colors[y % 2][x];
        opacity = alpha[y % 2][x];
        return true;
    }
    // Value-returning adapters keep the pinned sampling expressions intact.
    // Invalid access returns zero and poisons the cache; it is never blended.
    uint16_t Color(size_t x, size_t y) {
        uint16_t color = 0;
        uint8_t opacity = 0;
        Read(x, y, color, opacity);
        return color;
    }
    uint8_t Alpha(size_t x, size_t y) {
        uint16_t color = 0;
        uint8_t opacity = 0;
        Read(x, y, color, opacity);
        return opacity;
    }
    bool Failed() const { return failed_; }
    bool Finish() {
        if (failed_)
            return false;
        if (finished_)
            return true;
        if (!Ensure(Height - 1) || !colors_.Finish() || !alpha_.Finish())
            return Fail();
        finished_ = true;
        return true;
    }
};

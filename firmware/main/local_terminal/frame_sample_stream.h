#pragma once
#include <array>
#include <stdexcept>
#include "frame_rle_stream.h"

// Experimental scale-only sampler. Decode in increasing y, retaining the two
// adjacent rows required by the pinned LVGL filter. Not a production adapter.
template <class Reader, size_t Width, size_t Height>
class FrameSampleStream {
    FrameRleCursor<Reader, uint16_t> colors_;
    FrameRleCursor<Reader, uint8_t> alpha_;
    std::array<std::array<uint16_t, Width>, 2> colors{};
    std::array<std::array<uint8_t, Width>, 2> alpha{};
    size_t decoded_ = 0;
    void Ensure(size_t y) {
        if (y >= Height || (decoded_ > y && decoded_ - y > 2))
            throw std::runtime_error("sample outside two-row window");
        while (decoded_ <= y) {
            size_t slot = decoded_ % 2;
            if (!colors_.Read(colors[slot].data(), Width) ||
                !alpha_.Read(alpha[slot].data(), Width))
                throw std::runtime_error("invalid row stream");
            ++decoded_;
        }
    }

public:
    FrameSampleStream(Reader& c, Reader& a)
        : colors_(c, Width * Height), alpha_(a, Width * Height) {}
    uint16_t Color(size_t x, size_t y) {
        Ensure(y);
        return colors.at(y % 2).at(x);
    }
    uint8_t Alpha(size_t x, size_t y) {
        Ensure(y);
        return alpha.at(y % 2).at(x);
    }
    bool Finish() {
        if (decoded_ < Height)
            Ensure(Height - 1);
        return colors_.Finish() && alpha_.Finish();
    }
};

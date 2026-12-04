#pragma once
#include <esp_partition.h>
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstring>
#include "frame_rle.h"

class CompanionFrames {
    static constexpr size_t kOffset = 0x200000;
    const esp_partition_t* partition_ = nullptr;
    uint32_t size_ = 0;
    uint16_t frames_ = 0;
    static uint32_t U32(const uint8_t* p) {
        return p[0] | uint32_t(p[1]) << 8 | uint32_t(p[2]) << 16 | uint32_t(p[3]) << 24;
    }
    static uint16_t U16(const uint8_t* p) { return p[0] | uint16_t(p[1]) << 8; }
    class Reader {
        const esp_partition_t* partition_;
        uint32_t offset_, remaining_;
        std::array<uint8_t, 256> buffer_{};
        size_t used_ = 0, filled_ = 0;

    public:
        bool failed = false;
        Reader(const esp_partition_t* p, uint32_t off, uint32_t size)
            : partition_(p), offset_(off), remaining_(size) {}
        bool Byte(uint8_t& value) {
            if (!remaining_ || failed)
                return false;
            if (used_ == filled_) {
                filled_ = std::min<size_t>(remaining_, buffer_.size());
                if (esp_partition_read(partition_, offset_, buffer_.data(), filled_) != ESP_OK) {
                    failed = true;
                    return false;
                }
                offset_ += filled_;
                used_ = 0;
            }
            value = buffer_[used_++];
            --remaining_;
            return true;
        }
    };

public:
    static constexpr int kWidth = 96, kHeight = 112;
    bool Initialize() {
        partition_ =
            esp_partition_find_first(ESP_PARTITION_TYPE_DATA, ESP_PARTITION_SUBTYPE_ANY, "assets");
        std::array<uint8_t, 32> header{};
        if (!partition_ || partition_->size < kOffset + header.size() ||
            esp_partition_read(partition_, kOffset, header.data(), header.size()) != ESP_OK ||
            std::memcmp(header.data(), "WHALE02\0", 8) || U16(header.data() + 8) != kWidth ||
            U16(header.data() + 10) != kHeight || header[12] != 5 || header[13] != 4)
            return false;
        frames_ = U16(header.data() + 14);
        size_ = U32(header.data() + 16);
        const auto table_size = U32(header.data() + 20);
        return frames_ > 0 && frames_ <= 100 && table_size == uint32_t(frames_) * 4 * 8 &&
               size_ >= 32 + table_size && size_ <= partition_->size - kOffset;
    }
    bool Load(unsigned mode, unsigned frame, uint16_t* pixels, uint8_t* alpha) {
        if (!partition_ || !frames_ || mode >= 4)
            return false;
        uint8_t entry[8]{};
        const auto index = mode * frames_ + frame % frames_;
        if (esp_partition_read(partition_, kOffset + 32 + index * 8, entry, sizeof(entry)) !=
            ESP_OK)
            return false;
        const auto offset = U32(entry), bytes = U32(entry + 4);
        if (offset < 32 + uint32_t(frames_) * 4 * 8 || offset > size_ || bytes == 0 ||
            bytes > kWidth * kHeight * 4 || bytes > size_ - offset)
            return false;
        Reader reader(partition_, kOffset + offset, bytes);
        return DecodeAlphaFrame(reader, pixels, alpha, kWidth * kHeight) && !reader.failed;
    }
};

#pragma once
#include "usb_wire.h"

// Each reopened MCU link has a fresh nonce. Old complete frames cannot become
// messages on a new backend session. Nonce is correlation, not authentication.
namespace UsbLinkEnvelope {
inline constexpr size_t kHeader = 8, kMaxPayload = UsbWire::kMaxPayload - kHeader;
inline size_t Encode(uint32_t link, bool binary, const uint8_t* payload, size_t size, uint8_t* out,
                     size_t capacity) {
    if (!link || size > kMaxPayload || !out || capacity < size + kHeader + UsbWire::kOverhead ||
        (size && !payload) || (!binary && !UsbWire::ValidText(payload, size)))
        return 0;
    std::memcpy(out, UsbWire::kMagic, 5);
    out[5] = 2;
    out[6] = uint8_t(size + kHeader);
    out[7] = uint8_t((size + kHeader) >> 8);
    out[8] = 'U';
    out[9] = 'L';
    out[10] = '2';
    out[11] = binary ? 2 : 1;
    for (int i = 0; i < 4; ++i)
        out[12 + i] = uint8_t(link >> (8 * i));
    if (size)
        std::memcpy(out + 16, payload, size);
    const uint32_t crc = UsbWire::Crc(out + 5, size + kHeader + 3);
    for (int i = 0; i < 4; ++i)
        out[16 + size + i] = uint8_t(crc >> (8 * i));
    return size + kHeader + UsbWire::kOverhead;
}
inline bool Decode(uint32_t link, uint8_t kind, const uint8_t*& payload, size_t& size,
                   bool& binary) {
    if (!link || kind != 2 || size < kHeader || size > UsbWire::kMaxPayload ||
        std::memcmp(payload, "UL2", 3) != 0 || (payload[3] != 1 && payload[3] != 2))
        return false;
    uint32_t found = 0;
    for (int i = 0; i < 4; ++i)
        found |= uint32_t(payload[4 + i]) << (8 * i);
    if (found != link)
        return false;
    binary = payload[3] == 2;
    payload += kHeader;
    size -= kHeader;
    return binary || UsbWire::ValidText(payload, size);
}
}  // namespace UsbLinkEnvelope

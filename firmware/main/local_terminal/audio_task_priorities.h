#pragma once

// Keep blocking DMA output and codec work ahead of standalone main/UI work.
// Input priority and all legacy audio priorities retain their existing values.
namespace AudioTaskPriorities {
inline constexpr unsigned kMain = 10;
#if CONFIG_LOCAL_STANDALONE
inline constexpr unsigned kOutput = 12;
inline constexpr unsigned kCodec = 11;
static_assert(kOutput > kMain && kCodec > kMain);
#else
inline constexpr unsigned kOutput = 4;
inline constexpr unsigned kCodec = 2;
#endif
}  // namespace AudioTaskPriorities

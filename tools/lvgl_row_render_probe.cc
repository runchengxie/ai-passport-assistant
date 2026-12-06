// Host experiment template; lvgl_row_render_probe.py injects pinned LVGL code.
#include "frame_rle.h"
#include "frame_sample_stream.h"
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <stdexcept>
#include <vector>
using lv_opa_t = uint8_t;
struct lv_point_t {
  int32_t x, y;
};
struct lv_area_t {
  int32_t x1, y1, x2, y2;
};
struct Draw {
  int scale_x = 384, scale_y = 384;
  lv_point_t pivot;
};
constexpr int LV_SCALE_NONE = 256, LV_OPA_50 = 127;
void Require(bool ok) {
  if (!ok)
    throw std::runtime_error("invalid pack or pixel mismatch");
}
uint32_t U32(const uint8_t *p) {
  return p[0] | uint32_t(p[1]) << 8 | uint32_t(p[2]) << 16 |
         uint32_t(p[3]) << 24;
}
uint16_t U16(const uint8_t *p) { return p[0] | uint16_t(p[1]) << 8; }
void Read(FILE *f, size_t off, void *p, size_t n) {
  Require(!fseek(f, off, SEEK_SET) && fread(p, 1, n, f) == n);
}
struct Reader {
  FILE *f;
  size_t offset, remaining, used = 0, filled = 0, reads = 0, bytes = 0;
  std::array<uint8_t, 256> buffer{};
  bool Byte(uint8_t &v) {
    if (!remaining)
      return false;
    if (used == filled) {
      filled = std::min(remaining, buffer.size());
      Read(f, offset, buffer.data(), filled);
      offset += filled;
      used = 0;
      ++reads;
      bytes += filled;
    }
    v = buffer[used++];
    --remaining;
    return true;
  }
};
using Cache = FrameSampleStream<Reader, 96, 112>;
Cache *cache = nullptr;
struct Workspace {
  Reader color, alpha;
  Cache rows;
  Workspace(FILE *f, size_t off, size_t c, size_t a)
      : color{f, off, c}, alpha{f, off + c, a}, rows(color, alpha) {}
};
#define LV_RESULT_INVALID 0
#define LV_DRAW_SW_RGB565_BLEND_NORMAL_TO_RGB565_WITH_MASK(dsc) 0
template <class T> T *drawbuf_next_row(T *p, int stride) {
  return reinterpret_cast<T *>(
      reinterpret_cast<typename std::conditional<
          std::is_const<T>::value, const uint8_t, uint8_t>::type *>(p) +
      stride);
}
// PINNED_LVGL_CODE
int main(int argc, char **argv) {
  try {
    Require(argc == 2);
    FILE *f = fopen(argv[1], "rb");
    Require(f);
    setvbuf(f, nullptr, _IONBF, 0);
    Require(!fseek(f, 0, SEEK_END));
    long actual = ftell(f);
    Require(actual >= 32 && actual <= 8 * 1024 * 1024);
    uint8_t h[32];
    Read(f, 0, h, 32);
    size_t count = U16(h + 14) * 4, size = U32(h + 16), table = U32(h + 20);
    Require(!memcmp(h, "WHALE02\0", 8) && U16(h + 8) == 96 &&
            U16(h + 10) == 112 && h[12] == 5 && h[13] == 4 && count > 0 &&
            count <= 400 && table == count * 8 && size == size_t(actual) &&
            size >= 32 + table);
    size_t comparisons = 0, pixels = 0, read_bytes = 0, read_calls = 0;
    for (size_t frame = 0; frame < count; ++frame) {
      uint8_t e[8], p[4];
      Read(f, 32 + frame * 8, e, 8);
      size_t off = U32(e), len = U32(e + 4);
      Require(off >= 32 + table && off <= size && len >= 5 &&
              len <= size - off);
      Read(f, off, p, 4);
      size_t cb = U32(p);
      Require(cb > 0 && cb < len - 4);
      std::array<uint16_t, 96 * 112> rgb{};
      std::array<uint8_t, 96 * 112> alpha{};
      Reader ref{f, off, len};
      Require(DecodeAlphaFrame(ref, rgb.data(), alpha.data(), 96 * 112));
      std::array<uint8_t, 96 * 112 * 3> planar{};
      memcpy(planar.data(), rgb.data(), rgb.size() * 2);
      memcpy(planar.data() + rgb.size() * 2, alpha.data(), alpha.size());
      for (lv_point_t pivot :
           {lv_point_t{0, 0}, lv_point_t{48, 56}, lv_point_t{17, 39}}) {
        Draw draw{384, 384, pivot};
        int left = -pivot.x / 2, top = -pivot.y / 2;
        // Exact transform calls made by a clipped four-row strip renderer, plus
        // adversarial single-row/odd-height chunks. Every call retains global
        // coords.
        for (int chunk : {1, 4, 7, 168})
          for (int clip : {0, 1, 13}) {
            lv_area_t full{left + clip, top + clip, left + 143 - clip,
                           top + 167 - clip};
            Workspace workspace(f, off + 4, cb, len - 4 - cb);
            cache = &workspace.rows;
            for (int y = full.y1; y <= full.y2; y += chunk) {
              lv_area_t area{full.x1, y, full.x2,
                             std::min(full.y2, y + chunk - 1)};
              size_t n = (area.x2 - area.x1 + 1) * (area.y2 - area.y1 + 1);
              std::vector<uint16_t> expected(n), got(n);
              Render(&area, &draw, planar.data(), false, expected.data());
              Render(&area, &draw, nullptr, true, got.data());
              Require(expected == got);
              ++comparisons;
              pixels += n;
            }
            Require(workspace.rows.Finish());
            read_bytes += workspace.color.bytes + workspace.alpha.bytes;
            read_calls += workspace.color.reads + workspace.alpha.reads;
          }
      }
    }
    fclose(f);
    printf("{\"frames_verified\":%zu,\"transform_calls_compared\":%zu,"
           "\"composited_pixels_compared\":%zu,\"equal\":true,\"workspace_"
           "sizeof_host_bytes\":%zu,\"two_source_rows_bytes\":576,\"transform_"
           "row_output_bytes\":432,\"stream_payload_bytes_read\":%zu,\"stream_"
           "read_calls\":%zu}\n",
           count, comparisons, pixels, sizeof(Workspace), read_bytes,
           read_calls);
    return 0;
  } catch (const std::exception &e) {
    fprintf(stderr, "%s\n", e.what());
    return 1;
  }
}

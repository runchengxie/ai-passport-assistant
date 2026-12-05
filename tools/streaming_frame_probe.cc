// Host experiment only. Build with -I firmware/main/local_terminal.
#include "frame_rle.h"
#include "frame_rle_stream.h"
#include <array>
#include <cstdio>
#include <cstring>
#include <stdexcept>
#include <string>

namespace {
constexpr size_t kWidth = 96, kHeight = 112, kPixels = kWidth * kHeight;
uint32_t U32(const uint8_t *p) {
  return p[0] | uint32_t(p[1]) << 8 | uint32_t(p[2]) << 16 |
         uint32_t(p[3]) << 24;
}
uint16_t U16(const uint8_t *p) { return p[0] | uint16_t(p[1]) << 8; }
void Require(bool ok, const char *error) {
  if (!ok)
    throw std::runtime_error(error);
}
void ReadAt(FILE *file, size_t offset, void *output, size_t count) {
  Require(std::fseek(file, static_cast<long>(offset), SEEK_SET) == 0 &&
              std::fread(output, 1, count, file) == count,
          "pack read failed");
}
struct Reader {
  FILE *file;
  size_t offset, remaining;
  std::array<uint8_t, 256> buffer{};
  size_t used = 0, filled = 0, bytes_read = 0, reads = 0;
  bool failed = false;
  Reader(FILE *f, size_t start, size_t length)
      : file(f), offset(start), remaining(length) {}
  bool Byte(uint8_t &value) {
    if (!remaining || failed)
      return false;
    if (used == filled) {
      filled = remaining < buffer.size() ? remaining : buffer.size();
      if (std::fseek(file, static_cast<long>(offset), SEEK_SET) != 0 ||
          std::fread(buffer.data(), 1, filled, file) != filled) {
        failed = true;
        return false;
      }
      ++reads;
      bytes_read += filled;
      offset += filled;
      used = 0;
    }
    value = buffer[used++];
    --remaining;
    return true;
  }
};
struct Workspace {
  Reader colors, alpha;
  FrameRleCursor<Reader, uint16_t> color_cursor;
  FrameRleCursor<Reader, uint8_t> alpha_cursor;
  std::array<uint16_t, kWidth> rgb_row{};
  std::array<uint8_t, kWidth> alpha_row{};
  Workspace(FILE *f, size_t offset, size_t color_bytes, size_t alpha_bytes)
      : colors(f, offset, color_bytes),
        alpha(f, offset + color_bytes, alpha_bytes),
        color_cursor(colors, kPixels), alpha_cursor(alpha, kPixels) {}
};
struct File {
  FILE *handle;
  explicit File(const char *path, const char *mode)
      : handle(std::fopen(path, mode)) {
    Require(handle != nullptr, "cannot open file (output must not exist)");
    std::setvbuf(handle, nullptr, _IONBF, 0);
  }
  ~File() { std::fclose(handle); }
};
} // namespace
int main(int argc, char **argv) {
  try {
    Require(argc == 5 && std::strcmp(argv[1], "--pack") == 0 &&
                std::strcmp(argv[3], "--output") == 0,
            "usage: streaming_frame_probe --pack ORIGINAL_WHALE_PACK --output "
            "NEW_REPORT.json");
    File pack(argv[2], "rb");
    Require(std::fseek(pack.handle, 0, SEEK_END) == 0, "pack seek failed");
    const long actual_size = std::ftell(pack.handle);
    Require(actual_size >= 32, "short pack");
    uint8_t header[32];
    ReadAt(pack.handle, 0, header, sizeof(header));
    const size_t frames = U16(header + 14), size = U32(header + 16),
                 table = U32(header + 20);
    Require(std::memcmp(header, "WHALE02\0", 8) == 0 &&
                U16(header + 8) == kWidth && U16(header + 10) == kHeight &&
                header[12] == 5 && header[13] == 4 && frames > 0 &&
                frames <= 100 && table == frames * 4 * 8 &&
                size == static_cast<size_t>(actual_size) && size >= 32 + table,
            "invalid WHALE02 header");
    size_t read_bytes = 0, read_calls = 0;
    for (size_t frame = 0; frame < frames * 4; ++frame) {
      uint8_t entry[8];
      ReadAt(pack.handle, 32 + frame * 8, entry, sizeof(entry));
      const size_t offset = U32(entry), length = U32(entry + 4);
      Require(offset >= 32 + table && offset <= size && length >= 5 &&
                  length <= kPixels * 4 && length <= size - offset,
              "invalid frame entry");
      uint8_t prefix[4];
      ReadAt(pack.handle, offset, prefix, sizeof(prefix));
      const size_t color_bytes = U32(prefix);
      Require(color_bytes > 0 && color_bytes <= kPixels * 3 &&
                  color_bytes < length - 4,
              "invalid color length");
      // Baseline arrays exist only for host comparison; excluded from Workspace
      // sizeof.
      std::array<uint16_t, kPixels> baseline_rgb{};
      std::array<uint8_t, kPixels> baseline_alpha{};
      Reader baseline(pack.handle, offset, length);
      Require(DecodeAlphaFrame(baseline, baseline_rgb.data(),
                               baseline_alpha.data(), kPixels) &&
                  !baseline.failed,
              "production decoder rejected frame");
      Workspace workspace(pack.handle, offset + 4, color_bytes,
                          length - 4 - color_bytes);
      for (size_t y = 0; y < kHeight; ++y) {
        Require(
            workspace.color_cursor.Read(workspace.rgb_row.data(), kWidth) &&
                workspace.alpha_cursor.Read(workspace.alpha_row.data(), kWidth),
            "streaming decoder rejected row");
        Require(
            std::memcmp(workspace.rgb_row.data(),
                        baseline_rgb.data() + y * kWidth, kWidth * 2) == 0 &&
                std::memcmp(workspace.alpha_row.data(),
                            baseline_alpha.data() + y * kWidth, kWidth) == 0,
            "row differs from production");
      }
      Require(workspace.color_cursor.Finish() &&
                  workspace.alpha_cursor.Finish() && !workspace.colors.failed &&
                  !workspace.alpha.failed,
              "invalid stream tail");
      read_bytes += workspace.colors.bytes_read + workspace.alpha.bytes_read;
      read_calls += workspace.colors.reads + workspace.alpha.reads;
    }
    File report(argv[4], "wx");
    const int written = std::fprintf(
        report.handle,
        "{\n  \"frames_verified\": %zu,\n  \"rows_verified\": %zu,\n"
        "  \"rgb565_a8_equal\": true,\n  "
        "\"stream_workspace_sizeof_host_bytes\": %zu,\n"
        "  \"source_frame_bytes\": %zu,\n  \"reader_chunk_bytes\": 256,\n"
        "  \"stream_payload_bytes_read\": %zu,\n  "
        "\"stream_payload_read_calls\": %zu,\n"
        "  \"scope\": \"Host decode equality only; workspace includes two "
        "bounded readers, cursors and one planar RGB565+A8 row. Host ABI "
        "sizeof excludes reference arrays, FILE internals, stack call frames "
        "and pack metadata. Read counters exclude header/index/prefix and "
        "baseline reads. No production integration, LVGL pixel parity, target "
        "RAM, CPU, FPS or power claim. Pinned LVGL get_area at scale384 does "
        "not preserve global transform semantics; an adapter requires separate "
        "rendered-pixel validation.\"\n}\n",
        frames * 4, frames * 4 * kHeight, sizeof(Workspace), kPixels * 3,
        read_bytes, read_calls);
    Require(written > 0 && std::fflush(report.handle) == 0,
            "report write failed");
    return 0;
  } catch (const std::exception &error) {
    std::fprintf(stderr, "%s\n", error.what());
    return 1;
  }
}

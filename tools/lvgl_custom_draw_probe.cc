// Actual pinned-LVGL experiment. No opaque pixel buffer and no vendor edits.
#include "lvgl.h"
#include "src/draw/lv_draw_private.h"
#include "src/draw/lv_image_decoder_private.h"
#include <cassert>
#include <cstdio>
#include <cstring>

static lv_image_dsc_t source{};
static const uint8_t encoded_marker[] = {
    0x42}; // actual proprietary payload, never pixel storage
static unsigned opens, draws, closes, flushes;
static bool reject_open;
static uint16_t screen[16 * 16]{};
static lv_result_t info(lv_image_decoder_t *, lv_image_decoder_dsc_t *d,
                        lv_image_header_t *h) {
  if (d->src != &source)
    return LV_RESULT_INVALID;
  *h = source.header;
  return LV_RESULT_OK;
}
static lv_result_t open(lv_image_decoder_t *, lv_image_decoder_dsc_t *d) {
  ++opens;
  assert(d->src == &source);
  assert(!d->decoded);
  return reject_open ? LV_RESULT_INVALID : LV_RESULT_OK;
}
static void close(lv_image_decoder_t *, lv_image_decoder_dsc_t *d) {
  assert(!d->decoded);
  ++closes;
}
static void draw(lv_layer_t *layer, const lv_image_decoder_dsc_t *d,
                 const lv_area_t *, const lv_draw_image_dsc_t *image,
                 const lv_area_t *clip) {
  ++draws;
  assert(!d->decoded);
  // Fill descriptors copy value data into LVGL tasks (OS_NONE runs
  // synchronously). An image descriptor would instead retain a pointer to its
  // pixel storage.
  lv_draw_fill_dsc_t fill;
  lv_draw_fill_dsc_init(&fill);
  fill.color = lv_color_hex(0xff0000);
  fill.opa = image->opa;
  lv_draw_fill(layer, &fill, clip);
  fill.color = lv_color_hex(
      0x0000ff); // independent local descriptor after task submission
}
static void flush(lv_display_t *display, const lv_area_t *area,
                  uint8_t *bytes) {
  ++flushes;
  const uint16_t *p = reinterpret_cast<const uint16_t *>(bytes);
  for (int y = area->y1; y <= area->y2; ++y)
    for (int x = area->x1; x <= area->x2; ++x)
      screen[y * 16 + x] = *p++;
  lv_display_flush_ready(display);
}
int main() {
  lv_init();
  auto *display = lv_display_create(16, 16);
  lv_display_set_color_format(display, LV_COLOR_FORMAT_RGB565);
  static uint16_t buffer[16 * 4];
  lv_display_set_buffers(display, buffer, nullptr, sizeof(buffer),
                         LV_DISPLAY_RENDER_MODE_PARTIAL);
  lv_display_set_flush_cb(display, flush);
  auto *decoder = lv_image_decoder_create();
  lv_image_decoder_set_info_cb(decoder, info);
  lv_image_decoder_set_open_cb(decoder, open);
  lv_image_decoder_set_close_cb(decoder, close);
  decoder->custom_draw_cb =
      draw; // pinned private API: there is no public setter
  source.header.magic = LV_IMAGE_HEADER_MAGIC;
  source.header.cf = LV_COLOR_FORMAT_PROPRIETARY_START;
  source.header.flags = LV_IMAGE_FLAGS_CUSTOM_DRAW;
  source.header.w = 8;
  source.header.h = 8;
  source.data = encoded_marker;
  source.data_size = sizeof(encoded_marker);
  auto *root = lv_screen_active();
  lv_obj_set_style_bg_color(root, lv_color_black(), 0);
  auto *image = lv_image_create(root);
  lv_image_set_src(image, &source);
  lv_obj_set_pos(image, 4, 4);
  lv_refr_now(display);
  assert(opens && draws && opens == draws && closes == opens && flushes);
  for (int y = 0; y < 16; ++y)
    for (int x = 0; x < 16; ++x)
      assert(screen[y * 16 + x] ==
             ((x >= 4 && x < 12 && y >= 4 && y < 12) ? 0xf800 : 0));
  lv_image_set_scale(image, 384);
  lv_obj_invalidate(root);
  lv_refr_now(display);
  uint16_t custom_scaled[16 * 16];
  std::memcpy(custom_scaled, screen, sizeof(screen));
  lv_obj_delete(image);
  static uint16_t red[64];
  for (auto &pixel : red)
    pixel = 0xf800;
  lv_image_dsc_t reference{};
  reference.header.magic = LV_IMAGE_HEADER_MAGIC;
  reference.header.cf = LV_COLOR_FORMAT_RGB565;
  reference.header.w = 8;
  reference.header.h = 8;
  reference.header.stride = 16;
  reference.data_size = sizeof(red);
  reference.data = reinterpret_cast<uint8_t *>(red);
  image = lv_image_create(root);
  lv_image_set_src(image, &reference);
  lv_obj_set_pos(image, 4, 4);
  lv_image_set_scale(image, 384);
  lv_obj_invalidate(root);
  lv_refr_now(display);
  unsigned scaled_mismatches = 0;
  for (unsigned i = 0; i < 16 * 16; ++i)
    scaled_mismatches += custom_scaled[i] != screen[i];
  // This is a known integration rejection gate, not a passing pixel-equivalence
  // claim.
  assert(scaled_mismatches > 0);
  uint16_t stock_scaled[16 * 16];
  std::memcpy(stock_scaled, screen, sizeof(screen));
  lv_obj_delete(image);
  // Alternative: expose final extent, leave LVGL scale at256, retain original
  // transform privately in the renderer. Here solid fill isolates dispatch
  // only.
  source.header.w = 12;
  source.header.h = 12;
  image = lv_image_create(root);
  lv_image_set_src(image, &source);
  lv_obj_set_pos(image, 2, 2);
  lv_obj_invalidate(root);
  lv_refr_now(display);
  unsigned prepared_extent_mismatches = 0;
  for (unsigned i = 0; i < 16 * 16; ++i)
    prepared_extent_mismatches += stock_scaled[i] != screen[i];
  assert(prepared_extent_mismatches == 0);
  lv_obj_delete(image);
  source.header.w = 8;
  source.header.h = 8;
  image = lv_image_create(root);
  lv_image_set_src(image, &source);
  lv_obj_set_pos(image, 4, 4);
  const auto before = draws;
  // Failed decoder opens must not invoke a stock decoder/pixel path.
  reject_open = true;
  lv_obj_invalidate(image);
  lv_refr_now(display);
  assert(draws == before);
  for (auto pixel : screen)
    assert(pixel == 0); // failed open leaves only cleared background
  reject_open = false;
  lv_obj_delete(image);
  lv_refr_now(display);
  assert(draws == before);
  // A normal real RGB565 image remains handled by the built-in decoder/SW unit.
  static uint16_t green[4] = {0x07e0, 0x07e0, 0x07e0, 0x07e0};
  lv_image_dsc_t normal{};
  normal.header.magic = LV_IMAGE_HEADER_MAGIC;
  normal.header.cf = LV_COLOR_FORMAT_RGB565;
  normal.header.w = 2;
  normal.header.h = 2;
  normal.header.stride = 4;
  normal.data_size = sizeof(green);
  normal.data = reinterpret_cast<uint8_t *>(green);
  image = lv_image_create(root);
  lv_image_set_src(image, &normal);
  lv_obj_set_pos(image, 1, 1);
  lv_refr_now(display);
  assert(screen[1 * 16 + 1] == 0x07e0 && draws == before);
  lv_obj_delete(image);
  lv_image_decoder_delete(decoder);
  image = lv_image_create(root);
  lv_image_set_src(image, &source);
  lv_obj_set_pos(image, 4, 4);
  lv_obj_invalidate(root);
  lv_refr_now(display);
  for (auto pixel : screen)
    assert(pixel == 0);
  assert(draws == before);
  lv_obj_delete(image);
  // Missing registration stays blank; no software pixel task is queued.
  lv_display_delete(display);
  lv_deinit();
  std::printf("{\"opens\":%u,\"draws\":%u,\"closes\":%u,\"flushes\":%u,"
              "\"scaled_custom_vs_stock_mismatches\":%u,\"prepared_extent_"
              "mismatches\":%u}\n",
              opens, draws, closes, flushes, scaled_mismatches,
              prepared_extent_mismatches);
}

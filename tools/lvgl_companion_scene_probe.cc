// Same actual CompanionScene header in default and experimental builds.
#include "companion_scene.h"
#include <array>
#include <cassert>
#include <cstdio>
#include <fstream>
#include <iterator>
#include <vector>
std::vector<uint8_t> flash;
size_t source_allocations = 0, source_frees = 0;
static std::array<uint16_t, 240 * 320> screen;
static void flush(lv_display_t *display, const lv_area_t *area,
                  uint8_t *bytes) {
  auto *p = reinterpret_cast<const uint16_t *>(bytes);
  for (int y = area->y1; y <= area->y2; ++y)
    for (int x = area->x1; x <= area->x2; ++x)
      screen[y * 240 + x] = *p++;
  lv_display_flush_ready(display);
}
int main(int argc, char **argv) {
  assert(argc == 3);
  std::ifstream input(argv[1], std::ios::binary);
  flash.assign(0x200000, 0xff);
  flash.insert(flash.end(), std::istreambuf_iterator<char>(input), {});
  lv_init();
  auto *display = lv_display_create(240, 320);
  lv_display_set_color_format(display, LV_COLOR_FORMAT_RGB565);
  static uint16_t buffer[240 * 4];
  lv_display_set_buffers(display, buffer, nullptr, sizeof(buffer),
                         LV_DISPLAY_RENDER_MODE_PARTIAL);
  lv_display_set_flush_cb(display, flush);
  auto *root = lv_screen_active();
  lv_obj_set_style_bg_color(root, lv_color_hex(0x395d73), 0);
  FILE *output = fopen(argv[2], "wb");
  assert(output);
  size_t before;
  {
    CompanionScene scene(root, nullptr);
    before = source_allocations;
#if CONFIG_AI_PASSPORT_BOUNDED_RENDER_EXPERIMENT
    assert(before == 0);
#else
    assert(before == 1);
#endif
    for (auto phase : {CompanionPhase::Idle, CompanionPhase::Thinking,
                       CompanionPhase::Speaking, CompanionPhase::Error}) {
      scene.Set(phase, false);
      lv_obj_invalidate(root);
      lv_refr_now(display);
      assert(fwrite(screen.data(), 2, screen.size(), output) == screen.size());
    }
#if CONFIG_AI_PASSPORT_BOUNDED_RENDER_EXPERIMENT
    {
      CompanionScene second(root, nullptr);
      assert(source_allocations == 1);
    }
#endif
    scene.Visible(false);
    lv_obj_invalidate(root);
    lv_refr_now(display);
    scene.Visible(true);
    lv_obj_invalidate(root);
    lv_refr_now(display);
  }
#if CONFIG_AI_PASSPORT_BOUNDED_RENDER_EXPERIMENT
  auto tasks = bounded_whale::Statistics().tasks;
  lv_obj_invalidate(root);
  lv_refr_now(display);
  assert(bounded_whale::Statistics().tasks == tasks);
  {
    CompanionScene rebound(root, nullptr);
    assert(source_allocations == 1);
    lv_refr_now(display);
  }
#endif
  assert(source_frees == source_allocations);
  const auto cycle_allocations_before = source_allocations;
  constexpr unsigned lifecycle_cycles = 1000;
  const auto children_before = lv_obj_get_child_count(root);
  for (unsigned i = 0; i < lifecycle_cycles; ++i) {
    {
      CompanionScene cycle(root, nullptr);
      cycle.Visible(false);
      cycle.Set(CompanionPhase::Thinking, false);
      cycle.Visible(true);
      cycle.Set(CompanionPhase::Idle, false);
      cycle.Visible(false);
    }
    assert(source_frees == source_allocations);
    assert(lv_obj_get_child_count(root) == children_before);
  }
  const auto lifecycle_source_allocations =
      source_allocations - cycle_allocations_before;
#if CONFIG_AI_PASSPORT_BOUNDED_RENDER_EXPERIMENT
  assert(lifecycle_source_allocations == 0);
#else
  assert(lifecycle_source_allocations == lifecycle_cycles);
#endif
  fclose(output);
  lv_display_delete(display);
  lv_deinit();
#if CONFIG_AI_PASSPORT_BOUNDED_RENDER_EXPERIMENT
  assert(bounded_whale::Source() == nullptr);
#endif
  printf("{\"primary_source_allocations\":%zu,\"total_source_allocations\":%zu,"
         "\"lifecycle_cycles\":%u,\"lifecycle_source_allocations\":%zu}\n",
         before, source_allocations, lifecycle_cycles,
         lifecycle_source_allocations);
}

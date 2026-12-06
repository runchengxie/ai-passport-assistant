# Bounded whale renderer acceptance experiment

[简体中文](bounded-whale-renderer.zh-CN.md)

The default firmware keeps its 32,256-byte decoded source. The opt-in
`CONFIG_AI_PASSPORT_BOUNDED_RENDER_EXPERIMENT` now connects the real scene to a
synchronous proprietary-format draw unit. Host full-scene pixels match the stock
renderer; target memory, stack, timing and audio acceptance remain required.

The adapter keeps the original 96×112 dimensions, pivot and scale 384 in LVGL image
tasks, preserving native object clipping. It claims only its static descriptor;
ordinary images stay with the stock software unit. Its descriptor contains an
actual `FrameView` payload declared as a proprietary format, never a fake
RGB565A8 buffer. Unsupported rendering properties are claimed and blanked.

A single owner leases the descriptor and read-only backing store. Changes during
refresh or pending tasks are rejected; the scene keeps the old immutable frame
and retries. The descriptor survives scene deletion. Release clears the view
when tasks have drained; failed release leaves its stable partition reference
alive and prevents a new scene from taking that lease. A second simultaneous
scene uses the ordinary full source. LVGL deinitialization clears the adapter.
All calls require the existing display lock/sole LVGL owner.

The static workspace owns two 256-byte readers, two source rows and one 144-wide
RGB565+A8 output row. No output row is queued or allocated on the LVGL stack:
`lv_draw_sw_blend` consumes it synchronously. Validation streams one channel at a
time through a small stack reader/cursor. Each clipped task resets source cursors
and validates both complete streams before blending. Flash I/O failing during
the second sampling pass can leave earlier rows drawn; it aborts remaining rows
and increments the blank/error counter, without invoking a stock pixel reader.

Prevalidation and cursor resets reread Flash for every task. This is a substantial
CPU/I/O acceptance risk, not a demonstrated device performance improvement. The
experimental scene logs fixed numeric `BoundedWhale` counters every 50 active
ticks (roughly 10 seconds): tasks, blank/errors, rejected updates, workspace bytes,
total/max draw microseconds and backing-store bytes/reads. ESP uses
`esp_timer_get_time`; the host harness uses `steady_clock`. Counters include
validation and rendering, but not the scene's small index reads or logging cost.

The build requires exact LVGL 9.5.0, `LV_OS_NONE`, one software unit and no assembly
renderer. CMake rejects drift in seven transform/dispatch/blend/color sources
listed in `bounded_whale_pin.cmake`. Private APIs and checked unit registration
are intentional experimental dependencies. Checked registration handles initial
allocation failure, allowing the scene's ordinary source-buffer fallback.

## Host evidence

`tools/lvgl_custom_draw_probe.py` builds all 463 unmodified vendor C sources. Its
separate decoder experiment exposes the late-hook and transformed-custom-callback
clipping problems described in `deep-runtime-lab.md`.

`tools/lvgl_draw_unit_probe.py` links that actual library to the actual gated
adapter, compiled without exceptions/RTTI and with warnings as errors. For the
real 200-frame pack it compares 410 full scenes and 17,633,280 screen pixels exactly.
All frames use center pivot/full opacity and two on/offscreen positions. The first
frame also covers zero/asymmetric pivots and reduced image opacity. Synthetic
pytest cases repeat the matrix with 1/4/7-line display buffers. The test also checks
malformed streams, backing I/O failure, unsupported scaling, rejected updates
inside real draw events, initial unit allocation failure, stop and scene deletion.

The actual `CompanionScene` header is compiled in default and experimental forms:
four-mode screen dumps match exactly. A source allocation spy observes one 32,256
allocation normally and zero for the primary bounded scene. A second scene falls
back, all source allocations are freed, and a new scene can reacquire the lease.
These are host allocation/lifecycle observations, not target heap savings.

Reports retain source, vendor tree, library, config and pack hashes, host timing,
static workspace size and compiler stack-usage files under the task's external
experiment directory. Host workspace/stack sizes are not C3 measurements.

## C3 build evidence

Both configurations compiled from the same source revision with the normal WakeNet model and diagnostics off:

| Configuration | Application bytes | Linked DRAM reported by ESP-IDF |
|---|---:|---:|
| Ordinary, experiment off | 2,350,752 | 107,734 |
| Bounded experiment on | 2,355,696 | 109,486 |

The experimental module's data/BSS symbols total 1,750 bytes (the whole linked DRAM difference is 1,752 bytes with alignment). This is static reservation, not runtime heap. The 32,256-byte full source allocation is omitted only after the primary scene successfully acquires the adapter; unavailable adapters and second scenes use the fallback. Actual free-heap gain must still be measured on hardware. Assets remain identical and no partition change is needed.

The RISC-V build exposed a host/target `int32_t` template mismatch; explicit signed 32-bit strip arithmetic fixed it and the full pixel matrix stayed equal. C3 compiler frames are 272 bytes for dispatch and 320 bytes for each channel-validation function. These are individual frames, not a complete call-chain bound or runtime stack high-water mark. Physical draw time, Flash I/O load, visual output and audio concurrency remain unaccepted; the experiment stays off by default.

## Reproduction and acceptance

First run the custom-draw tool with `--lvgl` and a new `--output-dir`. Run the
unit tool with the same `--lvgl`, that directory as `--library-dir`, the real pack
as `--pack`, and a new output directory. Set `LVGL_DRAW_UNIT_PROBE_BINARY` and
`LVGL_CUSTOM_DRAW_PROBE_BINARY` for the optional actual-LVGL pytest cases.

Build the standalone C3 variant with the experimental option explicitly enabled.
Record C3 static stack usage, actual LVGL/audio stack minima, heap/largest block,
max draw duration, CPU shares and I/O counters during animation and voice traffic.
Verify the transparent whale, all scene modes, interruptions, deletion/recreation
and asset failure. Keep the option off by default until this evidence passes
independent review; no partition or asset rewrite is needed for the adapter.

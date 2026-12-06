# Renderer dispatch investigation plan

1. Inspect pinned software-hook placement and custom decoder dispatch/lifetime.
2. Add isolated fresh invalid-x, invalid-y, and in-bounds read-after-Finish cache assertions.
3. Build a headless actual-LVGL custom decoder experiment; exercise ordinary fallback, clipping, decoder close, queued descriptor ownership and scene deletion.
4. Record hashes, host tests and precise remaining target/transform gates; keep production unchanged.

Completed: isolated cache guards; actual463-source LVGL build; unscaled clipping,
failed-open blanking, missing-registration blanking, deletion, stock fallback,
naive-scale rejection (80 differences) and prepared-extent geometry (zero).
Full suite359 passed/8 skipped before final harness assertions; vendor83 tests
OK/27 skipped. No production activation, full whale dispatch or target claim.

Next: private synchronous draw-unit ownership with proprietary format and
original-transform metadata, exact full whale/pivot/alpha tests, then target gates.

Completed continuation: dedicated checked proprietary draw unit; original native
geometry and pinned strip partition; static cache/output-row workspace; gated
CMake/Kconfig and actual scene/Flash view path; single-owner lease/retry/release;
checked initial unit allocation, stop/deinit; timing/I/O counters. Actual pack:
200 frames,410 scenes,17,633,280 pixels equal. Actual scene default/opt-in four-mode
outputs equal; primary full-source allocation1 vs0 on host, safe second-scene
fallback and deletion/rebind. C3 build/review and physical acceptance belong to
the parent integration task; default remains off.

Coordinator integration validation: exact-source 4135f4d C3 linked builds passed both ON and OFF. App bytes2,355,696/2,350,752; linkedDRAM109,486/107,734. Static module data/BSS symbols1,750bytes. A first C3 build failed on host/target integer template mismatch; explicitint32_t fix was independently re-reviewed, actual C3 TU and full linked build then passed. Main was unchanged since merged70170d9. Final full host suite422passed without skips, vendor83run/27skipped; fresh review has no remaining findings. Experiment stays defaultoff and has not been installed on the device; physical acceptance remains pending.

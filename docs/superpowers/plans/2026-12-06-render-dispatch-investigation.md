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

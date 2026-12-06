# Bounded renderer adapter plan

> Execute natively, final independent review before integration.

**Goal:** Replace exception-dependent experimental sampling with a target-compatible checked cache, then safely integrate through the pinned software-image hook.
**Architecture:** Two-row RGB565+A8 stream cache; reset per draw fragment; retain pinned integer transform and blend semantics.
**Tech Stack:** C++23 without exceptions, LVGL9.5.0, ESP-IDF6.1.1.
**Spec:** docs/superpowers/specs/2026-12-06-bounded-render-device-design.md

## Review focus

Malformed/trailing streams, out-of-window coordinates, sticky errors, cursor ownership, no OOB fallback on opaque tokens, exact clipped/pivot pixels, and clear separation of compile/host/target evidence.

- [x] Failing checked-cache tests; implement frame_sample_cache.h without exceptions.
- [x] Run the pinned differential experiment using the checked cache, including malformed inputs and C3 compilation.
- [ ] Integrate Flash frame views and full LVGL hook/decoder lifecycle only after all stock draw paths are controlled; keep opt-in until target acceptance.
- [ ] Review, current-base checks/PR integration, retained evidence and task-only cleanup.

Ruling: retain the full production source buffer until hook and target gates pass — a tiny opaque token must never reach a stock pixel-read path; costs retaining32,256 bytes in the current normal firmware.

Checked cache tests:18 targeted tests passed with the generated pinned binary;200frames/154,848,000 composed pixels equal. Host workspace1280 bytes; C3 no-exceptions template instantiation with stub reader produced1188-byte workspace declarations. No production renderer activation or target heap/CPU claim.

Final review: no critical/important findings. Final: minor (deferred): fresh-cache x==Width/y==Height tests and an independent in-bounds read-after-Finish assertion are not yet isolated; current invalid-x assertion follows Finish. Code checks these guards; clipped-pixel/malformed-stream cases pass.

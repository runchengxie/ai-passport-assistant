# Standalone terminal implementation plan

> Execution: native, continuing the owner's delegated B1 approach. Use executing-plans and test-driven-development; request one independent whole-branch review.

**Goal:** Deliver a separate local application implementation and reclaim animation padding without altering physical partitions.
**Architecture:** A host-testable TurnController owns product phases; a local Application facade adapts it to Board/AudioService/Protocol. Independent source selection excludes vendor application services. A versioned bounded locator selects the existing animation decoder's data offset.
**Tech Stack:** C++23, ESP-IDF 6.1.1, ESP-SR 2.4.7, ESP32-C3, LVGL, Opus, Python.
**Spec:** docs/superpowers/specs/2026-12-05-standalone-terminal-design.md

## Global constraints

No flashing, paid calls, partition moves or production changes. Preserve legacy variants and backend protocol, alpha animations and NVS settings. Keep generated artifacts under DATA_ROOT/ai-passport in the task namespace.

## Review focus

- Cancel during asynchronous connect must reject stale completion and limit worker allocations.
- Ordered TTS start/audio/stop must survive callback scheduling and wait for playback drain.
- Bounded callback overflow, network loss, send/hello failure must recover without stale playback/upload.
- Compact locator corruption and legacy inputs must never cause out-of-partition reads.
- No vendor activation, OTA/MCP/MQTT or silent NVS erasure in the standalone entry point.

### Task 1: Independent controller and application

Files: local_terminal/turn_controller.h, bounded_queue.h, runtime.*, main.cc; application.h dispatch; CMake/Kconfig/config.json; tests/test_standalone_terminal.py.
- [x] Write failing compiled controller tests for connect/cancel/stale completion, manual submit, TTS ordering, drain, repeated cycles and queue capacity/order.
- [x] Implement controller and bounded callback adapter, local runtime/entry point and explicit variant/source selection.
- [x] Compile runtime against host service doubles to exercise production handlers and deterministic late callbacks; run focused tests.

### Task 2: Compact assets

Files: tools/companion_pack.py, build_firmware.py, companion_frames.h; tests/test_companion_assets.py.
- [x] Write failing legacy/compact locator and overflow/truncation tests using the production frame decoder.
- [x] Implement bounded versioned locator, legacy fallback and standalone-only default compact packing.
- [x] Verify actual pack preservation, partition bounds and recovered bytes.

### Task 3: Validate and integrate

- [x] Run full host/vendor tests and formatting; build stable and standalone button/WakeNet with the pinned toolchain; inspect sizes and excluded symbols.
- [x] Document measured build data and outstanding physical acceptance in English/Chinese; retain artifact/source/configuration hashes.
- [ ] Independent review and fixes, current-target validation, PR/checks/merge and task-only cleanup under standing authorization.

## Execution ledger

- Starting revision: 61cb80ca2fbcaba37053b85462b5c44cef4e209c (merged PR #10).
- No new serial device is currently present in /dev/serial/by-id; no device writes are authorized in this phase.

- Baseline host suite: 200 passed. Vendor suite exposed an existing failure from PR #10: a model option was embedded in board config. Fix by passing the model through the canonical --wake-word option, and add vendor tests to CI; the prior phase's vendor-pass statement was inaccurate.
- Ruling: explicit Submitting phase waits for all in-flight Opus encoding before sending listen-stop; capture packet generations discard cancelled-turn encoder output. This closes a lifecycle gap during extraction rather than retaining stale-audio behavior.

- Final host suite: 213 passed. Vendor suite: 83 run / 27 skipped / successful. All three final pinned builds passed with matching source snapshots; excluded vendor source/symbol groups and single app_main verified.
- Actual asset check: all 200 frames per variant match the expected source RGB565+A8 bytes. Compact padding recovery: 752 KiB button / 628 KiB WakeNet; partition table unchanged.
- Independent review: one Important button-order finding; regression reproduced unintended deferred action, fixed by main-task dispatch. Additional capture-destructor reentry and stale wake regressions were RED→GREEN; no deferred review findings.
- Ruling: cancellation replaces the transport to isolate stale packets without changing the wire protocol. Connection-local conversation history restarts after cancel/failure; successful-turn continuity and persistent memory are preserved. This tradeoff is visible in the user guide.

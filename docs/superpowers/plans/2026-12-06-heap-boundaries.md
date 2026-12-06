# Recording Heap Boundaries Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans to implement this single diagnostic task; coordinate target builds and device access with the owning agent.

**Goal:** Locate the first observed heap integrity failure around standalone C3 recording transitions.

**Architecture:** Add a default-off inline check helper, explicit fixed-stage call sites and host tests compiling actual production methods with SDK stubs. Abort on a failed check before executing the next operation.

**Tech Stack:** ESP-IDF 6.1.1 C++, Kconfig, Python pytest and host g++.

**Spec:** `docs/superpowers/specs/2026-12-06-heap-boundaries-design.md`

## Constraints and review focus

- Instrumentation only; preserve existing lifecycle, locking and return paths.
- No new board variant, device actions, credentials or service changes.
- Off and unsupported-target builds must not link diagnostics.
- Failed checks must prevent later operation execution, including model destruction.
- Print only fixed stages/labels; avoid allocating diagnostic buffers.
- Concurrency and diagnostic timing mean a failing boundary does not identify the corrupting writer.
- Target build and hardware checks remain separate from host tests.

## Task: diagnostic boundary checks

- [x] Add failing `tests/test_heap_boundaries.py` host tests for production StartCapture, StartAudio and WakeNet lifecycle methods, including checks-off and injected failure at every check.
- [x] Run tests and confirm they fail because stage checks are absent.
- [x] Add `firmware/main/local_terminal/heap_checks.h`, the Kconfig gate, and call sites in runtime and WakeNet source.
- [x] Run the host tests, complete pytest suite and vendor build-script tests; report unavailable checks.
- [x] Inspect focused diff and compile gating; commit with existing noreply identity. Coordinator reviews and owns target build, installation and integration.


## Candidate host validation

The initial enabled-boundary tests failed because production methods emitted no stage events; diagnostics-off originals passed. After instrumentation, all 10 diagnostic tests pass, exercising 26 normal boundaries and injected failure at each boundary, no-SDK disabled builds, and rejected non-standalone/non-C3/USB configurations.

Vendor build-script unittest discovery: 83 tests, OK, 27 skipped for absent upstream multi-board fixtures. Full pytest in the restricted sandbox: 333 passed, 8 skipped, 24 failed; localhost socket creation/binding is unavailable. Failures cover `test_auth`, `test_correlated_turns`, `test_device_simulator`, `test_endpointing`, `test_performance_report`, `test_session`, `test_usb_bridge`, and `test_voice_stress`. The coordinator will rerun with localhost permission; this is not a green full-suite claim.

C++ formatting checks passed for the new header, runtime, and modified WakeNet lifecycle range. `git diff --check` passed. No target build or hardware validation was performed by this implementation worker.

## Coordinator validation

With localhost permission, the full suite passed: 357 passed, 8 skipped. The ESP32-C3 standalone WakeNet diagnostic target compiled with `CONFIG_LOCAL_HEAP_CHECKS=y` and LIGHT heap poisoning; the resulting sdkconfig was checked. Size/component reports and compact assets are retained externally. This is diagnostic instrumentation, not a demonstrated corruption fix. No device write has been performed for this candidate. Independent review found no critical code issue; marker-order wording and exact-format assertions were corrected before integration.

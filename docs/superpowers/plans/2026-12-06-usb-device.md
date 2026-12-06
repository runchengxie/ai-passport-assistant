# USB device implementation plan

> Execute natively using executing-plans; independent final review.

**Goal:** An opt-in C3 USB voice transport using the existing host bridge and conversation state machine.
**Architecture:** Shared worker-owned driver lifetime; bounded nonblocking producer queue; existing WebsocketProtocol message validation reused behind an optional USB stream.
**Tech Stack:** ESP-IDF6.1.1, C++23, existing Python bridge.
**Spec:** docs/superpowers/specs/2026-12-06-usb-device-design.md

## Review focus

Callback detachment before protocol destruction; no USB waits on main/audio tasks; partial writes and deadlines; bounded queue; driver lease across fast close/reopen; honest USB readiness and unchanged Wi-Fi behavior.

- [x] Write failing tests for queue/lifecycle/partial writes; implement local_terminal/usb_serial_link.{h,cc}.
- [x] Integrate optional stream in protocols/websocket_protocol.*, dedicated runtime readiness, localized USB label and menu, Kconfig/CMake/board variant.
- [x] Run actual worker host tests, full backend/vendor tests, format and both C3 builds; independent review and resolve important findings.
- [ ] Guarded offline hardware acceptance, document measured outcomes/open physical tests, current-base PR/merge and task cleanup.

Ruling: select a separate explicit USB experimental build initially — avoids ambiguous automatic failover and log/data mixing in the working Wi-Fi firmware; costs a deliberate flash when switching transport.

Final: fixed USB reconnect retaining an old backend session — test_fresh_device_hello_replaces_backend_session RED→GREEN; added nonce-envelope parity, old-link isolation, frame-write completion and initialization failure coverage. Full regression345 passed/8 external-render cases skipped before the final parity-only test. Vendor83 total/27 skipped passed. Sourcec9f729e is the target-build candidate. Initial USB target compile caught an LVGL enum type mismatch; corrected to LV_PART_MAIN and rebuilt.

Ruling: retain software acceptance separately from physical acceptance — no /dev/ttyACM0 is present and the owner was asked to reconnect; no backup/flash or claim of successful USB audio is made while absent.

Both C3 builds passed atc9f729e with source-byte verification and immutable artifacts: USB app2,175,936 bytes, Wi-Fi app2,350,336 bytes, assets4,062,178 bytes each. The USB build disables logs/network startup, so size difference is a configuration comparison, not a general optimization or runtime-memory claim. No device was present; no firmware was flashed or provider called.

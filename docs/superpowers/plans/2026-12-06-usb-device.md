# USB device implementation plan

> Execute natively using executing-plans; independent final review.

**Goal:** An opt-in C3 USB voice transport using the existing host bridge and conversation state machine.
**Architecture:** Shared worker-owned driver lifetime; bounded nonblocking producer queue; existing WebsocketProtocol message validation reused behind an optional USB stream.
**Tech Stack:** ESP-IDF6.1.1, C++23, existing Python bridge.
**Spec:** docs/superpowers/specs/2026-12-06-usb-device-design.md

## Review focus

Callback detachment before protocol destruction; no USB waits on main/audio tasks; partial writes and deadlines; bounded queue; driver lease across fast close/reopen; honest USB readiness and unchanged Wi-Fi behavior.

- [ ] Write failing tests for queue/lifecycle/partial writes; implement local_terminal/usb_serial_link.{h,cc}.
- [ ] Integrate optional stream in protocols/websocket_protocol.*, dedicated runtime readiness, localized USB label and menu, Kconfig/CMake/board variant.
- [ ] Run actual worker host tests, full backend/vendor tests, format and both C3 builds; independent review and resolve important findings.
- [ ] Guarded offline hardware acceptance, document measured outcomes/open physical tests, current-base PR/merge and task cleanup.

Ruling: select a separate explicit USB experimental build initially — avoids ambiguous automatic failover and log/data mixing in the working Wi-Fi firmware; costs a deliberate flash when switching transport.

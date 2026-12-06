# USB transport experiment implementation plan

> Execute natively in the isolated task worktree, then request an independent review.

**Goal:** A bounded cross-language wire foundation and runnable host USB bridge with offline end-to-end evidence.
**Architecture:** POSIX serial stream -> framed messages -> existing authenticated WebSocket server; portable C++ framing shared by the future C3 transport.
**Tech Stack:** Python3.12+, websockets15.0.1, POSIX termios, C++23.
**Spec:** docs/superpowers/specs/2026-12-06-usb-transport-design.md

## Constraints and review focus

No device write or existing service change for this experiment. Preserve message types, turn boundaries, bounded memory, partial writes and cancellation. Bad checksums/oversize/unknown kinds must recover to the next frame. Disconnect must close both directions without replay. Restore serial settings even on handshake failure. Never log credentials, transcript or audio.

- [x] Add failing fragmentation/corruption/bounds/cross-language tests in tests/test_usb_transport.py; implement backend/passport_assistant/usb_wire.py and firmware/main/local_terminal/usb_wire.h.
- [x] Add failing PTY+mock WebSocket roundtrip/closure tests in tests/test_usb_bridge.py; implement backend/passport_assistant/usb_bridge.py with explicit --port and --config.
- [x] Run full backend/vendor tests, portable C++ checks and independent review; document actual limits and runnable usage in bilingual docs/usb-transport*.
- [ ] Revalidate current main, create PR, merge passing reviewed result and clean up only this task.

Validation:338 backend/safety tests passed,8 external-render-artifact tests skipped;83 vendor tests completed with27 skipped.15 USB tests passed with loopback/PTY permission. Independent review resolved malformed UTF-8 and missing backpressure cases; final callback-count regression and frame-queue wording were corrected. No device firmware or backend deployment changed for USB.

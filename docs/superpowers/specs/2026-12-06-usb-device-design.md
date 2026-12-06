# USB device transport

Continue the owner's selected USB desktop approach from the merged wire/bridge experiment. Add an opt-in AI Passport C3 USB build, preserving the standard Wi-Fi build, partitions, identity, animation and current wake model. USB uses the existing backend JSON/Opus/turn-ID protocol through the host bridge; no token or device identity needs to cross USB.

## Ownership and timing

A USB link owns one shared state and one worker. The worker owns the installed driver, receive decoder, frame encoder and bounded transmit queue. Main/audio callers only enqueue, never wait on USB writes. Maximum8 queued messages and8192 aggregate payload bytes; each application message maximum4088 bytes inside a4096-byte wire payload. Driver RX/TX rings512 bytes each. A transmit deadline of500ms bounds a stalled host; reads wait at most10ms. Physical unplug or driver error fails the link and notifies the existing generation-safe runtime.

The worker retains shared state through exit, so destruction only disables callbacks and requests stop; no main-task join. Callback invocation and detachment share a short mutex. A global atomic driver lease prevents overlapping driver owners while an old worker finishes. A reconnect during teardown may fail safely; a later fresh attempt succeeds. No automatic turn replay.

The USB build disables the application console and bootloader logs; ROM startup noise is ignored by framing. Wi-Fi is not started in this build. Network prerequisites in the dedicated runtime become explicit USB mode readiness and skip device-stored URL/token validation (host still authenticates). Keep backend hello transport websocket because the bridge is the WebSocket client. Display says USB mode, not USB connected. Hide the Wi-Fi setup menu in this build.

## Limits

USB SOF presence means host attached, not that a bridge is open. Closing the host serial program without unplug may only be detected on subsequent bounded transmit failure or existing protocol inactivity timeout. Do not claim seamless fallback, host-open detection or unplug/replug acceptance without target tests. Damaged in-range frame length retains the documented bounded decoder recovery limit.

## Validation

Use deterministic tests of the actual queue/worker with SDK stubs, including short writes, stalled host, queue overflow, shutdown callback detachment and lease release. Build USB and unchanged Wi-Fi C3 variants with IDF6.1.1. Full backend/vendor regression and independent whole-branch review precede integration. Device installation requires fresh full backup/app-only verification; use a temporary offline mock backend for initial voice checks. Keep physical acceptance distinct from compilation.

## Review fix: session ownership

Every MCU link now wraps application messages in a binary `UL2` envelope:3-byte marker, original kind1/2, little-endian nonzero32-bit random link nonce, application bytes (maximum4088). Outer APU1 framing and CRC remain unchanged. MCU discards frames with a different nonce. On a fresh device hello the host finishes any currently written old frame, stops old download, closes the old authenticated WebSocket and creates a fresh backend session; retired non-hello uplink is ignored. This explicitly replaces the original assumption that USB driver teardown would close the host WebSocket. Reset/reopen and old-link isolation are covered by real bridge/backend PTY tests.

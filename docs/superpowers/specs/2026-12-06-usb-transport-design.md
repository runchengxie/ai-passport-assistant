# USB transport experiment

The owner requested advancing the previously proposed USB desktop transport alongside continued runtime optimization and custom wake-word investigation. Keep Wi-Fi and the current working wake model available.

## Approach

Use the C3 fixed USB Serial/JTAG CDC stream with a host bridge to the existing authenticated WebSocket backend. Native USB Audio/USB Ethernet requires capabilities this interface does not provide. A second cloud/backend protocol would duplicate turn lifecycle behavior; preserve existing JSON and binary messages instead.

First deliverable is a bounded, cross-language wire codec and an explicit POSIX serial bridge, exercised against a pseudoterminal and mock backend. This is an experimental transport foundation, not an installed USB voice firmware. Device integration follows only after firmware task ownership, exclusive USB driver use and log routing are validated.

## Contract

Wire: magic `00 41 50 55 31` (NUL + APU1), kind byte (1 UTF-8 JSON text, 2 binary), unsigned little-endian16 payload length, payload, little-endian CRC32 of kind/length/payload (IEEE). Maximum payload4096 bytes. Reject unknown kinds, oversize frames, checksum errors and invalid UTF-8. Ignore non-frame bytes to permit recovery from boot noise; application logs must be routed away from the data channel before device integration. CRC detects corruption, not authentication.

Preserve exact WebSocket message boundaries and bytes. Existing hello, request IDs, cancellation and endpointing messages pass through unchanged. No credential is transmitted over serial by the bridge. Credentials come from the designated server config and authorize the configured local backend connection. USB has physical-access trust; it is not an encrypted transport.

Explicit serial device selection; exclusive open; raw mode without reset/DTR toggling; attempt to restore termios and close on exit. Bounded4096-byte messages and finite write/send deadlines provide backpressure. Any serial EOF, WebSocket closure or timeout tears down both directions; no automatic replay or reconnection across turns. No unbounded queues, transcripts or audio files. No permanent service or model/config changes.

## Follow-up boundaries

Device production integration must serialize USB writes, avoid blocking audio/main tasks, suppress raw console logs, recover after unplug/replug without stale turns, preserve flashing/recovery, and quantify C3 heap/stack/throughput before selection in settings. The initial codec/header must be portable and contain no heap allocation. The current animation buffer and WakeNet model remain unchanged.

A damaged in-range payload length may delay recovery until enough bytes arrive; no incomplete-frame timeout is claimed in this first experiment.

# USB transport experiment

[简体中文](usb-transport.zh-CN.md)

The host bridge and portable wire codec are implemented and tested offline. **The installed device firmware does not yet send voice over USB.** Continue using Wi-Fi for normal conversations.

ESP32-C3's [fixed USB Serial/JTAG interface](https://docs.espressif.com/projects/esp-idf/en/stable/esp32c3/api-guides/usb-serial-jtag-console.html) supports bidirectional CDC serial; it cannot become a standard USB sound card or network adapter. The bridge carries the existing JSON and binary Opus messages to the existing authenticated backend.

## Host bridge

Requires Linux/POSIX, the existing Python environment and a firmware implementing the [wire contract](superpowers/specs/2026-12-06-usb-transport-design.md). Stop every serial monitor first. Opening exclusively prevents subsequent opens; it does not evict processes which already hold the port. Explicit device selection is required. No reset/modem-control commands are issued; opening a serial device can still have device/driver-specific effects.

```sh
PYTHONPATH=backend python -m passport_assistant.usb_bridge \
  --port /dev/ttyACM0 --config "$CONFIG_ROOT/projects/ai-passport-assistant/server.toml"
```

This command does not start a backend. It uses its configured bind address (loopback for wildcard binds), token and port. TLS uses the configured certificate as the trust anchor and requires a matching certificate identity. No token is sent to the serial device. No automatic reconnect, replay, transcript or audio persistence occurs. A stopped/failed link requires starting a new bridge/session.

Messages are limited to4096 bytes, serial reads to256 bytes, WebSocket receive queue high-water mark to4 frames, and each send/write operation to5 seconds. Partial writes are retried without duplicating bytes; disconnect, deadline or cancellation closes both directions and attempts to restore serial settings. Data corruption is checked with CRC32; CRC is not authentication. USB requires physical-access trust.

The bounded decoder discards boot noise and bad headers/checksums/UTF-8, but a damaged **in-range length** can hold subsequent bytes until the declared frame length is available. There is no incomplete-frame deadline; recovery is not guaranteed at the immediately following frame. Restarting the bridge resets parsing. Production device integration must explicitly address this failure policy. Application logs must not share the framed channel; noise recovery is not a log multiplexing design.

## Evidence

`tests/test_usb_transport.py` compares Python framing with the actual portable C++ header, including a4096-byte payload, fragmented input, corruption, oversize/unknown headers and malformed UTF-8. `tests/test_usb_bridge.py` uses pseudoterminals and temporary local servers to verify bidirectional messages, existing backend request IDs, cancellation, stale audio isolation, subsequent reply, handshake failure, unplug, partial writes, serial and WebSocket backpressure deadlines, cancellation and settings restoration. No provider API or real device is used.

The header is not selected by firmware CMake and adds no production Flash/RAM. Its fixed decoder storage is4108 bytes plus metadata; future device design must budget it, TX buffers, task stacks and queues rather than treating the host result as C3 memory evidence.

## Next device stage

Add an explicitly selected USB transport behind the existing Protocol interface. Give one worker ownership of the USB driver, one bounded TX policy, main-task-scheduled events and generation-safe disconnect handling. Route all console output away from the framed link and preserve flashing/recovery. Build the C3 variant, install only after a fresh verified backup, then measure throughput/latency/heap/stack and test60-second capture, long reply, cancellation and unplug/replug. Wi-Fi fallback should follow measured behavior; it must not replay an interrupted turn automatically.

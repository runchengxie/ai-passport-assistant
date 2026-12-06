# USB transport experiment

[简体中文](usb-transport.zh-CN.md)

An opt-in device USB build now implements the voice transport and compiles for ESP32-C3. **The owner's device now has the USB experiment installed after a fresh verified backup; physical voice acceptance is pending.** It is temporarily connected to an offline fixed-reply bridge. Normal live Wi-Fi operation requires restoring the retained previous application after testing.

ESP32-C3's [fixed USB Serial/JTAG interface](https://docs.espressif.com/projects/esp-idf/en/stable/esp32c3/api-guides/usb-serial-jtag-console.html) supports bidirectional CDC serial; it cannot become a standard USB sound card or network adapter. The bridge carries the existing JSON and binary Opus messages to the existing authenticated backend.

## Host bridge

Requires Linux/POSIX, the existing Python environment and a firmware implementing the [wire contract](superpowers/specs/2026-12-06-usb-transport-design.md). Stop every serial monitor first. Opening exclusively prevents subsequent opens; it does not evict processes which already hold the port. Explicit device selection is required. No reset/modem-control commands are issued; opening a serial device can still have device/driver-specific effects.

```sh
PYTHONPATH=backend python -m passport_assistant.usb_bridge \
  --port /dev/ttyACM0 --config "$CONFIG_ROOT/projects/ai-passport-assistant/server.toml"
```

This command does not start a backend. It uses its configured bind address (loopback for wildcard binds), token and port. TLS uses the configured certificate as the trust anchor and requires a matching certificate identity. No token is sent to the serial device. No automatic replay, transcript or audio persistence occurs. A fresh device hello explicitly creates a new backend session; a stopped bridge or host unplug still requires restarting the bridge.

Messages are limited to4096 bytes, serial reads to256 bytes, WebSocket receive queue high-water mark to4 frames, and each send/write operation to5 seconds. Partial writes are retried without duplicating bytes; disconnect, deadline or cancellation closes both directions and attempts to restore serial settings. Data corruption is checked with CRC32; CRC is not authentication. USB requires physical-access trust.

The bounded decoder discards boot noise and bad headers/checksums/UTF-8, but a damaged **in-range length** can hold subsequent bytes until the declared frame length is available. There is no incomplete-frame deadline; recovery is not guaranteed at the immediately following frame. Restarting the bridge resets parsing. Production device integration must explicitly address this failure policy. Application logs must not share the framed channel; noise recovery is not a log multiplexing design.

## Evidence

`tests/test_usb_transport.py` compares Python framing with the actual portable C++ header, including a4096-byte payload, fragmented input, corruption, oversize/unknown headers and malformed UTF-8. `tests/test_usb_bridge.py` uses pseudoterminals and temporary local servers to verify bidirectional messages, existing backend request IDs, cancellation, stale audio isolation, subsequent reply, handshake failure, unplug, partial writes, serial and WebSocket backpressure deadlines, cancellation and settings restoration. No provider API or real device is used.

The standard Wi-Fi variant does not select the USB driver. The USB variant has a6144-byte worker stack, fixed decoder/encoder buffers and512-byte RX/TX rings, plus at most8 queued messages/8192 aggregate bytes and one in-flight message. These are design budgets, not measured target peak heap or stack watermarks.

## Device experiment

Build `ai-passport-standalone-usb` with the canonical board build command and the existing `wn9s_nihaoxiaozhi` model. It is an explicit experimental build, not automatic USB/Wi-Fi failover. The console is disabled to keep logs out of the wire stream; the application does not start Wi-Fi, displays USB mode and omits Wi-Fi provisioning from its menu. Preserve partitions/NVS/CardID and follow the existing verified-backup/app-only installation process.

```sh
cd firmware
python scripts/build.py folotoy/ai-passport --name ai-passport-standalone-usb \
  --language en-US --wake-word wn9s_nihaoxiaozhi
```

The worker owns the driver until exit; main/audio tasks only enqueue. Partial writes have a500ms frame deadline. Closing a device link detaches callbacks without joining the worker, and a driver lease rejects overlapping opens until teardown finishes. Actual SDK-stub worker tests cover short writes, stalled host, queue limits, initialization/task failures and fast close/reopen. Both USB and ordinary Wi-Fi target build outcomes are recorded in the task's external validation artifacts.

Device messages use the8-byte `UL2` session envelope described in the [device design](superpowers/specs/2026-12-06-usb-device-design.md); usable application payload is4088 bytes. New link nonces reject retired downstream frames. The bridge replaces its backend session on a fresh hello and completes an in-flight frame before switching writers. Legacy unwrapped host-test messages remain supported by the bridge.

USB SOF only indicates host attachment, not an open bridge. Physical unplug is detected by the worker; closing only the computer program may be detected on the next bounded send or existing inactivity timeout. Do not infer seamless reconnection or60-second device reliability from host tests. Physical voice, long recording, long reply, cancellation, unplug/replug, actual heap/stack and throughput remain pending until the device is available.

## Owner device installation record

Sourcec9f729e (ancestor of merged PR21) was installed at0x10000 only. Fresh8MiB backup/readback and changed-app verification passed; bootloader, partition table, NVS and CardID were compared unchanged before boot. Assets were preserved. The previous application and its digest are retained for app-only restoration in private external records. The original live backend service is still running; the USB test bridge uses a separate temporary loopback server and no paid provider.

The initial device-absence report came from the restricted execution namespace. A host-side read-only USB inventory found the expected serial device; chip/identity verification then passed. It was an observation error, not evidence that the badge was physically unplugged. USB recording/reply,60-second limit, cancellation and physical unplug/replug remain unaccepted until the owner performs the requested gestures. No raw backup or identity value is published here.

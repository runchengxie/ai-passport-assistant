# Community references and interface direction

[简体中文](community-reference.zh-CN.md)

Keep the transparent whale and the current light palette. Improve static information hierarchy before adding animation or a new UI framework. These references were inspected on2026-12-06; they are sources of specific ideas, not proof of compatibility or measured savings in this firmware.

## Interface proposal

The current settings menu already has four-row static pages. Its selection uses a text `>` and has no page counter. Normal subtitles still use circular scrolling, and the inherited status label can also scroll. The first proposal is:

- Fixed short status, with text plus a restrained phase accent; never rely on color alone.
- Separate the operation hint from the answer: idle start, recording manual/automatic submit, speaking interrupt. Follow actual configured behavior.
- Add settings page numbering and a subtle selected-row background using existing LVGL primitives.
- Present long answers as explicit static pages. Resolve up/down key ownership with the existing idle actions before implementation; do not silently truncate answers or change controls.
- Small wake/connection indicators refreshed only on state changes. Never display USB as connected until a real transport exists; show search activity only when the backend supplies an actual event.

Keep240×320, existing alpha, character dimensions, English default and Chinese catalogs. Do not add a full-screen framebuffer, font family, image background or shadows. New widgets still need a measured heap/stack budget. A visual preview is a proposal, not a device rendering or usability acceptance.

## References

| Project | Useful reference | Compatibility boundary |
|---|---|---|
| [FoloToy/ai-passport](https://github.com/FoloToy/ai-passport) | Same-board BSP, three-button navigation, lightweight applications | MIT; preserve our identity/partition and recovery contract rather than copying flash commands |
| [FoloToy/folo-ai-passport-xiaozhi](https://github.com/FoloToy/folo-ai-passport-xiaozhi), [xiaozhi-esp32](https://github.com/78/xiaozhi-esp32) | Existing ancestry; driver and audio/transport lifecycle fixes | Multi-board capability does not imply C3 support for every upstream feature |
| [LVGL](https://github.com/lvgl/lvgl) | Focus styling, static pagination, partial invalidation and PC preview | Current external build pins9.5.0; use that source for renderer correctness, not unrelated-version snippets |
| [ai-passport-learning](https://github.com/sawzhang/ai-passport-learning) | Same-board launcher/navigation and separation of UI from logic | MIT; its documented IDF5.5.3 differs from our6.1.1, so no direct project transplant |
| [ranshuo-ICer/AI-Passport](https://github.com/ranshuo-ICer/AI-Passport) | Three-button applications, companion-page interactions and chunked transfers | MicroPython/BLE architecture; full license and recording/long-run readiness not established for reuse |
| [ESP-Brookesia](https://github.com/espressif/esp-brookesia) | Application lifecycle, shared services, desktop simulation | Apache-2.0; architecture reference, not a proven memory-saving replacement for this C3 terminal |
| [ESP-IDF USB example](https://github.com/espressif/esp-idf/tree/v6.1.1/examples/peripherals/usb_serial_jtag/usb_serial_jtag_echo) | Actual Serial/JTAG driver and echo path | [Fixed interface](https://docs.espressif.com/projects/esp-idf/en/stable/esp32c3/api-guides/usb-serial-jtag-console.html), not native USB audio/Ethernet |
| [ESP-SR](https://github.com/espressif/esp-sr), [wake-word request entry](https://github.com/espressif/esp-sr/issues/88) | WakeNet9s and model acquisition | No guarantee of a “你好肥鱼”9s model; see the [prepared request](wake-word-request.md) |

## Runtime priorities

The input scratch reuse is merged; its host workload reduced allocations, not peak payload. The bounded renderer has exact sampled host proof but still needs full LVGL lifecycle integration, explicit errors and C3 concurrency evidence before replacing the32,256-byte production source buffer. Output pooling must cover in-flight ownership and release before wake rearm; a generic pool is not sufficient evidence.

A real60-second backend loopback passed, while the device attempt disconnected after about36 seconds with no recorded Wi-Fi disconnect reason. Treat that as open. Power measurements await equipment. USB is an independent transport experiment; none of these references establishes device throughput or battery savings.

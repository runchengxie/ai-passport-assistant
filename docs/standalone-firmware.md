# Independent AI Passport firmware

[简体中文](standalone-firmware.zh-CN.md)

The B1 experiment now has its own local application entry point and runtime. It reuses the verified AI Passport board, ES8311 audio, FreeRTOS, LVGL, Opus and WebSocket wire protocol. Existing `ai-passport-local` variants remain available; this change does not replace the installed firmware or establish physical acceptance.

## Build the experiment

Use ESP-IDF **6.1.1**, ESP-SR **2.4.7**, and the existing licensed WHALE02 pack. Resolve `DATA_ROOT` from your workspace settings and use new task-specific output directories:

```sh
python tools/build_firmware.py --output "$DATA_ROOT/ai-passport/experiments/<task>/button" \
  --companion-pack /path/to/whale.pack --variant ai-passport-standalone
python tools/build_firmware.py --output "$DATA_ROOT/ai-passport/experiments/<task>/wake" \
  --companion-pack /path/to/whale.pack --variant ai-passport-standalone-wakenet
```

Both standalone variants enable diagnostics for comparison. The WakeNet build selects `wn9s_nihaoxiaozhi` through the canonical build argument; model selection is not embedded in board configuration. Voice wake remains off until enabled in settings. Say **你好小智**, wait for Listening, speak, then press OK to submit. Keep locale, voice, delivery style, volume and provisioning settings as before. At the 60-second recording limit the runtime cancels instead of submitting automatically.

Standalone variants default to **compact** asset layout; existing local variants default to **legacy**. `--asset-layout legacy` builds the standalone experiment with the previous layout if needed. The updated reader supports both. Older installed firmware does not understand the compact locator, so firmware and matching assets must be reviewed and installed together. Follow [recovery](recovery.md), preserve the identity partition and verified backup, and do not install a generic merged image. The build tool does not flash hardware.

The standalone entry point preserves NVS on initialization failure and stops with an error; it never erases saved settings automatically. No physical partitions or persistent setting keys move.

## Application and lifecycle

`local_terminal/main.cc` and `runtime.cc` replace the vendor entry point/application for standalone builds. `application.h` selects a narrow compatibility facade for existing Board/display integrations. Source selection excludes vendor `application.cc`, `main.cc`, `ota.cc`, `mcp_server.cc`, MQTT and notification application code. ESP-IDF system facilities such as partition inspection remain; this is not a replacement operating system or driver stack.

`TurnController` is independent of ESP-IDF and owns Idle, Connecting, Recording, Submitting, Pending, Playing and Draining phases. The device state machine remains the authority for visible device states. The main task owns product state and protocol ownership. A single background worker performs the blocking connection/hello; cancelling it invalidates its completion and retains the old client until the worker exits. No replacement worker is allocated while that one is still finishing, so a new connection attempt may wait for the outstanding transport/hello timeout.

Successful turns reuse their connection and backend session. With a supporting backend, request IDs isolate late packets and a matching cancellation acknowledgement preserves completed connection-local history. A missing acknowledgement, legacy backend or connection failure still reconnects and resets that transient history; persistent companion memory is not deleted. See [correlated turns and optional voice experiments](voice-experience.md) for the three-second fallback and defaults.

Submitting stops microphone processing, drains already captured Opus work, and sends `listen.stop` only once the encoder and send queue are empty. Capture generations reject encoder output from a cancelled turn, supplementing the microphone-read boundary guard. Reply end waits for actual audio drain before enabling a new turn or wake. Button actions already on the main task execute immediately within FIFO callback order; they are not reinterpreted after a later reply-end event. Repeated cancel, duplicate starts/stops, failed sends and old connection completions cannot start a new recording.

Callback storage has 16 fixed slots and a 16 KiB queued media/text payload budget, including an allowance for callback metadata. Supported JSON fields/glyphs are decoded once while the transport owns the JSON tree; full cJSON trees are not retained. Overflow cancels the active turn and frees queued captures outside the queue mutex, allowing connection destructors to post close callbacks safely. This budget is not a claim about total runtime heap usage.

Wake detection uses the same eligibility/resource-release policy as [the first experiment](wakenet-analysis.md), with nonzero arming tokens to reject old wake callbacks after cancellation or re-arming. Pending wakes are not invalidated by premature re-arming. Wake waits for encoder idle as well as playback idle. Idle audio is not uploaded or saved, and detecting a wake does not automatically submit a provider request.

## Compact assets

Base assets, checksums, model bytes and the WHALE02 frame pack remain byte-for-byte unchanged. Compact layout appends a 16-byte `WLOC01` version-one locator immediately after the base payload. It contains the pack offset and length; the pack starts at the next 4 KiB boundary after the locator. Bounds, alignment, declared pack length and frame tables are checked before use. A recognized invalid locator fails closed; absence of a locator selects the legacy 2 MiB offset. Failed reinitialization clears the previous pack state.

This recovers padding rather than changing image compression: full RGB565 color and A8 alpha, 200 frames, 5 FPS, 32,256-byte frame buffer and 256-byte read scratch remain. Lossless XOR/zlib trials remain benchmarks, not installed decoders. Task stacks and audio pools have not been reduced without runtime evidence.

## Validation baseline (PR #11)

The figures in this section are the PR #11 baseline. The [voice-experience follow-up](voice-experience.md) records later request-ID, power and diagnostic changes.

All three ESP-IDF builds below passed against the same firmware sources with ESP-SR 2.4.7. Build sizes are not CPU, heap, battery or wake-accuracy measurements.

| Bytes | Existing local | Standalone diagnostics | Standalone WakeNet diagnostics |
| --- | ---: | ---: | ---: |
| Application image | 2,418,256 | 2,339,328 | 2,339,504 |
| Factory remaining | 989,616 | 1,068,544 | 1,068,368 |
| Combined assets | 4,705,250 | 3,935,202 | 4,062,178 |
| Assets remaining | 144,414 | 914,462 | 787,486 |
| Padding reclaimed | 0 | 770,048 (752 KiB) | 643,072 (628 KiB) |
| Linker static DRAM usage | 107,772 | 107,622 | 107,606 |

Compared with PR #10's corresponding diagnostic builds, the standalone button/WakeNet applications are smaller by 80,448 / 81,024 bytes (about 79 KiB). The current legacy image grows 352 bytes from the shared capture-handoff tracking; default behavior/layout remains legacy. Static DRAM changes are small and do not establish runtime heap savings.

Host tests: **213 passed**. Vendor tests: **83 run, 27 skipped, successful**. Formatting and whitespace checks passed. Independent review's button-order finding was reproduced and fixed; regressions also cover callback destructor re-entry, stale wake tokens, encoder generations, queue bounds, TTS/audio/stop ordering and playback drain.

All **200 frames per build** (600 host decodes) were compared byte-for-byte with the expected source RGB565+A8 stream; the decoded stream SHA-256 is `bc010582547ed1e3f350f552d24bb8bfccc708af4f4039ca8385e47dad836340`. This is host data validation, not a screen-rendering test. Compile commands and ELF symbols confirm the excluded vendor application modules are absent and each standalone image has one `app_main`. Base payload/animation pack hashes, size/component/file reports, configuration and identity-safe segment records are retained in the task data directory.

The first phase's vendor-test pass statement was inaccurate: its WakeNet model option violated the vendor board-config test. This follow-up removes that option, passes model selection through the canonical CLI and adds vendor tests to CI. The existing first-phase build/host test data remain historical; the corrected vendor result is recorded below.

## Physical acceptance still required

No serial device was detected and no device was flashed. The default installed firmware and backend deployment were not changed. Complete [the wake acceptance matrix](wakenet-analysis.md#physical-acceptance-matrix) on actual hardware, adding:

- Normal capture/submit and cancellation during connect, encoding, reply and playback. Confirm successful consecutive questions preserve session context, and verify correlated cancellation retains it (or document legacy/timeout reconnect resets).
- Model unavailable, bad resource locator, Wi-Fi loss/reconnect, backend unavailable, settings/provisioning, and repeated wake/cancel/re-arm.
- At least 100 turn cycles, 60-second capture limit and multi-hour soak, with CPU, internal heap minimum/largest block and every task stack watermark.
- Speaker output, animation appearance, far/near wake recognition, false wakes and measured power/charging conditions.

Keep the experiment opt-in until these checks pass. Runtime measurements should decide subsequent buffer pooling, stack tuning or decoder changes; linker DRAM remaining is not free heap.

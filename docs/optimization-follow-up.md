# Resilience and efficiency follow-up

[简体中文](optimization-follow-up.zh-CN.md)

The useful production changes are **cancelled-output isolation, actionable localized errors, and fewer recording-label refreshes**. The animation experiments do not justify replacing the current renderer or asset format. Real power measurements and a custom wake model remain external prerequisites.

## Implemented behavior

- The backend emits an allowlisted error `code` alongside its existing human-readable alert. The device translates known codes using the selected language; older/unknown alerts use a generic retry message. Local playback backpressure is identified as playback failure, separately from network failure. Pressing OK starts a fresh turn through the existing cleanup path; requests are never automatically resubmitted.
- A generator that catches cancellation and yields a late frame can no longer send that frame after the session stops processing. The same check suppresses failure alerts raised by a cancelled provider. Existing turn IDs and stale-connection checks remain intact.
- The recording timer label updates on second changes instead of every 200 ms. Visible animation remains 5 FPS. Explicit status changes force label refresh; hidden scenes still pause and resume through the existing screen/menu lifecycle. This reduces redundant UI work, not a measured whole-device CPU/power percentage.

## Stability and diagnostic evidence

`tools/voice_stress.py --cycles 1000 --output <new-path>` exercises a local mock server without credentials or an external URL. The observed run completed 667 replies, cancelled 333, and made 41 orderly reconnects across 42 connections. All 1000 provider generators finalized; 999 stale audio packets, 999 stale controls and 333 cancellation-resistant late-output attempts were checked. History persists within a connection and resets on reconnect. This is **host protocol evidence**, not codec, microphone, abrupt radio loss or hardware soak evidence.

The numeric-only performance report now summarizes driver write/gap maxima, cumulative frame/sample maxima, rate-limited queue-full observations, fixed fault reasons and codec release deltas. It never sums cumulative counters. Historical before/after logs show maximum gaps of 6,520,928 and 729,844 microseconds across their respective windows; the fixed 19.2-second successful reply alone reached 266,568 microseconds. Different windows must not be presented as the same experiment. Three observed releases recovered 43,092–43,100 heap bytes. Driver-call completion does not prove acoustic output; rate-limited queue logs do not count all rejections.

Raw logs and reports stay under `DATA_ROOT/ai-passport/experiments/resilience-20261206/`. Use `tools/analyze_performance.py` to export numeric observations; do not publish raw serial/journal logs.

## Animation: measured candidates rejected

`tools/row_compression_probe.py` reconstructs all 200 frames / 22,400 RGB565+A8 rows of the original pack exactly. Input SHA-256: `0997bd4f7c1574957fdf47693038d862fe641e691c1f51f46a23bb54a263a22a`.

| Representation | Bytes including candidate indexes/headers | Compared with original |
|---|---:|---:|
| Original WHALE02 | 2,608,098 | Reference |
| Independent row RLE | 2,845,861 | +9.12% |
| Within-row XOR + RLE | 2,973,066 | +13.99% |
| Independent row zlib, window9 | 2,945,905 | +12.95% |

Independent rows lose compression across row boundaries and add 92,800 bytes of indexes/headers. Python verification timing and traced allocations are host-only; zlib window size is not embedded working-memory size. These candidates are not installed.

The pinned LVGL transform at scale384 samples the base, horizontal and vertical neighbors using specific integer color/alpha rounding and clipped-destination endpoints. A two-row decoded source cache would contain 576 bytes, but that excludes readers, output strips, metadata and stack, and is not proof of a correct renderer. The next renderer experiment must compare final composited pixels against pinned LVGL for all frames, border/partial invalidation and display-buffer chunks before device integration. The production 32,256-byte source buffer and full alpha are retained.

## Power: reproducible measurement, no runtime estimate

The owner has no current meter available. CW2017 in this driver does not expose reliable charging/current data, so no measured power or battery-runtime improvement is claimed. Existing settings can turn off wake and blank the screen after 30/60/120 seconds; blanking pauses the character animation and interaction restores it. Charging-only wake stays unavailable when charging status is unknown.

When a meter becomes available, use the same supply, battery state, Wi-Fi distance, backend, animation and audio volume. Record meter placement (USB supply versus battery path) and whether the battery is charging. Compare these conditions, allowing at least 2 minutes to settle and 10 minutes to record each:

| Condition | Wake | Screen | Interaction |
|---|---|---|---|
| Reference standby | Off | Fixed 75% | None |
| Wake cost | On | Fixed 75% | None |
| Screen savings | On | Blanked after 30 s | None |
| Lower brightness | On | Fixed 30% | None |
| Conversation duty | On | Fixed 75% | Same count/length of replies |

Export CSV columns `elapsed_s,current_ma,voltage_v` with strictly increasing elapsed time. `tools/analyze_power.py <csv> --supply usb --wake on --brightness 75 --output <new-json>` integrates irregular samples using trapezoids and records duration, mean current/power and consumed charge/energy. It rejects nonfinite, reversed and malformed samples. USB input consumption is not battery drain; no capacity-derived runtime is reported. Repeat matched runs before attributing savings to a software change.

## Custom wake word

The working model remains `wn9s_nihaoxiaozhi`. Rechecking [official WakeNet documentation](https://docs.espressif.com/projects/esp-sr/en/latest/esp32/wake_word_engine/README.html) confirms WakeNet9s supports C3. [Official customization](https://docs.espressif.com/projects/esp-sr/en/latest/esp32/wake_word_engine/ESP_Wake_Words_Customization.html) offers TTS-only and recorded-corpus routes; pricing is vendor-specific. The [community request issue](https://github.com/espressif/esp-sr/issues/88) remains a request route, not a delivery guarantee for “哈喽肥鱼” or a pinned-compatible9s model. No vendor message, upload or purchase has been made.

`tools/audit_wake_model.py <model-dir> --byte-budget <bytes> --output <new-json>` checks bounded regular files and declared9s metadata and records hashes. The pinned existing package totals 125,791 bytes. The byte budget is supplied by the caller and excludes packing metadata/new code; the audit explicitly does **not** verify authenticity, license, inference or SDK compatibility. A differently named model or changing its metadata does not change its recognized word. See [the request and acceptance brief](wake-word-request.md).

## Remaining physical checks

Validate at least20 wake/record/automatic-reply/rearm cycles, playback interruption followed by another turn, 60-second manual recording, Wi-Fi loss/recovery and a multi-hour powered soak. Check the exact source/artifact manifest, heap floor/largest block, queue faults and audible/display behavior. Host1000-cycle success does not complete these checks. New installed-image and live-service validation is recorded separately from these exploration results.


## Build and installation record

First installed candidate `1113f10`: 300 host regressions passed, vendor83 run/27 skipped passed. The WakeNet ESP32-C3 image is 2,350,112 bytes, 1,440 more than the preceding scheduling-fix image. Static DRAM is 107,734 bytes (+64); the additional per-scene timer cache is separate heap storage. Combined assets remain 4,062,178 bytes. The affected `ai-passport-local` compatibility build also passed. The fresh full8MiB backup and application write were readback-verified; NVS/CardID matched byte-for-byte before boot. All other flash segments were preserved.

A separate pre-update passive capture covered547.14 seconds with110 heap observations and no logged runtime faults. Free internal heap ranged77,648–79,720 bytes; largest free block remained57,344. This short, USB-powered passive window is not an overnight soak or a battery measurement. Post-update gestures and merged-backend acceptance are recorded separately.

Physical follow-up found a stale Listening title after request failure: error status retained the recording phase and the scene clock overwrote it. The error phase now changes before updating the scene; a regression reproduces the old failure and verifies error→idle→record→thinking transitions. The owner confirmed30-second screen blanking/restore; button-stop acceptance is still pending.


Final display-fix source `68a0165` passed301 host tests and both affected target builds. Its padded app is2,350,192 bytes (+1,520 versus the preceding scheduling-fix image), static DRAM107,734 bytes, assets4,062,178 bytes. The owner confirmed a short OK press exits Listening and30-second blanking restores normally. Logs for the first candidate also contain two complete real replies. The separate stale error-title defect was reproduced and regression-tested; final-image error/retry acceptance remains pending at this record's source revision. No button timing or wake phrase was changed.

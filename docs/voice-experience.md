# Correlated turns, diagnostics and optional hands-free experiments

[简体中文](voice-experience.zh-CN.md)

The standalone firmware now negotiates request IDs with this backend. Confirmed cancellation keeps the connection and completed conversation history, while late audio and text from an earlier turn are discarded. Old backends still work through the existing raw Opus protocol; cancelling them reconnects and resets connection-local history. These changes have host tests and firmware builds; acoustic wake accuracy, current consumption and physical restoration still need the badge.

## Interaction and compatibility

Say **你好小智**, wait for Listening, speak and press OK to submit. Wake remains optional and off by default. Cancelling a correlated turn enters a short Cancelling phase: a matching `tts.stop` with `cancelled:true` is required before another recording. A natural reply stop cannot acknowledge cancellation. If the acknowledgement does not arrive within three seconds, the runtime closes the connection. Connection, protocol and queue failures retain this reconnect fallback.

Only standalone builds advertise `hello.features.turn_ids:true`. A supporting server confirms it. Controls and replies then carry a positive, strictly increasing 32-bit `request_id`; binary audio uses `PAT1`, a four-byte big-endian request ID, and 1–1275 Opus bytes. Both peers reject invalid/future IDs and ignore earlier turns. The firmware reconnects before an ID wraps. Legacy WebSocket and MQTT controls retain their existing shape when this feature is absent. No partition, CardID or existing asset format changes are needed.

## Optional automatic submission

This is a backend **energy detector**, not neural VAD or speech recognition. Enable both the standalone **Auto submit** setting and `[server] auto_submit_enabled = true` in an explicitly selected backend configuration. The server must advertise `endpointing:"energy-v1"`; otherwise manual submission remains in effect. Defaults are off on both sides. This work does not change a running service or enable provider usage.

Defaults: RMS threshold 450, minimum voiced time 300 ms within a sliding 600 ms onset window, trailing silence 900 ms, and no-speech timeout 8000 ms. Optional server keys are `endpoint_rms`, `endpoint_min_speech_ms`, `endpoint_silence_ms`, `endpoint_no_speech_ms`; invalid or excessive values are rejected. The onset window holds twice the required number of 60 ms frames, so a brief weak consonant or pause does not reset all evidence. Widely spaced noise expires instead of accumulating across the recording. Ambient noise can trigger this simple detector; evaluate it with real speech in a controlled experiment before enabling it routinely.

A tagged `listen.stop` with `automatic:true` acknowledges the server's audio boundary before the reply begins. The device stops and discards local trailing capture. Racing manual and automatic stops create one provider invocation. An opted-in turn with insufficient speech, including a manual stop during silence, returns a no-speech error without invoking the provider. Cancel and the 60-second capture limit remain available.

## Power controls

Settings use static pages with at most four items. Up/down changes the selected item and turns pages when needed; the menu never scrolls automatically. Conversation subtitles retain their existing behavior.

Standalone settings offer voice wake off/on and screen idle Never/30/60/120 seconds. Screen timeout defaults to Never. On timeout, backlight goes dark and animation decoding pauses; a button or valid wake restores the screen without clearing the displayed answer. Wi-Fi and wake detection remain active as configured, so this is not deep sleep. Brightness changes are temporary and do not overwrite the saved preference.

`wake_mode` migrates the existing `wake` boolean. A charging-only policy is available to boards that explicitly support charge-state observation. The current AI Passport CW2017 driver has no reliable charge status or charge GPIO, so this board skips charging-only mode. Unknown charge state never enables that mode; battery voltage is not used to guess it.

## Measure before claiming improvements

Diagnostic firmware emits numeric `PassportTrace` records with boot/link/request IDs and device monotonic time. Optional backend `[server] diagnostics_enabled = true` emits content-free `PassportBackend` records. Existing `PassportPerf` records report CPU, heap and stack minima. They contain no recordings, transcripts or tokens; unrelated log lines are ignored by the report tool. Keep raw serial logs private because other components may log additional information.

Device stages include wake detection, capture start/stop, upload completion, reply start, first audio received, first driver write, playback drain and cancellation. Driver write is observed **before** `OutputData`, not measured audible output. Backend stages include provider, first audio, cancellation and the ASR/LLM/synthesis spans supported by the selected pipeline. Providers that do not expose internal stages have incomplete coverage. Device and server clocks are separate: never subtract their absolute monotonic values to claim network latency.

Run in the project's Python environment, with outputs under its data directory:

```sh
export PASSPORT_EXPERIMENT="$DATA_ROOT/ai-passport/experiments/my-voice-validation"
mkdir -p "$PASSPORT_EXPERIMENT"
python tools/analyze_performance.py "$PASSPORT_EXPERIMENT/serial.log" \
  "$PASSPORT_EXPERIMENT/backend.log" --json "$PASSPORT_EXPERIMENT/performance.json" \
  --csv "$PASSPORT_EXPERIMENT/performance.csv"
PYTHONPATH=backend python tools/voice_stress.py --cycles 100 \
  --output "$PASSPORT_EXPERIMENT/mock-stress.json"
python tools/recovery_audit.py "$PASSPORT_BACKUP_DIR/flash-full.bin" \
  --expected-sha256 "$PASSPORT_BACKUP_SHA256" --output "$PASSPORT_EXPERIMENT/recovery-audit.json"
```

Report paths must be new files; tools refuse to overwrite existing data. The analyzer reports min/median/p95/max, stage-pair coverage, malformed/duplicate records and excluded mixed-state CPU intervals. Missing data stays absent, never zero. The stress tool creates an ephemeral loopback server and synthetic provider only: it accepts no remote service URL or credentials and exercises successful turns, cancellation, history retention and stale packets on one connection. Its timing is host simulation, not C3 latency or codec performance.

The recovery audit checks an explicitly chosen full 8 MiB backup against an independently retained SHA-256. It reads the image only, never opens a serial device, never writes flash and always marks physical restore untested. Follow the existing [recovery procedure](recovery.md) for device identity checks and any later supervised restoration.

## Validation record (2026-12-05)

Three final ESP-IDF 6.1.1 / ESP-SR 2.4.7 builds passed. **239 host tests passed; vendor tests: 83 run, 27 skipped, successful.** Independent review findings on manual silence submission, report privacy and rapid backlight restoration were reproduced, fixed and retested.

| Bytes | Stable local | Standalone | Standalone WakeNet |
| --- | ---: | ---: | ---: |
| Application image | 2,419,216 | 2,344,736 | 2,345,776 |
| Factory remaining | 988,656 | 1,063,136 | 1,062,096 |
| Combined assets | 4,705,250 | 3,935,202 | 4,062,178 |
| Assets remaining | 144,414 | 914,462 | 787,486 |
| Linker static DRAM | 107,772 | 107,670 | 107,670 |

Compared with the PR #11 baseline, standalone application images grow by 5,408 / 6,272 bytes for the new protocol, controls and diagnostic paths. Asset sizes and the original transparent animation pack stay unchanged. All three partition-table hashes match; sector-rounded image segments avoid CardID and NVS. Static DRAM is a linker figure, not runtime free heap.

The mock stress completed 100 turns on one connection (67 completed, 33 cancelled), retaining history and rejecting stale frames. The retained original 8 MiB backup matches its independent manifest digest; physical restore remains untested. Synthetic analyzer fixtures validate JSON/CSV output only and are not hardware performance data.

Build snapshots, hashes, configuration, component/file size reports, test logs, numeric mock/synthetic reports and the backup audit are retained under `DATA_ROOT/ai-passport/experiments/voice-experience-20261205/`. These are development artifacts, not a deployed service or an approved flash package.

## Hardware acceptance still pending

PR #12 was originally validated without a serial badge. During later device bring-up, the full 8 MiB backup and written segments were verified, NVS/CardID readbacks matched before boot, and the user confirmed the display, button capture/playback and WakeNet-triggered mock reply worked. This is basic physical acceptance, not measured recognition accuracy or endurance. Retain baseline and wake-on logs for idle/capture/wait/playback/reconnect, 60-second capture, repeated wake/cancel cycles, largest free heap block, task stacks, false wakes and current draw. Record distances, background noise and sample counts. Test screen restoration, backend loss, no-speech and automatic/manual races. Rehearse restore only with the original device and independently verified backup; a matching file digest is not a restore rehearsal.


On 2026-12-06, a controlled device experiment reproduced a natural short phrase being rejected despite 720 ms above the450 RMS threshold, because its longest consecutive run was240 ms. The bounded onset window fixes that specific failure without reducing the volume threshold or changing900 ms trailing silence/8-second no-speech timeout. Validation and source records are in [the correction plan](superpowers/plans/2026-12-06-endpoint-no-speech.md); quiet/noisy distance-dependent accuracy remains a separate measurement.

The owner subsequently confirmed normal short speech receives the controlled offline reply and silence is still rejected. This paired physical check is not a broad quiet/noisy recognition benchmark.

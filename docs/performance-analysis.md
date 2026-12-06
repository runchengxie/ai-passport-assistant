# Dedicated firmware performance work

[简体中文](performance-analysis.zh-CN.md)

Route B has replaced the generic application framework, but it has not eliminated the remaining audio/UI costs. The next implemented optimization is **standalone codec lifetime management**: release unused Opus handles before rearming WakeNet, and recreate them on the codec worker when audio work arrives. Keep the working LVGL renderer, full alpha animation and codec stack until measurements justify further changes.

Current follow-up: [input scratch reuse, exact sampled renderer proof and multi-hour observations](deep-runtime-lab.md).

## Evidence and current scope

The pre-optimization standalone WakeNet device logs recorded a minimum free internal heap of **13,996 bytes** and a largest free block as small as **7,680 bytes**. These are observations during a small mixed interaction sample, not guaranteed worst-case or steady-state limits. The 24,576-byte Opus task stack reached a minimum remaining watermark of **4,740 bytes** (19,836 bytes used). Reducing it to 16 KiB would undercut observed usage.

Completed earlier work includes an independent application lifecycle, bounded callbacks/queues, stale-turn isolation, paused hidden animations, and compact assets. The compact layout reclaimed 628 KiB of padding for the wake build. Its 4,062,178-byte combined assets and original 200-frame RGB565+A8 pack remain the reference; this phase does not change their format or the partitions.

The new standalone path lazily creates codecs on their worker. `PrepareWakeResources()` requests asynchronous release; main defers model restoration until acknowledgement. SDK closes do not hold the audio queue mutex, decoder access remains serialized, and queued/in-flight work prevents readiness. The original local firmware remains eager. Lite PCM scratch is allocated for recording and released on disable, reclaiming its retained 1,920-byte capacity during wake-only operation. Actual heap deltas can differ because other allocations overlap.

`PassportCodec` diagnostics report numeric heap/largest-block values around successful opens and release. Do not convert library benchmarks at other formats into savings for this board. Allocation, decoder reopen, failed initialization retry, cancel generations and concurrent release/enqueue need both host regression coverage and device checks.

## Streaming renderer foundation

The experimental `frame_rle_stream.h` and `tools/streaming_frame_probe.cc` decode the existing pack through bounded readers and one row. The real 200 frames / 22,400 rows match the production decoder exactly. On the host ABI the reader/cursor/row workspace is **992 bytes**, versus a 32,256-byte full source frame. This excludes reference arrays, file-library internals, call frames and metadata. It is not a measurement of target RAM savings.

The probe is not connected to production rendering. In the pinned LVGL version, incremental `get_area` at the current scale384 does not preserve global transform geometry. Transform sampling also depends on clipping/chunk endpoints. A replacement needs a custom adapter retaining those coordinates and exact rendered-pixel comparison across all frames, partial invalidation and display-buffer chunk boundaries. Merely decoding source rows correctly does not prove the displayed result matches.

```sh
g++ -std=c++17 -O2 -Wall -Wextra -Werror -I firmware/main/local_terminal \
  tools/streaming_frame_probe.cc -o "$PASSPORT_EXPERIMENT/streaming_frame_probe"
"$PASSPORT_EXPERIMENT/streaming_frame_probe" --pack "$PASSPORT_WHALE_PACK" \
  --output "$PASSPORT_EXPERIMENT/streaming-report.json"
```

Use new output paths under `DATA_ROOT/ai-passport/experiments/`; reports refuse overwrites. Existing compression trials measured 2,608,098 bytes for RLE, 2,350,831 for XOR/key10, and 2,194,452 for independent zlib level1 including an equal header/index allowance. Codec flags, embedded decoder code/workspace, random access and device timing are excluded. XOR history and zlib history can conflict with the RAM objective, so these remain separate experiments.

## Remaining device and power validation

Compare exact old/new source revisions under the same wake state, screen brightness, animation rate, Wi-Fi conditions and backend. Check at least20 wake/capture/automatic-reply/rearm cycles, recording cancellation, playback interruption, reconnect and a60-second recording. Record free/minimum/largest heap, task stack minima, codec errors and phase-specific timing. State3 includes both idle and waiting for a reply; do not label every state3 CPU interval as pure standby. Long soak/recognition accuracy remain separate acceptance items.

CW2017 does not provide a reliable charging-state signal in this board driver, and no current sensor is exposed. USB-powered serial testing is not a battery runtime measurement. For power work, compare wake off/on and bright/dim under matched conditions with an external meter or controlled battery discharge runs; record charge state, supply, duration and interaction duty cycle. No runtime-hours or power-savings claim is justified yet.

Custom “哈喽肥鱼” model procurement is tracked in [the wake request brief](wake-word-request.md). Existing cloud models, waveform quality, protocols and identity remain independently configurable.


## Playback scheduling trial (2026-12-06)

The fixed offline 320-frame/19.2-second reply reproduced the reported stall on diagnostic revision `afc59bd`: the interval between output calls reached 6,520,928 microseconds, then the bounded decode queue reached its 20-packet limit and rejected input. The backend had produced all 320 frames. The generic network error therefore did not identify the failing boundary. No driver write error was observed; this does not establish acoustic output from logs alone.

Trial `a304a03` raises standalone output/codec priorities from 4/2 to 12/11, above main priority 10, retaining input priority 8, all queue limits, stacks and audio formats. Legacy priorities remain unchanged. Host tests exercise actual task creation across standalone/legacy and processor configurations. All 256 host tests passed; vendor tests ran 83 with 27 skipped. The ESP32-C3 WakeNet variant compiled, received an app-only flash after a fresh verified full backup, and passed NVS/CardID byte comparison before boot.

One initial attempt returned `no_speech` before playback. On retry, all 320 output writes and `reply_done` completed, with maximum write duration 61,976 microseconds and maximum interval between writes 266,568 microseconds. The user confirmed normal playback. This supports scheduling starvation as the playback failure mechanism; a single successful trial does not establish long-term stability or exclude other causes. After restoring the existing live backend, two consecutive real replies (turns 3 and 4) reached `reply_done` without decode rejection, and the user confirmed normal operation. The backend transition also exercised transport reconnect. Playback interruption under the new priority policy and long soak acceptance remain pending.

[Follow-up stability, compression and power experiments](optimization-follow-up.md).

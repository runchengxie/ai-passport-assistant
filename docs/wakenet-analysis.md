# B1 foundation and WakeNet experiment

[简体中文](wakenet-analysis.zh-CN.md)

The first B1 increment adds an optional C3 WakeNet experiment and runtime diagnostics. It still uses the proven XiaoZhi board/audio/display infrastructure; it is not yet a separate ESP-IDF application. The stable `ai-passport-local` variant remains button-only, and no firmware was flashed for this change.

## Build and use

Use ESP-IDF **6.1.1**, the project's ESP-SR **2.4.7**, and the same WHALE02 transparent companion pack as the existing release. `tools/build_firmware.py` stages a disposable source snapshot and combines the existing assets without changing partitions:

```sh
python tools/build_firmware.py --output "$DATA_ROOT/ai-passport/experiments/<task>/button" \
  --companion-pack /path/to/whale-alpha.bin --variant ai-passport-local-diagnostics
python tools/build_firmware.py --output "$DATA_ROOT/ai-passport/experiments/<task>/wake" \
  --companion-pack /path/to/whale-alpha.bin --variant ai-passport-local-wakenet
```

Resolve the pack from your own existing asset manifest; the artwork is not redistributed in this repository. Use a new output directory for each command. The ordinary build/dependency download prerequisites still apply. Neither command flashes hardware. Do not flash a merged binary: follow the existing [recovery and partition review](recovery.md) workflow.

On the experiment, long-press OK for settings and enable **Voice wake**. It defaults off; the new NVS key is `terminal/wake`. Its saved value is ignored by button-only firmware. Say **你好小智**, then wait for Listening before speaking the question; there is no pre-roll buffer. Press OK to submit or cancel through the existing flow. Wake detection does not submit a question automatically.

## Resource scheduling and privacy

`local_terminal/wake_policy.h` contains product eligibility separately from the imported Application. The application adapter permits detection only while network-connected, backend-configured, idle, error-free, outside settings, with drained playback and no pending/cancelling reply. Wake handling calls the existing manual-stop start handler; it never uses vendor wake metadata or wake-audio upload. Idle samples are processed locally, not saved or sent to the backend. Once recording starts, its normal authenticated backend upload behavior applies.

The local lite engine initializes manual audio without allocating WakeNet. Enabling eligible idle detection allocates the model; starting capture disables detection and releases its inference instance before channel opening. Pending replies, playback, menus and provisioning keep detection disabled. Returning to eligible idle restores it. Model creation failure latches the detector off until reboot while preserving manual audio. A missing or incompatible model is a degraded button-only mode, not proof of successful wake support. The settings switch expresses the user's preference; diagnostic logs report model failure.

A capture generation guard drops a microphone read if a recording transition occurred while it was in flight. Handoff and transitions share a mutex, but microphone reads do not hold it; idle/previous-turn reads cannot enter new capture through that race.

The model remains in Flash assets; releasing the inference instance does not remove model bytes or asset mapping. Repeated initialization latency, fragmentation and memory headroom need hardware measurement. ESP-SR documents [WakeNet9s support for C3](https://github.com/espressif/esp-sr/blob/master/docs/en/wake_word_engine/README.rst); this experiment deliberately retains the project's pinned version rather than upgrading to newer model families.

## Diagnostics

Both experimental variants enable `CONFIG_LOCAL_PERFORMANCE_MONITOR`. An independent priority-1 task samples every five seconds. `PassportPerf` logs task CPU shares, idle/total CPU shares, task minimum free stack **bytes** (ESP-IDF units), and internal byte-addressable heap current/minimum/largest block. CPU uses interval deltas, 64-bit percentage arithmetic and modulo-32-bit counter subtraction. Each interval logs its start/end state; intervals crossing state transitions are mixed workloads, even when the endpoints happen to match.

Two snapshots have a fixed 32-task capacity; task churn is matched by handle plus task number, and task names are copied while scheduling is suspended. New/deleted tasks have no individual interval percentage; idle-based total CPU includes their work. An overflow/unavailable snapshot skips the CPU interval. Allocation/task creation failure disables diagnostics without stopping normal operation. The task uses a 4,096-byte stack plus two heap snapshots and logging overhead: compare like-for-like diagnostic variants, then repeat production measurements without the monitor. This is a benchmark tool, not a zero-cost production feature.

## Validation record

Build sizes measure linked binaries, not CPU or free runtime RAM. No physical wake recognition, power or endurance measurements have been made for this increment.

### Completed diagnostic builds

ESP-IDF 6.1.1 / ESP-SR 2.4.7, en-US build with the existing runtime Chinese catalog, unchanged 8 MiB partition table and WHALE02 pack:

| Metric (bytes) | Button diagnostics | WakeNet diagnostics |
| --- | ---: | ---: |
| Application `.bin` | 2,419,776 | 2,420,528 |
| Factory partition remaining | 988,096 | 987,344 |
| Base assets before animation padding | 1,324,917 | 1,450,946 |
| Combined transparent animation assets | 4,705,250 | 4,705,250 |
| Assets partition remaining | 144,414 | 144,414 |
| Linker-reported static DRAM usage | 107,740 | 107,740 |

The default `ai-passport-local` variant also compiled successfully with both diagnostics and WakeNet disabled: application **2,417,904 bytes**, Factory headroom **989,968 bytes**.

The selected model files total **125,791 bytes** (124,545 data + 1,200 index + 46 metadata). Packaged base assets increase by 126,029 bytes; both remain below the fixed 2 MiB animation start, so this experiment does not increase combined asset size. The diagnostic application delta is 752 bytes: most underlying detector support was already linked. This does **not** imply negligible inference RAM or CPU usage. Linker-reported remaining DRAM is not free runtime heap.

`idf.py size`, `size-components` and `size-files` reports are retained in the task-specific data directory, alongside binary hashes/configuration. Host regressions: **200 passed**. Correction: the PR #10 vendor-test pass statement was inaccurate; its board-config test failed on an embedded model selection option. The [standalone follow-up](standalone-firmware.md) fixes the configuration/CLI boundary and adds vendor tests to CI. Formatting and whitespace checks passed. Independent review identified an in-flight idle-to-capture handoff; the generation-guard regression failed before implementation and passed afterward. No remaining Critical/Important findings from that review; subsequent physical checks remain pending.

### Actual animation compression experiment

The current 200-frame RGB565+A8 pack is 2,608,098 bytes. A read-only benchmark of the actual source frames gives the following candidate payload sizes, including the existing 1,632-byte header/index allowance:

| Encoding experiment | Bytes | Reduction from current |
| --- | ---: | ---: |
| Current independent RLE | 2,608,098 | — |
| XOR delta + RLE, keyframe every 10 frames, full-frame fallback | 2,350,831 | 9.9% |
| Independent zlib frames, compression level 1 | 2,194,452 | 15.9% |

These are storage experiments, **not implemented device formats**. They preserve the current RGB565/A8 representation rather than the higher-precision source RGB. zlib decompression is checked byte-for-byte on the host. Candidate flags, embedded decoder code/working memory, CPU, seeking and power are excluded. The results do not support assuming a 30% saving for this particular delta algorithm. Keep the current low-memory decoder until target measurements justify a replacement.

Reproduce with the existing `idle.rgba`, `cube.rgba`, `happy.rgba` and `alert.rgba` source files (50 frames each):

```sh
python tools/benchmark_companion.py --frames-dir /path/to/reference-rendered-alpha \
  --output "$DATA_ROOT/ai-passport/experiments/<task>/codec-benchmark.json"
```

The output includes input SHA-256 values and refuses to overwrite an existing report. This experiment changes neither animations nor production firmware.

## Physical acceptance matrix

Before making the experiment the normal firmware, record the tested firmware commit, pack hash, ESP-IDF/ESP-SR versions and configuration with each run:

- Button-only and wake-enabled idle: at least one minute per steady state, heap minimum/largest block, CPU/idle and every task stack watermark.
- Sixty-second capture, pending answer, playback, cancellation and Wi-Fi loss/reconnect. Check audio gaps, queue growth and animation behavior; wake must remain inhibited in all busy states.
- At least 100 wake/capture/submit-or-cancel/idle cycles, including model restore after playback. Compare heap/largest block before and after; test model-unavailable startup and verify button capture.
- Silence, TV/music, speaker playback, near/far speech and multiple speakers: count false wakes, misses and wake-to-Listening latency. Speak only after Listening for this first increment.
- Settings/provisioning, stale wake events, restart with the switch on/off, backend unavailable and failed handshake. No automatic submission or paid call without the existing submission flow.
- Multi-hour idle/conversation soak and measured battery current/charge conditions. No battery-life estimate is asserted from model size.

## Next B1 increment

Use the measured peaks to extract the local capture/submit/cancel lifecycle into its own controller, then give that controller an independent ESP-IDF entry point sharing the existing board services. Keep vendor activation/OTA/MCP out of that build by source selection. Animation layout/codec changes and audio pool/stack tuning remain separate measured optimizations; this change does not claim Flash-padding recovery or a smaller production image.

# Runtime stability and repeatable stress

[简体中文](runtime-stability.zh-CN.md)

The diagnostic device passed three owner-operated live rounds, including interruption and the next reply, followed by a backend restart and another successful reply. The retained record contained 90 fixed heap-check entry markers, no exact integrity-abort detail and no retained panic/corrupt-heap header at that checkpoint. **The earlier restart was not reproduced; its cause is still unknown.** LIGHT poisoning and checks change timing, and a marker is printed before its check, so this is not proof of a permanent fix or of every check completing.

## Automated host experiment

The extended run used 100 independent batches of 1,000 mock turns, real host libopus and synthetic PCM. It read no private provider configuration and called no model.

| Observation | Result |
|---|---:|
| Turns | 100,000 |
| Completed replies / cancelled turns | 66,700 / 33,300 |
| Connections | 4,200 |
| Reconnects within batches / new links between batches | 4,100 / 99 |
| Provider generators finalized | 100,000 |
| Host capture / reply Opus decodes | 100,000 / 66,700 |
| Codec instances closed | 100 / 100 |
| Wall time in this run | 320.619 s |

This is unpaced host decode/transport stress, not continuous microphone input, repeated encoder stress, real-time C3 CPU measurement or device uptime acceptance. Each batch encodes its two synthetic packets once and decodes them through repeated turns. The run overlapped other host work, so its duration is not a controlled performance benchmark. No native/Python heap trend or target memory saving is inferred from these counts.

## Reproduce without paid providers

Use the existing test environment and choose a new external report filename. The tool accepts no remote service URL or provider configuration:

```sh
PYTHONPATH=backend python tools/voice_stress.py --cycles 1000 --batches 100 --with-codec \
  --output "$DATA_ROOT/ai-passport/experiments/my-stress.json"
```

`--cycles` is bounded to 1–1,000 and `--batches` to 1–100. Without `--with-codec`, packets remain protocol-only mocks. Every batch uses new local server/session/codec ownership; cancelled-generation late output and stale controls/audio are rejected. Within-batch and between-batch links are reported separately.

For an explicitly selected private diagnostic log:

```sh
python tools/analyze_heap_checks.py "$PRIVATE_SERIAL_LOG" \
  --output "$DATA_ROOT/ai-passport/experiments/my-heap-report.json"
```

The exported report includes only known stage/label pairs and numeric counts, never raw speech, tokens, stack memory or arbitrary log text. Overlong records are bounded. Concurrent tasks can interleave markers, so adjacent stages cannot establish which earlier check passed or which writer damaged memory. An exact abort-detail count of zero can also mean the relevant detail was not retained.

## Remaining physical work

Repeat longer interactive runs and controlled reconnect/cancel cycles under ordinary timing. Continue using the checked backup/app-only workflow for diagnostic swaps. USB physical unplug/replug, sustained target heap/stack behavior and power/battery measurements remain separate acceptance tasks. See [current device status](validation-status.md), [USB recovery](usb-transport.md), [renderer experiments](deep-runtime-lab.md) and the [custom wake request](wake-word-request.md).

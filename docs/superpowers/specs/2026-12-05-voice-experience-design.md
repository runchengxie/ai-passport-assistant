# Voice continuity, diagnostics and optional endpointing

The owner asked to explore and advance all six priorities discussed after PR #11: hardware baseline/recovery, request IDs/session continuity, automated performance reports, voice latency tracing, wake/power modes and optional automatic recording completion. Implementation choices remain delegated. Use progressive compatible changes rather than a protocol break or more firmware rewrites.

## Boundaries

ESP-IDF 6.1.1, ESP-SR 2.4.7, ESP32-C3, existing alpha assets, partitions/CardID/NVS and mature drivers remain. No flashing, paid calls, production service/configuration/data changes. No serial device is currently present. Hardware recovery, wake/voice quality, CPU/heap/stack, power and soak acceptance must remain explicitly pending. All generated artifacts belong under DATA_ROOT/ai-passport/experiments/voice-experience-20261205. No new dependencies or external task tools.

## Correlated turns and continuity

Negotiate an optional `turn_ids` feature in hello. Legacy clients/servers retain their existing raw Opus and message shapes. In negotiated mode, each request uses a positive monotonic uint32 request_id. Client controls and all server turn events carry it. Binary audio in both directions has an eight-byte `PAT1`/big-endian uint32 envelope before its unchanged 1..1275-byte Opus payload. Strictly reject malformed/future identifiers and ignore stale completed/cancelled turn data. The shared Protocol API defaults to no correlation so MQTT and legacy paths retain their wire behavior.

Standalone cancellation stops local capture/playback immediately, enters Cancelling, sends a tagged abort and waits for a matching `cancelled:true` acknowledgement. Natural TTS stop cannot acknowledge cancellation. Old audio/JSON cannot affect the next turn. Acknowledged cancellation retains the socket and completed history; failures, unsupported peers or a bounded acknowledgement timeout retain the existing safe reconnect fallback. The server joins cancelled response work before acknowledgement/new response, and late response finalization cannot reset a newer turn.

## Optional recording endpointing

Add an off-by-default backend capability and an off-by-default device preference. Both plus turn-ID negotiation are required to activate it. This first experiment is a deterministic PCM energy endpoint detector on the backend, not a neural VAD. Decode existing Opus frames using the existing codec, retain no extra recordings, and use configurable bounded speech/silence/no-speech thresholds. Defaults: RMS 450, minimum voiced time 300 ms, trailing silence 900 ms, no-speech timeout 8 s. Silence/no speech cancels without provider invocation. Endpoint completion sends a tagged automatic listen-stop acknowledgement before response events; the device stops capture and drains encoding without sending a duplicate commit. Manual stop and automatic stop racing are idempotent. Keep the 60-second hard recording bound and manual controls. Live auto-submit is not enabled or exercised in this task.

## Wake and screen power policy

Standalone settings offer button-only, always wake, charging-only wake; migrate the existing wake boolean and use a safe legacy fallback. Charging-only stays disabled when battery/charging information is unavailable. Persist mode preferences separately from business state and keep defaults unchanged. Add optional idle screen timeout (off/30/60/120 seconds), default off. Dim only in eligible idle, preserve original brightness without overwriting its persistent setting, pause companion animation through the Display interface, and restore on voice/button/menu interaction. No deep sleep or Wi-Fi tuning based on unmeasured power claims.

## Measurement and evidence

Emit structured numeric-only device/backend trace stages keyed by a nonsecret boot trace ID and request ID. Never log credentials, audio or transcripts. Record connection, recording, upload, provider-visible events, first received/played audio, cancellation and drain. Device and backend monotonic clocks are independent: analyze durations within each clock domain and do not invent one-way network latency by subtracting their timestamps.

A streaming analyzer reads existing PassportPerf plus new trace lines, outputs JSON/CSV summaries (CPU, heap/largest block, stack minima, coverage, latency median/p95 and outcomes), ignores unrelated potentially sensitive log text and marks incomplete/mixed samples. A mock-only stress CLI exercises repeated correlated turns/cancels with no external provider; label its results simulation. A read-only recovery audit verifies explicitly selected retained 8 MiB backup/hash/optional identity evidence, reports absent serial hardware and keeps restoration/physical checks pending. It never opens a serial port or emits/executes a write command.

## Validation

RED→GREEN Python/C++ unit and production-handler probes; actual local WebSocket cancellation/history, stale IDs, legacy interoperability, endpoint/manual-stop races and no-speech/no-provider tests; parser/recovery privacy and malformed evidence tests. Run full host/vendor suites and pinned real builds for stable and standalone button/wake variants. Retain source/configuration/image/asset hashes and inspect physical segment ranges and source exclusions. Independent review, current-target checks, authorized PR/merge/post-merge verification and task-only cleanup complete the software work. Hardware measurements remain distinct.

# Personal Voice Terminal Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver a recoverable AI Passport voice terminal with authenticated LAN backend, Chinese Q&A and spoken responses.

**Architecture:** Import pinned FoloToy XiaoZhi firmware into a new private user-owned repository under firmware/. Keep the narrow computer-side WebSocket/Opus adapter under backend/. Preserve vendor hardware drivers; implement local provisioning, safe partition layout, runtime UI locales and provider adapters separately.

**Tech Stack:** ESP-IDF 6.1, C++/LVGL; Python 3.12+ asyncio, websockets, libopus; pytest; ASR/LLM/TTS adapters configured later.

**Spec:** [Approved design](../specs/2026-12-04-voice-terminal.md), [中文](../specs/2026-12-04-voice-terminal.zh-CN.md).

## Global Constraints

- ESP32-C3 rev1.1, 8 MiB flash, no PSRAM; mono 16 kHz audio.
- English default interface with persistent explicit Chinese switch; translate human-visible text in locale catalogs.
- No external tools in version one. Never send credentials to logs or commit them.
- Credentials: CONFIG_ROOT/projects/ai-passport-assistant. Outputs/builds: DATA_ROOT/ai-passport. Source: CODE_ROOT/ai-passport-assistant; task worktree: CODE_ROOT/.worktrees/ai-passport-assistant-voice-v1.
- Preserve device identity at flash 0x356000..0x359fff. Never automatically flash a generic merged image.
- No live provider calls until user designates account/configuration and accepts costs. Mock mode must run offline.
- First release requires computer online on same reachable LAN. Audio and transcripts are not retained by our backend; session history is RAM-only.
- Original and full-collection images are private recovery artifacts, not repository contents. Their device digest checks already passed; restoration remains untested.

## Review Focus

- Oversized/malformed frames or unsupported sample rates: reject with bounded memory and a usable error state.
- Disconnect or cancel during response: stop capture/playback, cancel backend generation, release buffers and recover.
- Slow backend or silent microphone: bounded recording/session limits, no indefinitely growing queues.
- Invalid auth, missing config or backend unavailable: no unauthenticated session or fallback to vendor cloud.
- Wrong device/image/partition overlap: refuse flashing and leave identity bytes intact.

## Task 1: Authenticated protocol backend and reproducible project

**Files:** root AGENTS.md, README.md, README.zh-CN.md, pyproject.toml, .gitignore, .github/workflows/check.yml; backend/passport_assistant/{config,server,protocol,session}.py; tests/test_{auth,protocol,session}.py; docs/{architecture,setup,setup.zh-CN}.md.
**Interfaces:** Config.load(path: Path) -> Config; serve(config: Config, provider: VoiceProvider) -> None; Session.accept(message: str|bytes) -> list[Event]; Session.abort() -> None.

- [ ] Inspect configured GitHub authentication and repo-name availability without printing tokens. Create private user-owned repo with minimal main, clone, fetch, and create one task worktree/branch. Do not initialize workspace root.
- [ ] Import approved design and plan, with public source copies sanitized of host paths. Record upstream revision 3ecff6fe829e33d9e98a6f4bcf8eab1ffa7002ba in NOTICE; inspect upstream AGENTS.md and nested instructions before touching firmware.
- [ ] Write failing tests: invalid/missing bearer token cannot connect; hello negotiates v1 Opus/16000 Hz/mono/60 ms; invalid JSON, unsupported rates and >64 KiB frames terminate safely; concurrent sessions stay isolated; abort stops pending events. Run pytest on these cases and observe failure.
- [ ] Implement bounded JSON/audio state handling using documented XiaoZhi protocol. Config must require device token and explicit bind address; secrets are read from external config. Bind tests to loopback on an ephemeral port. A session has at most 60 s input and 10 s queued audio; use backpressure/error rather than unbounded buffering. Do not log payloads.
- [ ] Run pytest tests/test_auth.py tests/test_protocol.py tests/test_session.py; require all pass. Commit as one testable backend task.

## Task 2: Offline voice pipeline and configurable real providers

**Files:** backend/passport_assistant/{audio,providers,pipeline}.py; backend/passport_assistant/__main__.py; tests/test_{audio,pipeline,providers}.py; docs/providers.md; config.example.toml.
**Interfaces:** VoiceProvider.transcribe(pcm: bytes, rate: int) -> Awaitable[str]; answer(messages: list[Message]) -> AsyncIterator[str]; synthesize(text: str, rate: int) -> AsyncIterator[bytes]; Pipeline.respond(session: Session) -> AsyncIterator[Event]. PCM is signed little-endian 16-bit mono, requested 16000 Hz. Protocol audio is raw Opus frames, not Ogg containers.

- [ ] Write failing tests for PCM/Opus roundtrip and frame boundaries, declared rate consistency, two-turn history, cancellation while synthesis runs, timeout cleanup, provider errors and audio limit. Verify failure with pytest tests/test_audio.py tests/test_pipeline.py tests/test_providers.py.
- [ ] Implement libopus encode/decode through a maintained binding or minimal audited ctypes wrapper. Add deterministic mock transcription/answer plus test audio fixture; label it mock, never claim it recognizes arbitrary speech. Fixture can use licensed vendor prompt for playback tests, retaining attribution. Use ffmpeg to resample fixtures offline.
- [ ] Implement provider interfaces and explicit configuration validation. Resolve the live vendor only after user choice; do not assume OpenAI-compatible text endpoints also support ASR/TTS. Add the chosen vendor adapter and official API references when selected. Mock mode performs zero network provider calls.
- [ ] Run audio/pipeline/provider tests, including an in-process WebSocket client exchanging a real Opus fixture. Confirm a second turn includes first-turn context and abort cancels producer tasks. Commit.

## Task 3: Board firmware, safe layout and provisioning

**Files:** firmware/ imported from pinned vendor source with MIT license/NOTICE and firmware/AGENTS.md; firmware/main/boards/folotoy/ai-passport/{config.json,ai_passport_board.cc}; firmware/partitions/passport-local-8m.csv; firmware/main/{application.cc,ota.cc}; firmware/main/boards/common/wifi_board.cc as necessary; firmware/main/local_terminal/{settings,locales,settings_ui}.{h,cc}; tools/{build_firmware,flash_device}.py; tests/test_flash_plan.py; firmware/scripts/tests/test_build.py.
**Interfaces:** FlashPlan.from_flash_args(path: Path, chip: str, flash_size: int) -> FlashPlan; FlashPlan.validate(identity_start=0x356000, identity_end=0x35a000) -> None. LocalTerminalSettings supplies backend URL/token and locale from NVS; no credential constants.

- [ ] Write failing tests refusing wrong chip/flash size, any segment crossing identity, out-of-range writes and mismatched artifact digests. Require no write command after any guard fails.
- [ ] Reuse board pins unchanged. Add a uniquely named local release variant and update canonical build selection as upstream requires. First release uses factory app (no OTA): nvs 0x9000 size 0x6000; phy_init 0xf000 size 0x1000; factory 0x10000 size 0x340000; cardid 0x356000 size 0x4000; assets 0x360000 size 0x4a0000. Validate actual app/assets sizes. Disable automatic OTA and vendor activation calls in this variant; no fallback cloud endpoint. Preserve the IDF core state machine and scheduled callbacks.
- [ ] Extend existing hotspot provisioning with local backend settings, without logging token/password. Store configuration in NVS. Require explicit endpoint and token before voice connects. Use certificate validation for WSS; prepare local trust provisioning if required. If LAN WS is used during bring-up, clearly record that it is unencrypted and keep it on the isolated intended network; do not expose it publicly.
- [ ] Implement runtime English/Chinese catalog for user-facing states and settings (vendor locale selection is compile-time, so adding a switch requires actual runtime routing). Ensure fonts contain Chinese glyphs and display layout wraps text. Keep English fallback. OK starts/stops/cancels; UP/DOWN adjust volume outside settings. Settings navigation uses existing keys and persists locale/volume. Do not add unsupported always-on wakeword.
- [ ] Install IDF 6.1 in task-specific external runtime directories after checking disk space. Build via canonical scripts/build.py with external output paths; if upstream hardcodes build/, adapt build output control and test it, do not leave generated products under source. Verify segmented flash args and asset sizes; run vendor host tests and touched-file formatting checks. Commit.

## Task 4: Device/backend bring-up and live provider selection

**Files:** tests/test_device_simulator.py; tools/smoke_client.py; docs/hardware-validation.md; provider-specific backend file/tests after selection; external per-device config and task outputs.
**Interfaces:** reuse serve, Pipeline and FlashPlan; smoke client emits protocol-v1 hello/listen/Opus/stop and validates STT/TTS order and cancellation.

- [ ] Run mock backend with real Opus fixture and verify auth, STT text, TTS start/sentence/audio/stop, continuous session, cancellation and reconnect. Fix failures before device writes.
- [ ] Recheck USB chip, current firmware/backup manifests and flash plan. Capture cardid hash locally without publishing identity. Preserve all original/full-collection backups. Use segmented writes only, never full-chip erase. This task is within user-authorized custom-firmware development; retain a documented rollback path.
- [ ] Flash and read back affected segments, boot, provision Wi-Fi via user-operated phone page and provision backend. Confirm screen/button/microphone capture and audible response on actual device. Identify any physical observations the user must supply instead of claiming them tested.
- [ ] Ask user for designated ASR/LLM/TTS service/config path and acceptable fees if still unspecified. Continue mock/offline checks while waiting. Do not request tokens in chat. Inspect only designated config. Implement and test selected provider adapter against official docs, then run one permitted live question.
- [ ] Test two Chinese questions with retained context, playback cancel, volume change, silent input, Wi-Fi dropout/reconnect, backend restart, device restart and locale persistence. Record source revisions, firmware hashes, backend revision and actual outcomes under task data directory. No latency/battery claim without measurement.

## Task 5: Recovery documentation, review and integration

**Files:** docs/{recovery,recovery.zh-CN,setup,setup.zh-CN}.md; READMEs; CI and tests as needed.
**Interfaces:** recovery uses verified private images and explicit device/size/hash checks; no identity or backup files committed.

- [ ] Document restoring original or full-collection firmware, preserving the image privately and checking its size/hash/device first. State that full restore rolls back later game/configuration changes. Test restore argument generation offline; any actual recovery drill must first preserve current configured voice firmware and configuration privately.
- [ ] Run all backend/guard tests and applicable vendor host tests; build the actual board variant. Check source for credentials, personal host paths, raw audio and generated outputs. Separate pass/fail from unobserved hardware checks.
- [ ] Request independent whole-branch review, fix material findings, and rerun affected checks. Verify actual user-owned push destination, outgoing commits and current main. Push task branch and create PR against the user's main, not upstream. If main advanced, validate combined result.
- [ ] After required checks pass, merge under standing authorization, verify merged source and the running firmware/backend revisions, remove only this task's branch/worktree and fast-forward clean main. Runtime services must use stable release paths outside temporary worktrees. Report PR, merge commit and remaining provider/hardware blockers precisely.

## Planning self-review

The plan covers the approved design's speech, UI, runtime language selection, provisioning, cancellation/reconnect, private data, identity preservation and recovery. Five review-focus failure classes have tests in tasks 1–4. Offline development does not depend on provider selection. Physical device acceptance remains mandatory. Source and runtime artifacts have separate roots. No work has been implemented or flashed for this new terminal yet.

## Execution review

Recommended: native execution in this session, followed by an independent whole-branch review. Hardware, firmware and protocol discoveries are tightly coupled; keeping one implementing context avoids repeated device ownership handoffs. User may instead select task-by-task subagent implementation. Writing-plans requires reviewing the concrete plan and choosing execution method before implementation.

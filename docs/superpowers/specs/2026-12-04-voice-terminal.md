# Personal voice terminal — first version

[简体中文](2026-12-04-voice-terminal.zh-CN.md)

Status: proposed design, awaiting user review. The user selected a device connected to their computer assistant, with voice Q&A first and personal tools later. This document is a planning artifact, not a firmware release.

## Outcome and acceptance

An AI Passport connects to a configured 2.4 GHz Wi-Fi network, records a question after a deliberate button action, sends it to a computer backend, shows returned text and plays the spoken answer. A second question retains the session context; cancel/interrupt returns to a usable state. Device and backend restarts recover without reflashing. Chinese conversation works. Successful build alone is insufficient: microphone capture, audible speech, display, provisioning and reconnect must be tested on the actual device.

## Approaches

1. Stock XiaoZhi service: fastest standard voice demo but limits control over personal integrations.
2. Reuse XiaoZhi's AI Passport hardware adaptation with our own computer backend: selected by user after recommendation; more initial setup, but owns the session and tool integration.
3. Build audio/network firmware from scratch: more board and audio work, with little benefit for the first version.

## First release scope

Use the existing microphone, ES8311 codec, speaker, 240x320 screen and three keys. Start with deliberate push-to-talk or click-to-start/stop recording, whichever the board adapter supports reliably; no always-listening requirement. UP/DOWN adjust playback volume outside menus. OK controls recording; another OK during playback cancels the response. Settings expose English/Chinese language selection, volume and network provisioning. English is the default interface, language choice persists, Chinese speech is supported. Show connection, listening, thinking, speaking and failure states, plus readable user/assistant text. Prefer streaming responses over large audio buffers.

Computer backend is a dedicated local process reachable on the LAN, not access to this chat session or a promise of a Codex control API. Use the documented XiaoZhi WebSocket/Opus protocol and an existing compatible backend if maintainable; otherwise a narrowly scoped protocol adapter. Keep ASR, model and TTS behind provider interfaces. Do not guess existing credentials or reuse unrelated projects' credentials. The selected provider, account and any paid usage must be confirmed before real calls; use a mock transport for offline development. No new subscription or account purchase is authorized.

No external tools are enabled in version one. Later read-only notes/tasks integrations need an explicit allowlist and task-specific authorization; messaging, orders and arbitrary shell execution are outside this release.

## Connection, configuration and data

The device uses Wi-Fi; the computer must be online and reachable. Provision network credentials via the compatible hotspot setup page, not committed firmware constants. Backend URL and per-device authentication token are provisioned locally. Restrict backend to the intended LAN and require authentication; select transport protection compatible with the device and backend during implementation. Do not expose an unauthenticated internet endpoint. Phone hotspot and hosted backend can follow after LAN validation.

Source proposal: a new user-owned ai-passport-assistant repository, with task worktree and PR workflow. Pin vendor revisions and honor licenses. Keep source hardware-independent where practical; separate board drivers, UI and protocol/backend code. Store credentials under CONFIG_ROOT/projects/ai-passport-assistant, runtime/build/audio artifacts under DATA_ROOT/ai-passport, and never commit secrets. Logs omit credentials and audio/transcripts by default; session memory stays in RAM and a new backend session clears it. Audio is streamed transiently and not retained by our backend; disclose provider processing after choosing a provider. Generated private design files remain under the existing data root until the repository is created.

## Hardware and recovery

Measured chip: ESP32-C3 rev1.1, 8 MiB flash, no PSRAM. Existing audio rate: 16 kHz. Adaptation source: https://github.com/FoloToy/folo-ai-passport-xiaozhi . It explicitly supports this board, but hardware compatibility and resource use still require validation. Current upstream requests IDF 6.x; inspect and pin a compatible revision before installing a toolchain.

Both original lobstergo-0.6.2 and current locally modified full-collection images are preserved. The current 8 MiB image passed device digest verification. It is a modified build; it does not contain official rare issuance receipts. Before any replacement flash, inspect flash_args and partition overlaps, preserve cardid identity at 0x356000..0x359fff, and ensure a complete restoration path. Never use a generic merged image without reviewing what it overwrites. Version one's replacement firmware does not need to run Lobster GO simultaneously. Restoring its full image restores the backed-up game state.

## Implementation choices and milestones

Builder decides concrete backend package, protocol adapter, streaming chunk sizes and UI layout after inspecting dependencies and memory constraints. Verify license, pinned revisions and documented APIs. Start with backup verification (complete), then hardware/protocol/build feasibility, mock backend integration, actual microphone/speaker tests, and provider connection after configuration confirmation. Finish with end-to-end Chinese questions, cancellation, Wi-Fi loss/reconnect, restart and recovery checks. Publish source changes only through the user's repository workflow. Do not claim voice quality, latency or battery life until measured.

Before implementation: user reviews this design. Before live model calls: user designates provider/configuration and acceptable costs. Those are actual missing inputs, not repeated merge authorization.

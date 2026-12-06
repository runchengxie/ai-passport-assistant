# AI Passport DeepSeek Maid

[简体中文](README.zh-CN.md)

A DeepSeek-maid-themed whale voice companion for the **FoloToy AI Passport**. The badge handles wake detection, recording, playback and character animation; a computer runs the conversation and speech services. Use buttons or opt into wake → speak → automatic submission → reply on both device and backend.

The backend provides offline tests, OpenAI voice Q&A, a selected GPT-Live voice, on-demand search and optional conversation/notes. The project name identifies the character theme; model selection remains configurable. Basic display, button and wake-triggered automatic mock replies passed physical checks. Live-model operation, recognition accuracy, battery life and endurance require separate evidence. See [voice-experience validation](docs/voice-experience.md), [hardware records](docs/hardware-validation.md) and [project naming compatibility](docs/project-identity.md).

## Get started

1. Follow [setup](docs/setup.md) for the Python backend, audio dependencies and device configuration. Offline mode makes no model calls.
2. Firmware installation is a manual developer workflow, not a one-click installer. Read [recovery](docs/recovery.md), create your own verified full backup and trusted release manifest, and preserve the device identity partition before any write.
3. Enable [paid voice Q&A](docs/openai-live.md), optional [web search](docs/web-search.md), or the [selected GPT-Live voice](docs/gpt-live-voice.md). Keep API keys on the computer.

The firmware targets the AI Passport ESP32-C3 variant with ESP-IDF6.1.1. For development, install `.[test]` and run `python -m pytest`; see [architecture](docs/architecture.md), [companion controls](docs/companion-ui.md), and [firmware changes](docs/firmware-changes.md).

## Scope and licensing

Use the backend on a trusted LAN; its authenticated badge connection uses plaintext WebSocket by default. Cloud API calls are paid and require explicit configuration. Original device backups, identity data, personal configuration, private custom voice IDs and runtime recordings are not included.

Owner-authored code is [MIT licensed](LICENSE). Imported components retain their original MIT/Apache-2.0 notices. Whale artwork is supplied separately under its documented **CC BY-NC-SA4.0** terms; the code license does not grant commercial rights to that artwork. See [licensing and attribution](docs/licensing.md) and [NOTICE](NOTICE).

[Optional conversation and voice notes](docs/companion.md).

[B1 foundation and optional WakeNet experiment](docs/wakenet-analysis.md)

[Independent B1 firmware and compact assets](docs/standalone-firmware.md)

[Correlated turns, diagnostics and optional automatic submission](docs/voice-experience.md)

[Dedicated firmware memory work and streaming-renderer experiment](docs/performance-analysis.md)

[Optimization and validation follow-up](docs/optimization-follow-up.md)

[Experimental USB bridge](docs/usb-transport.md) · [Community references and interface proposal](docs/community-reference.md)

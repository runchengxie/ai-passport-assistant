# AI Passport Assistant

[简体中文](README.zh-CN.md)

A personal voice terminal for the FoloToy AI Passport: press a button, send speech to your computer, read and hear the answer. This project is under development. The offline backend and protocol tests pass, and the firmware has booted on the device. LAN connection, audible prerecorded playback, cancellation and volume have been confirmed on the actual device. Offline playback remains the default. Explicitly authorized [repeated OpenAI Q&A](docs/openai-live.md) and [one-use testing](docs/openai-once.md) are available; real API/device acceptance is recorded separately.

- [Design](docs/superpowers/specs/2026-12-04-voice-terminal.md)
- [Implementation plan](docs/superpowers/plans/2026-12-04-voice-terminal-plan.md)
- [Setup](docs/setup.md)
- [Hardware validation](docs/hardware-validation.md)
- [Whale companion and voice settings](docs/companion-ui.md)
- [Recovery](docs/recovery.md)

Source code contains no device backups or credentials. Version one provides Q&A, with no external task tools enabled.

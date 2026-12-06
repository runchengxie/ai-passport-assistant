# Read-only offline startup check

Add `python -m passport_assistant.doctor` alongside the existing runtime CLI. Reuse `Config.load`, `OpusCodec`, and the actual runtime CLI for explicitly selected offline start. Resolve defaults only from configured absolute CONFIG_ROOT/DATA_ROOT; explicit paths remain available on every platform. Do not create, migrate or overwrite files, inspect provider credentials, connect to devices, or probe network ports.

Validate configuration without echoing parser errors or secret values; reject the published placeholder token. Check readable nonempty PCM16 fixture, configured TLS inputs using the runtime TLS loader, runtime Python packages, and an Opus encode/decode round trip. Describe local, USB companion, standalone and WakeNet firmware choices without claiming to detect installed firmware. Default to checks; `--start-offline` starts only after success and forwards exactly the checked config/audio to the existing CLI.

Plan: write failing behavior tests; implement the narrow doctor module; document paired English/Chinese usage and firmware selection; run full backend and vendor test suites. Raw PCM has no header, so sample rate/channels cannot be inferred. ffmpeg is a preparation dependency, not required once PCM exists.

# Setup

[简体中文](setup.zh-CN.md)

Use Python 3.12 or newer and install the project with `python -m pip install '.[test]'` in a dedicated environment outside the source checkout. Run `python -m pytest` for backend tests. libopus and ffmpeg are needed for audio tests.

Store private configuration under CONFIG_ROOT/projects/ai-passport-assistant and runtime/build output under DATA_ROOT/ai-passport. Configured roots must be explicitly passed to tools. Do not commit tokens, Wi-Fi passwords, firmware dumps or recordings.

## Offline bring-up

Generate a random device token in private `server.toml` and use a private LAN bind address. The token is independent of the OpenAI API key. Run:

```sh
python -m passport_assistant --config "$CONFIG_ROOT/projects/ai-passport-assistant/server.toml" --audio "$DATA_ROOT/ai-passport/fixtures/welcome-16k.pcm"
```

Create the speech fixture from the attributed vendor prompt with ffmpeg (`-ar 16000 -ac 1 -f s16le`). The fixture is a prerecorded hardware test, not synthesized model output. This initial local variant uses unencrypted LAN WebSocket transport; do not expose it to the internet. WSS certificate provisioning is deferred until remote operation.

After flashing, connect the phone to the `Passport-*` hotspot. If backend settings were not preprovisioned, first open `http://192.168.4.1:8080` and enter the LAN backend URL and device token; then open `http://192.168.4.1` to configure Wi-Fi. Backend settings must be saved before Wi-Fi exits setup mode. Do not enter the OpenAI API key on either device page.

OK starts recording; OK again submits it; OK during playback cancels. UP/DOWN change volume. Hold OK while idle for settings; UP/DOWN select, OK applies language, Wi-Fi setup or Back. Changing UI language does not change microphone data or protocol fields.

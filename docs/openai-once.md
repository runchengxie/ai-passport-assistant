# One OpenAI voice test

[中文](openai-once.zh-CN.md)

This opt-in mode permits one short speech-to-speech call to `gpt-realtime-2.1-mini`. It uses the existing firmware and LAN backend. The OpenAI key stays on the computer in the private provider configuration. Native audio understanding is used; no separate transcription or Speech API request is made.

Input must contain 0.12–4.98 seconds (2–83 Opus frames). The backend resamples mono PCM16 from 16 to 24 kHz, disables automatic turn detection, verifies the session acknowledges a 512-token output limit, then commits audio and creates exactly one response. The service connection closes before playback. Output is bounded to 12 seconds, resampled to 16 kHz and paced to the device. Audio and transcripts are not retained.

Use the normal offline command with these two additional arguments:

```sh
--openai-once "$CONFIG_ROOT/projects/ai-passport-assistant/providers.toml" \
--attempt-file "$DATA_ROOT/ai-passport/runtime/openai-once/attempt.json"
```

Create a private runtime directory first. `providers.toml` requires `[openai] api_key`, optional `voice` (`marin` or `cedar`), and the official `https://api.openai.com/v1` endpoint. Existing unused model fields are accepted; the approved smoke-test model is fixed in code.

The receipt is created exclusively before any provider connection. It remains present after success, failure, cancellation or process exit. All subsequent turns, including after restart with the same receipt path, use offline playback. Never delete the receipt or change its path to retry without a new user authorization. A crash may leave status `reserved`; this still prevents another call. Metadata contains model, outcome, allowlisted error category and token totals only, with no key, audio or transcript.

The user authorized one test targeting less than USD0.10. Duration/token limits control exposure but are not a provider-side dollar budget. Actual charges and model availability depend on the account. No automatic retry or continuous paid conversation is enabled. A failure may still incur partial usage. When running this mode, clearly tell the user that the returned voice is AI-generated.

Official protocol and pricing references (checked 2026-12-04): [Realtime conversation flow](https://developers.openai.com/api/docs/guides/realtime-conversations), [WebSocket authentication](https://developers.openai.com/api/docs/guides/voice-websockets?api=realtime), [client events](https://developers.openai.com/api/reference/resources/realtime/client-events), [model pricing](https://developers.openai.com/api/docs/models/gpt-realtime-2.1-mini).

The first physical attempt failed; no response or usage receipt was obtained. Read-only model access succeeded through the host proxy, while a direct unauthenticated route probe failed. The user service had no proxy variables, unlike the shell. The deployment now explicitly forwards the required proxy environment. The consumed receipt is retained; another voice attempt requires fresh authorization. Real AI playback acceptance is pending. Automated tests use an injected transport and make no paid requests. Broader multi-turn conversation, remote WSS and inherited English firmware prompts remain outside this smoke test.

When launching under a user service manager, explicitly pass required `HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY` and lowercase equivalents, together with `NO_PROXY`/`no_proxy`, from the intended launch environment. A systemd user service does not inherit the launching shell automatically. Do not print proxy values; they may contain credentials. Verify route/model access with read-only requests before arming an authorized generation test.

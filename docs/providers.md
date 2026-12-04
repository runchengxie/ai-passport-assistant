# Voice providers

The first accepted milestone is offline playback. Mock mode accepts microphone audio but returns a fixed transcript and prerecorded reply; it does not recognize speech or answer questions.

The user selected OpenAI and authorized one short `gpt-realtime-2.1-mini` smoke test targeting less than USD0.10, with automatic offline restoration. See [one-use setup and limits](openai-once.md). Store a single API key in the private `[openai]` section of `CONFIG_ROOT/projects/ai-passport-assistant/providers.toml`. Never commit it or send it in chat. Live calls are not enabled by the offline command. Provider configuration is validated only after explicit live enablement.

Current API references checked during implementation:
- [Recorded speech transcription](https://developers.openai.com/api/docs/guides/speech-to-text): `gpt-transcribe` for bounded recordings.
- [Speech output](https://developers.openai.com/api/docs/guides/text-to-speech): legacy Speech models are scheduled for shutdown January 6, 2027; use the recommended Realtime workflow for a new live integration rather than building on deprecated models.
- [Responses API](https://developers.openai.com/api/docs/guides/text).

The bounded Realtime adapter is implemented; actual account access and physical AI playback remain unverified. The standard offline command never calls it. AI-generated voice must be identified as such in the final user interface. OpenAI credentials stay on the computer, not the badge. Local backup files include device identity and must remain private.

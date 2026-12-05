# Selected GPT-Live speech voice

[中文](gpt-live-voice.zh-CN.md)

This optional speech layer uses `gpt-live-1.1` to read an answer in your privately selected prompt-generated voice. Realtime still interprets microphone audio and produces a text answer, including on-demand search when enabled. It does not generate the old voice's audio first. This is a button-driven voice pipeline, not a full-duplex GPT-Live conversation.

## Configure

Keep the existing [live provider configuration](openai-live.md). Create your own adult voice using the official [prompt-to-voice guide](https://developers.openai.com/api/docs/guides/custom-voices#create-a-voice-from-a-description), and save the returned metadata JSON privately. Prompt-created voices work with GPT-Live, not Realtime. Do not publish the voice ID or another user's private metadata.

Place a private `voice-selection.toml` alongside the metadata:

```toml
[selection]
model = "gpt-live-1.1"
voice_metadata_file = "voice.json"
```

The metadata file is the saved creation response with `id`, `type = "prompt"`, and the original `prompt`. Use owner-only permissions for private configuration. Add this flag to the existing `--openai-live` command:

```sh
--gpt-live-voice-selection "$CONFIG_ROOT/projects/ai-passport-assistant/voice-selection.toml"
```

Search remains separately opt-in with `--web-search --search-report ...`. Report output cannot replace configuration, audio or selected-voice inputs, including aliases. Reuse the existing provider key; no second key is embedded in the selection or on the badge. Proxy environment variables must reach the service as with the existing backend. Serve source from a stable release directory.

## Operation and limits

Each button-submitted question is independent. The existing 60-second recording limit and cancel/volume controls remain. The custom Live voice is selected on the computer; the badge's built-in Realtime voice/style menu does not change this private custom voice. Remove the new flag to return to the prior Realtime audio mode.

A fresh GPT-Live session starts for each short answer, with `store: false`,16kHz mono PCM and no delegated tools. Only the generated answer text goes to this speech layer. It streams encoded audio to the badge, then closes after1.2seconds of detected quiet; a no-audio gap is also handled. This experimental silence heuristic can affect unusually long pauses. A session has a45-second total deadline,10-second startup/speech-start deadlines and8-second normal-close deadline. Output is bounded to24seconds and text to200characters. Cancellation requests closure, waits at most2seconds for finalization, and closes the socket. There are no idle paid sessions or automatic retries. The existing overall backend response timeout also applies.

Voice sessions are billed by duration; reasoning and search have separate costs. Logs retain sanitized categories, token totals and finalized voice-session duration, not questions, answers or recordings. Do not infer device playback quality or full duplex from generated audio; actual observations are recorded in [hardware validation](hardware-validation.md).

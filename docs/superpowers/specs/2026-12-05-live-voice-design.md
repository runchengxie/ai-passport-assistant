# Selected GPT-Live voice on the badge

The user selected the prompt-created clear/light adult Mandarin feminine voice, then authorized advancing voice deployment, search completion and public release preparation together. Preserve the current button workflow, whale UI, Wi-Fi and identity. The user handed routine implementation choices to the agent; proceed natively without another per-step approval loop.

## Approach

First release: existing Realtime speech-input/reasoning and bounded search produce text only; GPT-Live-1.1 speaks that answer in the selected voice. This uses the new voice model as the speech layer, not a full-duplex conversation migration. The custom voice cannot be used by Realtime. This avoids replaying a recorded minute to Live at real-time speed and avoids firmware/AEC changes. Alternative full-duplex streaming changes capture/playback semantics and needs separate hardware validation; defer it.

## Contract

- Optional explicit CLI configuration; old Realtime audio path remains available for rollback.
- Voice ID/prompt come from private selected metadata; API key remains in the existing provider configuration.
- Text-only Realtime supports the same one-search/two-response limits and no automatic retries.
- GPT-Live uses16kHz PCM, no storage, client delegation without tools, one fresh bounded session per answer. Read only the supplied short answer.
- Stop after speech followed by1.2seconds of low-energy PCM, or at24seconds output;45seconds total Live deadline,10seconds startup and8seconds graceful-close deadline. No idle persistent paid session.
- Stream 60ms Opus packets to badge and close on cancel/disconnect. Keep only bounded PCM buffers, no user transcripts/recordings in logs or files.
- Validate actual startup configuration before sending silent input. Never expose provider error messages. Distinguish incomplete close/failure safely.
- One combined physical check for search, selected voice and cancel after deployment; record unmeasured behavior honestly.

## Publication boundary

Independent public-preparation branch owns root MIT license, third-party notices and concise bilingual README. Do not commit private voice IDs, metadata, provider config, backups, recordings or audition receipts. Integrate providers before dependent code and complete public readiness checks before changing repository visibility.

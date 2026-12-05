# Conversation and voice notes

[简体中文](companion.zh-CN.md)

This optional mode keeps three completed question/answer pairs for ten minutes within the current device connection. Ordinary dialogue and raw recordings are not written to disk. A disconnect starts a fresh conversation. Each submitted recording adds one paid `gpt-4o-mini-transcribe` request before Realtime reasoning and GPT-Live speech; no automatic retries occur.

Create an owner-controlled data directory outside Git, then add `--companion-directory "$DATA_ROOT/ai-passport/companion"` to the existing [selected Live voice command](gpt-live-voice.md). This requires `--gpt-live-voice-selection`. Keep the directory private (`0700`). The dedicated database uses `0600`. Back it up separately if you want to retain explicit records; flash backups do not contain it.

| Say | Effect |
| --- | --- |
| “Remember: I prefer short answers” | Save an explicit memory, used as context in subsequent answers |
| “Take a note: visit the coast this weekend” | Save a note |
| “List memories” / “List notes” | Speak the count and most recent record |
| “Delete record 12” | Delete that memory or note; clear current short context |
| “Clear memories” / “Clear notes” | Delete all records in that category; clear current short context |
| “New conversation” | Clear short context only |

Commands are matched at the start of the whole recognized phrase, not inferred by a model. Speech recognition can mishear them: check the on-screen transcript. Deletion needs transcription but no reasoning request. A saved command takes effect before its acknowledgment is played, so cancelling speech does not undo it. Maximum 50 memories, 200 notes and 1000 characters per record. Only explicit memories are sent with ordinary questions; notes stay local unless you read/export them.

View or search notes locally; export JSON by redirecting the output to a private file outside Git:

```sh
python -m passport_assistant.companion --directory "$DATA_ROOT/ai-passport/companion" --kind note --search coast
```

Do not place real notes in issues, logs, demos or screenshots. The local CLI output is private. The existing bearer token identifies a single trusted owner; this is not a multi-user service.

## Always-on hosting

The backend can run on an always-on Linux computer with Python 3.12+, ffmpeg and libopus. Install dependencies from `pyproject.toml`, copy private configuration separately, and use a stable release directory rather than a task worktree. Start the same tested command with the new host's private IP, update the badge endpoint and verify microphone, search, playback and cancellation before retiring the old host. The host also needs reliable outbound HTTPS/WebSocket access to OpenAI.

See the [systemd user-service template](../deploy/ai-passport-assistant.service.example). Replace every placeholder before installing under `~/.config/systemd/user/ai-passport-assistant.service`; run `systemctl --user daemon-reload` and `systemctl --user enable --now ai-passport-assistant`. Check `loginctl show-user "$USER" -p Linger` for operation without a login. On hosts where it is disabled, enabling linger is a separate local administrative step.

For a systemd user service, put the complete command in `ExecStart`, use `UMask=0077`, `Restart=on-failure`, a stable `WorkingDirectory` and `PYTHONPATH`, and supply required proxy variables privately. Restarting does not replay questions. Automatic startup after logout/reboot depends on the host's user-service/linger setup; do not assume a transient service survives reboot. Do not open the current plaintext LAN WebSocket to the Internet: a remote deployment needs a trusted TLS endpoint and certificate validation on the badge first. No remote host has been provisioned by this feature.

The current whale UI already displays listening, thinking, speaking and error animation states. This feature does not add full-duplex audio, wake words or new artwork.

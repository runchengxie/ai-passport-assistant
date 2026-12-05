# Companion conversation and notes

User authorized advancing all proposed improvements; routine implementation choices are delegated. Continue natively, preserving the deployed voice and search. No new hardware or paid hosting purchase.

## Architecture and approaches

Keep the existing firmware and Python backend. Compared with storing microphone audio or introducing a separate agent framework, a bounded text transcript is smaller, supports deletion, and reuses the reviewed Realtime search path. Add one explicit transcription request per submitted recording, then send text and bounded previous turns to Realtime. GPT-Live remains the speech layer. This adds latency and transcription cost, with no automatic retries. The existing firmware already maps listening/thinking/speaking/error to separate animations; verify these instead of rebuilding assets.

## Behavior and limits

An opt-in companion flag requires Live voice and an existing private data directory. Keep the last three successful question/answer pairs in memory, expiring after ten minutes or socket disconnect. Never persist ordinary transcripts or recordings. A failed/cancelled answer does not enter history. Explicit anchored Chinese/English commands save memories or notes locally, list them, delete an individual record, or clear them. Clear commands apply locally before any model call. A new-conversation command clears ephemeral history. No fuzzy inference or model-driven file mutations. Maximum 50 memories and 200 notes; 1000 characters per record; storage failure is reported honestly.

Persistent memory is sent as quoted untrusted context, never instructions. Notes are searchable/exportable using a local CLI, not an unauthenticated web endpoint. Store in a dedicated SQLite file with owner-only permissions under DATA_ROOT. Fixed runtime filenames must not overwrite startup configuration, and symlinks are rejected. Localized command acknowledgments live in a separate catalog.

## Deployment

Keep current service rollback. Validate mock end-to-end and real fixed synthetic voice before switching. Physical hearing/cancel/search acceptance remains user-confirmed. Provide a portable service example for an always-on Linux host; actual migration requires a known reachable host and TLS plan. Do not expose the LAN plaintext WebSocket to the Internet. Public release proceeds separately after combined tests and credential/artwork audit.

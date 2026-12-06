# Recording feedback and retry guidance

The device distinguishes connection setup from reply generation and shows recording instructions when entering Listening. English and Chinese guidance explains when to speak, how to submit, and how to retry specific recording failures.

## Scope and decision

Inspection found no existing microphone amplitude or activity snapshot exposed to the display. Listening currently confirms the capture state, not receipt of sound or successful speech recognition. Do not add a speculative audio observer while investigating heap corruption. A measured microphone activity indicator remains deferred until its bounded telemetry and device behavior can be validated.

Use existing status transitions and catalog keys. Show the recording subtitle once per entry to Listening, then replace it with cancellation guidance when reply generation starts; repeated status refreshes must not rewrite the subtitle. Track ownership of temporary hints explicitly: leaving Listening/Thinking clears an owned hint, while a real chat message relinquishes ownership and remains visible after cancellation or return to Ready. Keep the animation timer, audio paths, request IDs and turn-generation handling unchanged. The display base methods retain their existing LVGL locking. The whale renderer and static menu behavior are outside this patch.

Error text provides a concrete next action: move closer after no speech, record again for invalid audio, and submit a shorter recording after timeout. Invalid audio does not by itself prove a microphone hardware failure. Never display arbitrary provider diagnostics.

## Implementation and validation plan

1. Add host tests that execute the production SetStatus method and catalog. Observe failures before implementation.
2. Update localized catalog copy and add the entry-only recording subtitle.
3. Verify locale selection, repeated status updates, menu suppression and state separation. Run the full Python suite and vendor build tests.
4. Parent task compiles the actual C3 variant and performs hardware validation. Check text fit, recording/submission/cancellation/retry, both languages, and memory behavior on device. No hardware or service changes are authorized for this subtask.

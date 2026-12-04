# Authorized one-shot OpenAI follow-up

Continuation of the approved voice-terminal plan, task 4. The user confirmed offline audio/buttons/Chinese UI and authorized exactly one short `gpt-realtime-2.1-mini` test targeting less than USD0.10, with automatic offline restoration. No firmware change or new continuous billing is authorized.

1. Add transport-injected Realtime adapter and persistent exclusive one-use gate. Validate 5-second input, 512 output tokens, 12-second audio output and cancellation/timeout cleanup with failing then passing tests.
2. Add explicit CLI opt-in using existing private provider config and an external persistent receipt; document limits and recovery in English/Chinese. Keep audio/transcripts out of retained state.
3. Run full tests and independent feature review, fix material findings. Publish a stable backend release, arm one test on the existing LAN endpoint and obtain actual device playback feedback. Consume authorization on any provider attempt, with no automatic retry.
4. Record actual outcome, return to offline mode, verify CI on the combined current main, integrate under standing authorization and clean only this task's branch/worktree.

Existing source/firmware preservation, private configuration, no external task execution, and backup boundaries continue to apply. Native Realtime audio replaces separate ASR/text/TTS calls for this one test, based on current official documentation. Review receives the bounded feature diff, not the earlier full hardware import.

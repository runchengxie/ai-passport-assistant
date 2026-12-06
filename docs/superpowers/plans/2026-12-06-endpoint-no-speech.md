# Short-phrase endpoint false-negative correction

**Goal:** Accept normal short speech with brief low-energy consonants/pauses without lowering the RMS threshold or treating silence as a request.
**Baseline:**20e3a66; task fix/endpoint-no-speech. No firmware/partition/provider/config changes.

## Observed failure

A controlled offline device test successfully decoded voice (maximum RMS1383, quiet roughly72–110) and replied when the owner spoke continuously near the microphone. A natural short phrase failed with12 frames above threshold450 (720ms total) but a maximum consecutive run of240ms. The detector required uninterrupted300ms and reset all evidence at every weaker frame. This isolates an onset classification error, not a permanently silent microphone. Only numeric RMS/frame counters were retained; no speech or transcript was saved and no model was invoked.

## Smallest change

Count the configured minimum voiced duration within a sliding window twice that duration, rounded to60ms frames. Default: five voiced frames within ten frames (300ms voiced within600ms). The maximum configuration stores100 boolean frames. Threshold450,900ms trailing silence and8000ms no-speech deadline remain unchanged. Once speech is latched, existing trailing-silence submission remains unchanged. Widely spaced noise must expire from the window rather than accumulating over the full recording.

- [x] Regression accepts four voiced frames, one quiet frame, then three voiced frames; old algorithm fails.
- [x] Reject silence, subthreshold audio, four-frame impulse and widely spaced noise.
- [ ] Controlled candidate device test: natural phrase succeeds; silence remains rejected.
- [ ] Full regressions, independent review, exact-head PR/main checks, merge, stable backend deployment, live acceptance and task-only cleanup.

Temporary offline test servers restore the authorized live service on exit. Production releases must use merged source and stable DATA_ROOT release directories. Do not change model/voice configuration or auto-submit paid retries.

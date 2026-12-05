# Dedicated memory optimization implementation plan

> Execution: use executing-plans task by task; parallel investigation uses explicit file ownership. Reviewed integration follows standing owner authorization.

**Goal:** Improve wake-idle memory headroom while preserving the working standalone voice experience.
**Architecture:** Codec-worker-owned lazy handles and asynchronous release acknowledgement before WakeNet restoration. Legacy path remains eager; renderer redesign stays an independent measured experiment.
**Tech Stack:** ESP-IDF6.1.1, ESP-SR2.4.7, C++23 and existing host test tools.
**Spec:** docs/superpowers/specs/2026-12-05-low-memory-design.md

## Constraints and review focus

No partition/identity/artwork/audio-quality changes, stack cuts or speculative memory claims. Preserve capture/playback generations, nonblocking main ownership, decoder locking and retryable allocation. Keep raw data/outputs under DATA_ROOT/ai-passport/experiments/low-memory-20261205. Guard changed lifecycle to standalone.

- [ ] Test and implement lazy/released codec ownership and Lite PCM capacity lifecycle.
- [ ] Integrate nonblocking wake rearm gate and numeric resource observations.
- [ ] Full regressions, pinned wake build, independent review and exact-source manifests.
- [ ] Offline device validation against retained pre-change logs; distinguish actual savings from unmeasured soak/power.
- [ ] Record streaming-render/stronger-compression feasibility and custom-word evidence separately.
- [ ] Validate against current main, PR/check/merge/postmerge and task-only cleanup.

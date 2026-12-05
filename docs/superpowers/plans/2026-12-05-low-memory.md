# Dedicated memory optimization implementation plan

> Execution: use executing-plans task by task; parallel investigation uses explicit file ownership. Reviewed integration follows standing owner authorization.

**Goal:** Improve wake-idle memory headroom while preserving the working standalone voice experience.
**Architecture:** Codec-worker-owned lazy handles and asynchronous release acknowledgement before WakeNet restoration. Legacy path remains eager; renderer redesign stays an independent measured experiment.
**Tech Stack:** ESP-IDF6.1.1, ESP-SR2.4.7, C++23 and existing host test tools.
**Spec:** docs/superpowers/specs/2026-12-05-low-memory-design.md

## Constraints and review focus

No partition/identity/artwork/audio-quality changes, stack cuts or speculative memory claims. Preserve capture/playback generations, nonblocking main ownership, decoder locking and retryable allocation. Keep raw data/outputs under DATA_ROOT/ai-passport/experiments/low-memory-20261205. Guard changed lifecycle to standalone.

- [x] Test and implement lazy/released codec ownership and Lite PCM capacity lifecycle.
- [x] Integrate nonblocking wake rearm gate and numeric resource observations.
- [x] Full regressions, pinned wake build, independent review and exact-source manifests.
- [ ] Offline device validation against retained pre-change logs; distinguish actual savings from unmeasured soak/power.
- [x] Record streaming-render/stronger-compression feasibility and custom-word evidence separately.
- [ ] Validate against current main, PR/check/merge/postmerge and task-only cleanup.

## Execution record

Owner: workspace owner; task source baseline233cbc9, combined with renamed-project main07a4001. Runtime dependencies: ESP-IDF6.1.1, ESP-SR2.4.7, existing project Python environment and private DATA_ROOT/ai-passport artifacts. Retirement: merge and clean the task worktree only after applicable checks and basic optimized-device lifecycle acceptance; preserve work while physical confirmation is pending.

- Repository naming is merged in PR14 and GitHub renamed; existing module/service/config/data identities retained.
- Stable continuous-paid backend is deployed from mergede537b5d, endpointing/IDs enabled, search off; authenticated health and user-confirmed real answer/selected voice passed. No provider switch to DeepSeek was made.
- 250 host tests and vendor83/27 passed; independent review found no important issue. Deterministic release/enqueue regression added and passed.
- Both actual wake and legacy compatibility builds passed. Wake application2,346,848 bytes (+1,040 versus static-menu baseline); static DRAM107,670 unchanged; assets unchanged.
- Streaming probe:200frames/22,400rows exact; host workspace992bytes. No production renderer replacement or target-RAM/CPU claim.
- Full current-device backup verified before app-only trial. Bootloader, partitions, assets, NVS/CardID preserved. Trial source93b2c9e installed/readback verified.
- First optimized startup samples show around78KiB free internal heap /56KiB largest block, versus around34KiB /10KiB in the preceding connected baseline. Different connection/turn history limits attribution; repeated actual codec-release observations and physical roundtrips are still required before claiming the full difference as savings.
- The owner was asked to perform3 real wake/reply cycles plus interrupt/rearm; awaiting reply. PR15 remains open until that basic lifecycle acceptance, then final measurements/documentation/integration.

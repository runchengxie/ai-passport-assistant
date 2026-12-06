# Remaining low-level runtime work

> Execution: independent renderer/audio investigations use dispatching-parallel-agents with disjoint ownership; root owns validation integration, documentation, hardware/service/Git actions. Review whole branch before standing-authorized integration.

**Goal:** Advance exact bounded rendering, reduce proven audio allocation churn, and strengthen device resource evidence.
**Architecture:** Existing dedicated application/audio/LVGL layers; candidate adapters/pools remain separate until exactness and target evidence justify adoption.
**Tech Stack:** ESP-IDF6.1.1, ESP-SR2.4.7, pinned LVGL, C++23/Python.
**Spec:** docs/superpowers/specs/2026-12-06-deep-runtime-design.md

## Review focus

No appearance/alpha/voice/identity/config changes. Renderer rejects malformed streams and matches clipped endpoints and neighbor rounding. Reused buffers never cross active generations or outlive ownership. Wake-idle resources remain reclaimable. Source revision and artifact identity are retained; host metrics never become device/power claims.

- [x] Exact renderer differential experiment and actual-pack report; identify safe production boundary.
- [x] Audio allocation audit, failing ownership/lifecycle tests, measured reuse/pool candidate, targeted regressions.
- [ ] Retained long-window numeric analysis, current-device baseline, meaningful stress/cancel/reconnect coverage; clearly mark remaining gestures and meter prerequisite.
- [ ] Full host/vendor tests, touched-file format, affected target builds, fresh review and guarded hardware acceptance if firmware changed.
- [ ] Current-main PR checks/merge, deployment verification where applicable, task-only cleanup; retain immutable artifacts and unresolved experimental constraints.

## Execution ledger

Baseline39b09ab, clean main. Owner chose all remaining low-level exploration in conversation. No current meter; no custom wake model or power claim is part of this iteration. Existing live backend should remain available except explicitly announced controlled tests.

- Local331 tests passed with the generated pinned binary supplied; default CI omits only8 external-artifact-dependent pack cases. Vendor83 total/27 skipped passed. Whole-branch independent review found no blocking findings and independently ran the audio probes.
- Exact sampled renderer proof:200frames/154,848,000 composed pixels; bounded workspace1272 hostbytes,1184 C3 ABI declarations plus432 outputrow, not target peak RAM. Production renderer unchanged; full LVGL draw/lifecycle integration remains open.
- Long retained log:7h23m49s mostlyidle,5316heap samples,7remotealerts; no restart/stress/power acceptance inferred. Current pre-update sample has one60-second-recording remote alert; it predates this allocation patch.
- Both target variants built. Fresh fullbackup verified, prior app matched known68a0165; candidate3c1beff written/verified at0x10000 only, NVS/CardID unchanged. App2,350,288 bytes (+96), staticDRAM107,734 unchanged, assets4,062,178 unchanged. User confirmed normal voice operation; observed cancellation acknowledgment and a subsequent completed reply. The first device60-second attempt disconnected after approximately36 seconds, without a recorded Wi-Fi disconnect reason, so device limit acceptance remains open. A separate real-time host loopback reached recording_timeout at60.021 seconds and retried successfully (35 reply frames); this is backend evidence only. The temporary offline server was stopped and the existing live backend restored. No claim of a fixed device disconnect is made.

# Remaining low-level runtime work

> Execution: independent renderer/audio investigations use dispatching-parallel-agents with disjoint ownership; root owns validation integration, documentation, hardware/service/Git actions. Review whole branch before standing-authorized integration.

**Goal:** Advance exact bounded rendering, reduce proven audio allocation churn, and strengthen device resource evidence.
**Architecture:** Existing dedicated application/audio/LVGL layers; candidate adapters/pools remain separate until exactness and target evidence justify adoption.
**Tech Stack:** ESP-IDF6.1.1, ESP-SR2.4.7, pinned LVGL, C++23/Python.
**Spec:** docs/superpowers/specs/2026-12-06-deep-runtime-design.md

## Review focus

No appearance/alpha/voice/identity/config changes. Renderer rejects malformed streams and matches clipped endpoints and neighbor rounding. Reused buffers never cross active generations or outlive ownership. Wake-idle resources remain reclaimable. Source revision and artifact identity are retained; host metrics never become device/power claims.

- [ ] Exact renderer differential experiment and actual-pack report; identify safe production boundary.
- [ ] Audio allocation audit, failing ownership/lifecycle tests, measured reuse/pool candidate, targeted regressions.
- [ ] Retained long-window numeric analysis, current-device baseline, meaningful stress/cancel/reconnect coverage; clearly mark remaining gestures and meter prerequisite.
- [ ] Full host/vendor tests, touched-file format, affected target builds, fresh review and guarded hardware acceptance if firmware changed.
- [ ] Current-main PR checks/merge, deployment verification where applicable, task-only cleanup; retain immutable artifacts and unresolved experimental constraints.

## Execution ledger

Baseline39b09ab, clean main. Owner chose all remaining low-level exploration in conversation. No current meter; no custom wake model or power claim is part of this iteration. Existing live backend should remain available except explicitly announced controlled tests.

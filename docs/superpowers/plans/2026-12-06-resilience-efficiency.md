# Resilience and efficiency implementation plan

> Execute incrementally; independent experiment/tool domains may use dispatching-parallel-agents with disjoint file ownership. One final independent review precedes standing-authorized integration.

**Goal:** Make failures actionable, extend stability evidence, and advance animation/power/custom wake work with measured limits.
**Architecture:** Existing standalone runtime and bounded queues; small production improvements plus isolated host experiments.
**Tech Stack:** ESP-IDF6.1.1, ESP-SR2.4.7, C++23/Python and pinned LVGL.
**Spec:** docs/superpowers/specs/2026-12-06-resilience-efficiency-design.md

## Constraints and review focus

Keep partitions/identity/config/artwork/voice quality and input/main/audio policies. Never turn mock results into device or power claims. Retry must not resubmit an old paid turn. Unknown/malformed remote messages cannot inject UI text or report secrets. Invalid/truncated animation and model input must fail closed. Animation hidden/dim lifecycle must resume promptly on interaction.

- [ ] Task1: Regression tests then localized failure classification/recovery in runtime/catalog; numeric diagnostic report parsing with strict allowlists and bounded fields.
- [ ] Task2: Mock reconnect/cancel/stale-frame stability runner and meaningful fault-injection tests; run up to1000 cycles with bounded deadlines, record actual counts.
- [ ] Task3: Actual-pack row-compression and renderer investigation; reversible comparisons/CPU workspace evidence; no unvalidated production format switch.
- [ ] Task4: Test and remove redundant status-label refresh; inspect screen idle lifecycle; document external-meter wake/brightness/animation test matrix.
- [ ] Task5: Verify official wake-model acquisition constraints and implement offline artifact compatibility audit if useful; no procurement.
- [ ] Task6: Full tests, format, affected target builds, independent review, source-pinned records, PR/current-main checks/merge/postmerge/cleanup.

## Execution ledger

Baseline31f59dc; task worktree feature/resilience-efficiency. Existing paid provider permission retained; stress tests mock-only. Source worktree is temporary, production service stays on stable release. User delegated the six-item scope and incremental approach in the conversation.

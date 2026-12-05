# Resilience and efficiency implementation plan

> Execute incrementally; independent experiment/tool domains may use dispatching-parallel-agents with disjoint file ownership. One final independent review precedes standing-authorized integration.

**Goal:** Make failures actionable, extend stability evidence, and advance animation/power/custom wake work with measured limits.
**Architecture:** Existing standalone runtime and bounded queues; small production improvements plus isolated host experiments.
**Tech Stack:** ESP-IDF6.1.1, ESP-SR2.4.7, C++23/Python and pinned LVGL.
**Spec:** docs/superpowers/specs/2026-12-06-resilience-efficiency-design.md

## Constraints and review focus

Keep partitions/identity/config/artwork/voice quality and input/main/audio policies. Never turn mock results into device or power claims. Retry must not resubmit an old paid turn. Unknown/malformed remote messages cannot inject UI text or report secrets. Invalid/truncated animation and model input must fail closed. Animation hidden/dim lifecycle must resume promptly on interaction.

- [x] Task1: Regression tests then localized failure classification/recovery in runtime/catalog; numeric diagnostic report parsing with strict allowlists and bounded fields.
- [x] Task2: Mock reconnect/cancel/stale-frame stability runner and meaningful fault-injection tests; run up to1000 cycles with bounded deadlines, record actual counts.
- [x] Task3: Actual-pack row-compression and renderer investigation; reversible comparisons/CPU workspace evidence; no unvalidated production format switch.
- [x] Task4: Test and remove redundant status-label refresh; inspect screen idle lifecycle; document external-meter wake/brightness/animation test matrix.
- [x] Task5: Verify official wake-model acquisition constraints and implement offline artifact compatibility audit if useful; no procurement.
- [ ] Task6: Full tests, format, affected target builds, independent review, source-pinned records, PR/current-main checks/merge/postmerge/cleanup.

## Execution ledger

Baseline31f59dc; task worktree feature/resilience-efficiency. Existing paid provider permission retained; stress tests mock-only. Source worktree is temporary, production service stays on stable release. User delegated the six-item scope and incremental approach in the conversation.

- Task1–5: request errors, late-cancel output guard and clock label tested RED→GREEN; 1000 mock turns passed; row candidates verified exactly and rejected due larger storage. No current meter available (owner confirmed); power tool/matrix implemented, actual measurement pending. Wake package inventory125,791 bytes, compatible model still not acquired.
- Independent whole-branch review found production changes sound. Its host probe input-budget concern is treated as worth fixing before shipping the experiment: cap supported frame geometry/count and pack read size; oversized-header regression observed RED then passed, all14 row tests green. This changes no production asset format.
- Cancelled-provider exception alert regression also observed RED then GREEN, covering the existing processing-state guard. Historical report windows are explicitly distinguished.

- Physical follow-up: owner confirmed30-second blanking and button restore. Reported inability to stop Listening; integration paused. Logs show automatic submit/cancellation and later remote alert. A display regression reproduces the definite stale-title defect: SetStatus(ERROR) retained Listening phase, allowing its clock to overwrite the error title. Map ERROR before scene update, test RED→GREEN. Button-specific reproduction remains pending, so do not claim the report fully resolved yet.

- Clarification: owner confirmed single short OK exits Listening; two real replies completed in first-image logs, and screen blank/restore passed. No speculative button timing change. Final source68a0165 passed301 tests and both target builds; final app2,350,192 bytes, assetsunchanged. Final image and stable-backend deployment acceptance will be retained in external task manifests.

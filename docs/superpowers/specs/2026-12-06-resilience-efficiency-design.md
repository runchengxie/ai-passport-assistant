# Resilience and efficiency follow-up

The owner requested exploration and optimization of all six follow-ups after PR15. Keep the existing ESP-IDF6.1.1/ESP-SR2.4.7 platform, backend/voice configuration, full alpha whale artwork and physical partitions. No speculative stack cuts, unbounded queues or automatic paid load tests.

## Approach

Continue incremental optimization of the working dedicated runtime. Error recovery and numeric diagnostics become production improvements with regression tests. Animation rendering/compression remain measured experiments until exact pixels, target timing and bounded memory are proven. A whole renderer rewrite would combine too many unvalidated changes; storage-only compression ratios cannot justify installing a new codec.

1. Classify local faults and known backend alerts in the bilingual catalog, retain generic fallback, preserve cancellation/turn isolation and manual retry. Never automatically resubmit a paid request.
2. Expand numeric-only reports to measure output gaps, queue rejection and codec release. Add repeatable mock stability coverage for cancellation, reconnect and stale audio, without inferring physical acceptance.
3. Explore bounded animation drawing against pinned LVGL scaling; benchmark lossless independent-row compression with actual pack bytes and reversible checks. Ship no visual change without exactness and hardware evidence.
4. Reduce redundant label/animation work where state permits; preserve 5 FPS normal visible interaction, pause fully hidden/off-screen scenes. Test actual lifecycle behavior. Measure power only with supply/current evidence; prepare an explicit external-meter matrix.
5. Verify current official C3-compatible wake customization routes and offer an offline model-package compatibility audit. No vendor messages, uploads or purchases; retain the working model until a verified replacement exists.

## Acceptance

Host and vendor tests, target WakeNet and affected compatibility builds, independent review, and current-main CI precede integration. Record source revisions, original assets and numeric results under DATA_ROOT/ai-passport/experiments/resilience-20261206. Device-only gestures and power measurements remain explicitly pending until observed. Preserve verified backup/identity checks for any app installation; default to one final tested image, not repeated speculative flashes.

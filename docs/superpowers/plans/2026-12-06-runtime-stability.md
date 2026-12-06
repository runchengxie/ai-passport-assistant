# Runtime stability implementation plan

> Native execution for this task; independent final review. Other independent tasks have separate worktrees.

**Goal:** Gather actionable heap evidence and make repeated real-codec host stress reproducible.
**Architecture:** Existing bounded server/turn lifecycle, optional host Opus path, strict numeric/stage parser; unchanged ordinary device behavior during diagnosis.
**Tech Stack:** Python3.12+, C++ ESP-IDF6.1.1, existing host libopus.
**Spec:** docs/superpowers/specs/2026-12-06-runtime-stability-design.md

## Constraints and review focus

Preserve all identity/settings/assets and private configuration; no raw speech or logs in Git. No automatic vendor request, live API stress, device replay or guessed corruption fix. Confirm resource closure on exceptions and stale output rejection after cancellation. Report ambiguity and distinguish host, target build and physical evidence.

## Tasks

- [x] TDD strict heap-marker analysis in tools/analyze_heap_checks.py and tests/test_heap_check_report.py: fixed stage/label pairs only, fixed failure recognition, malformed/oversize input, per-stage counts, no arbitrary payload output, no inference of completed checks from adjacent interleaved labels.
- [x] TDD optional actual host codec path in tools/voice_stress.py and tests/test_voice_stress.py: synthetic 60ms PCM encode/decode, existing completion/cancellation/reconnect assertions, default behavior unchanged and codecs always closed.
- [ ] Execute a fresh full backup and guarded app-only diagnostic installation; gather bounded physical evidence when user gestures are available and restore ordinary firmware/backend afterward. Keep hardware artifacts external.
- [ ] Run 1000 host cycles plus codec stress, full pytest/vendor checks; current official WakeNet9s availability review and USB recovery tests; write paired reader-facing findings with explicit remaining work.
- [ ] Independent review, validate current-main combination, PR/merge, verify and clean only this task.

Ruling: host stress gains actual codec coverage, but no host memory number will be described as device memory savings. Investigative hardware steps use the previously reviewed instrumentation before new firmware changes are considered.

## Evidence and review ledger

The parser and codec/batch tests were observed failing before implementation, then 21 focused tests passed. Full task suite before the new main config changes: 371 passed, 8 skipped; vendor83 tests OK27 skipped. Independent code review and separate paired-doc/count review found no Critical/Important/Minor findings.

Actual external experiments:1000mockturns,1000hostcodecturns, and100000turns in100independenthostcodec batches. Extended results:66700completed/33300cancelled,100000generatorsfinalized,100000capture/66700replydecodes,100codecinstancesclosed,4100intrabatchreconnects/99betweenbatchlinks,320.619s wall time under concurrent host work. Encoding happens twice per batch; do not call this repeated encoder stress or C3 reliability acceptance.

The source-verified reviewed6bc8ce9 LIGHT/heap-check diagnostic app was installed after a new full8MiB backup; only0x10000written, protectedregionscomparedunchangedbeforeboot andassetspreserved. Owner confirmed three live rounds including interruption/nextreply, then another normal reply after backendrestart. At the checkpoint90stage-entrymarkers andzero retained integrity-abort/panic/corrupt-heapheaders were observed. Causeunknown, ordinary timing differs; restore ordinary firmware before ending hardware work.

Ruling: refresh official model acquisition/acceptance guidance without submitting any vendor/public request. An unauthenticated GitHub API inventory request was rate-limited; it supplies no new model-availability evidence. Existing installed你好小智 remains unchanged pending a compatible licensed candidate.

Current-main combined validation after PR26: 396 pytest passed, 8 skipped. The paired runtime reports and documentation links were independently reviewed without findings. The real-device checkpoint and extended host stress outputs are retained in private external artifacts.

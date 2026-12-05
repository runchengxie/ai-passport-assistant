# Voice experience implementation plan

> Execution: native continuation of the owner's delegated priorities; use executing-plans and test-driven-development. One independent whole-branch review before integration.

**Goal:** Preserve conversation through cancellation, add measurable diagnostics and opt-in voice/power experiments, and prepare honest hardware acceptance evidence.
**Architecture:** Optional correlated turn protocol is negotiated without changing legacy wire defaults. Backend energy endpointing and tracing feed the standalone runtime; pure policy modules and report/audit tools stay host-testable.
**Tech Stack:** Python stdlib/existing websockets/libopus; C++23, ESP-IDF 6.1.1 / ESP-SR 2.4.7.
**Spec:** docs/superpowers/specs/2026-12-05-voice-experience-design.md

## Global constraints

No flashing, paid calls, production deployment/config changes, new dependencies, partition changes or raw audio/transcript logging. Default auto-submit and screen timeout off; existing wake boolean migrates safely. Generated output under DATA_ROOT/ai-passport/experiments/voice-experience-20261205.

## Review focus

- Abort acknowledgements must match the intended turn and not be confused with natural reply stop.
- Cancelled response finalization/stale binary or JSON must not affect a later turn or history.
- Auto/manual stop races and no-speech paths must never duplicate provider invocation.
- Diagnostic clocks/evidence gaps must not become invented latency or hardware acceptance.
- Charging/battery-unknown, screen sleep/menu/cancel interactions must retain manual recovery.

### Task 1: Backend correlated turns and endpointing

Files: backend/passport_assistant/{session.py,server.py,config.py,turn_protocol.py,endpointing.py,diagnostics.py,error_catalog.py}; tests/test_correlated_turns.py, test_endpointing.py.
- [x] Write failing legacy/ID negotiation, framed audio, stale control/history, cancellation and endpoint/no-provider tests.
- [x] Implement strict optional PAT1/request-ID negotiation and tagged server events/acks.
- [x] Implement off-by-default bounded backend energy endpointing and safe auto-stop acknowledgement.
- [x] Add privacy-safe backend stage timing, run focused integration tests and commit.

### Task 2: Standalone firmware consumer and power policy

Files: firmware/main/protocols/{protocol.*,websocket_protocol.*}; local_terminal/{turn_protocol.h,turn_controller.h,runtime.*,power_policy.h,catalog.h,local_display.h,companion_scene.h}; Display interface and board adapter.
- [ ] Write failing compiled framing/cancel-ID, capability fallback, policy/migration/unknown-charging and production-handler tests.
- [ ] Negotiate IDs, preserve acknowledged cancellation/session, reject stale messages/audio, add automatic-stop and fallback timeout handling.
- [ ] Add numeric stage traces, first-playback timing, wake modes and optional screen idle policy with existing interfaces.
- [ ] Run focused tests and pinned builds; commit.

### Task 3: Performance, stress and recovery tools

Files: tools/analyze_performance.py, tools/voice_stress.py, tools/recovery_audit.py; corresponding tests.
- [ ] Write failing incomplete/malformed/mixed-log, privacy, bounded-input, backup/hash/identity and mock stress tests.
- [ ] Implement JSON/CSV within-clock latency/resource analysis and mock-only repeated-turn stress.
- [ ] Implement read-only recovery audit with explicit pending hardware checks; exercise retained backup only through hashes.
- [ ] Run tools on synthetic/mock evidence and available prior logs without claiming C3 measurements; commit.

### Task 4: Integrate and record

- [ ] Full host/vendor suites, formatting, final three builds, asset/partition/source checks and bilingual guides.
- [ ] Independent review/fixes, validate combined current target, PR/check/merge and cleanup under standing authorization.
- [ ] Retain source/build/configuration/evidence manifests; mark physical-only priorities pending.

## Execution ledger

- Starting revision c5a01026d53ff7db3fe05fd7f690d72cdb356224, main clean, no serial device detected.

- Baseline: 213 host tests and vendor 83 run / 27 skipped passed. Backend correlated/endpoint integration: cancellation retains history, stale frames/control are ignored, silence invokes no provider, automatic/manual completion is single-shot.
- Hardware discovery: current AI Passport driver exposes battery level but explicitly no reliable charge-state signal. Charging-only policy will be capability-gated/unavailable on this board, never guessed from voltage.

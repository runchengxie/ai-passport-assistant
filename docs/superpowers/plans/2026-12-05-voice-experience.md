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
- [x] Add compiled framing/cancel-ID, capability fallback, policy/migration/unknown-charging and production-handler regressions.
- [x] Negotiate IDs, preserve acknowledged cancellation/session, reject stale messages/audio, add automatic-stop and fallback timeout handling.
- [x] Add numeric stage traces, first-playback timing, wake modes and optional screen idle policy with existing interfaces.
- [x] Run focused tests and pinned builds; commit.

### Task 3: Performance, stress and recovery tools

Files: tools/analyze_performance.py, tools/voice_stress.py, tools/recovery_audit.py; corresponding tests.
- [x] Add incomplete/malformed/mixed-log, privacy, bounded-input, backup/hash coverage and mock stress tests.
- [x] Implement JSON/CSV within-clock latency/resource analysis and mock-only repeated-turn stress.
- [x] Implement read-only recovery audit with explicit pending hardware checks; exercise retained backup only through hashes.
- [x] Run tools on synthetic/mock evidence and available prior logs without claiming C3 measurements; commit.

### Task 4: Integrate and record

- [x] Full host/vendor suites, formatting, final three builds, asset/partition/source checks and bilingual guides.
- [x] Independent review/fixes and validate current target for PR #12; integration and cleanup follow the standing authorization once remote checks pass.
- [x] Retain source/build/configuration/evidence manifests; mark physical-only priorities pending.

## Execution ledger

- Starting revision c5a01026d53ff7db3fe05fd7f690d72cdb356224, main clean, no serial device detected.

- Baseline: 213 host tests and vendor 83 run / 27 skipped passed. Backend correlated/endpoint integration: cancellation retains history, stale frames/control are ignored, silence invokes no provider, automatic/manual completion is single-shot.
- Hardware discovery: current AI Passport driver exposes battery level but explicitly no reliable charge-state signal. Charging-only policy will be capability-gated/unavailable on this board, never guessed from voltage.

- Final verification: 239 host tests passed; vendor 83 run / 27 skipped passed; all touched C/C++ formatting and whitespace checks passed. Three final ESP-IDF 6.1.1 / ESP-SR 2.4.7 builds passed. Final source matches each snapshot byte-for-byte, CardID/NVS sector guards pass, and partition hashes agree.
- Standalone / wake images: 2,344,736 / 2,345,776 bytes; combined assets 3,935,202 / 4,062,178 bytes. Asset pack/base bytes unchanged; no unmeasured CPU/heap/stack/power claims.
- Mock stress: 100 turns, 67 completed and 33 cancelled on one socket, history retained and stale frames rejected. Original full backup matches independent manifest hash; physical restore remains unperformed. Numeric synthetic analyzer JSON/CSV are explicitly simulation.
- Independent review fixes: opted-in manual silence now invokes no provider; diagnostic reports require known record prefixes and task names; backup audit rejects devices/FIFOs/symlinks; immediate backlight restoration updates a pending target under a shared mutex. Report files use exclusive creation to preserve retained inputs. All important review findings resolved; final focused reviewer run 12 passed / 1 deselected.
- Charging-only remains capability-gated because current board cannot observe charge state. Physical wake accuracy, current draw, runtime C3 metrics and restoration require hardware. No device flashed, live provider called or production configuration changed.

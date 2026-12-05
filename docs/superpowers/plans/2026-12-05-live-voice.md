# Selected Live Voice Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Use the selected GPT-Live voice on existing badge questions while preserving search and rollback.
**Architecture:** Realtime answers in text; a bounded streaming GPT-Live speaker reads it using private voice selection. Existing audio mode is unchanged when the optional speaker is absent.
**Tech Stack:** Python asyncio, websockets15, existing Opus, GPT-Live16kPCM.
**Spec:** docs/superpowers/specs/2026-12-05-live-voice-design.md

## Global Constraints

- No firmware, Wi-Fi, identity or API-key relocation; old backend mode stays usable.
- One search/two reasoning responses; no retries. Speaker24secPCM/45secwall/start10sec/close8sec, fixed16kPCM and no storage/tools.
- Only private voice selection metadata; no public IDs, recordings, queries or provider messages.

## Review Focus

- Continuous silent Live frames must not keep a billable session open indefinitely.
- Cancellation while an Opus packet is yielded must close the upstream session.
- Malformed/wrong startup config or odd PCM must fail before unbounded playback.
- Text-only reasoning must not generate or require old-voice audio.
- No-Live flags retain previous behavior and output limits.

### Task 1: Text reasoning and bounded Live speech

**Files:** modify backend/passport_assistant/realtime.py and __main__.py; create live_voice.py; tests/test_live_voice.py and test_realtime_text.py; docs/gpt-live-voice.md and .zh-CN.md.
**Interfaces:** RealtimeClient.answer(pcm)->(text,usage); LiveVoiceSelection.load(path); LiveVoiceClient.respond(text) async yields existing stt/tts/Opus events. LivePipeline(client,speaker=None) uses text mode only when a speaker is supplied.

- [ ] Write failing injected-transport tests for text-only normal/search turns and cancellation.
- [ ] Implement text mode with exact session acknowledgement and bounded text/event counts; run tests.
- [ ] Write failing Live tests for selected metadata, exact session config, paced silence, low-energy completion,24sec cap, premature close, startup timeout, cancellation cleanup and safe errors.
- [ ] Implement bounded16k speaker with validated session.started, source-only short answer, private metadata and explicit cleanup; run targeted/full pytest and Ruff F.
- [ ] Wire opt-in CLI and pipeline; test no regression and cancel at yielded packet. Commit.

### Task 2: Review, integrate and deploy

**Files:** update hardware validation and bilingual guide; private runtime/release records outside source.

- [ ] Fresh whole-change independent review; fix Important findings with failing regressions, green suite.
- [ ] Real fixed-answer Live16k/close test and text-reasoning+Live test without stored user data.
- [ ] Integrate reviewed search provider revision after exact-head checks, then Live changes against current main.
- [ ] Deploy from a stable release path, preserve prior backend, enable selected voice privately.
- [ ] One combined badge check (search, new voice, cancel); distinguish automatic generation evidence from human playback confirmation.
- [ ] Merge reviewed/checked PR under standing authorization, verify deployment and clean only completed task worktrees. Publication materials stay on independent branch and merge afterward.

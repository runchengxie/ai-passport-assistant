# Companion Memory Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans natively, with one independent whole-branch review.

**Goal:** Add bounded follow-up conversation, explicit memories and voice notes while retaining search and selected speech.
**Architecture:** Opt-in transcription -> deterministic local command dispatch or contextual Realtime answer -> existing Live speech. SQLite persists only explicit records.
**Tech Stack:** Python, httpx, SQLite, existing WebSocket/Opus stack.
**Spec:** docs/superpowers/specs/2026-12-05-companion-memory-design.md

## Global Constraints

No raw recording persistence; no automatic provider retries; three pairs/ten-minute context; 50 memories/200 notes, 1000 characters per record; owner-only dedicated database; all unchanged modes retain behavior.

## Review Focus

- Cancellation must not record a successful dialogue pair or leak a paid upstream session.
- Malformed transcription and bounded HTTP response bodies must fail without storing provider text.
- Symlink database paths and existing startup inputs must be rejected without overwriting anything.
- Shared persistent records must not mix unauthenticated clients; existing bearer gate remains mandatory.
- Deletion commands must not depend on cloud availability and must not be interpreted from quoted prose.

### Task 1: Text context and transcription
- [ ] Write failing tests for bounded history injection, WAV transcription and malformed/oversized service replies.
- [ ] Implement contextual text answer and single bounded transcription request.
- [ ] Run targeted tests then backend suite.

### Task 2: Explicit storage and companion pipeline
- [ ] Write failing tests for persistence, limits, deletion, command exact matching, conversation expiry and abort.
- [ ] Implement SQLite store, local command catalog, companion pipeline and opt-in CLI wiring.
- [ ] Run complete tests and lint; document EN/CN commands and limitations.

### Task 3: Review and deployment
- [ ] Independent whole-branch review; fix once with regression tests.
- [ ] Exact-head CI, merge, stable release and rollback-enabled deployment.
- [ ] Actual badge test; archive records and clean only merged completed branches.

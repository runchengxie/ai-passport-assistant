# On-demand Web Search Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Answer current-information voice questions using actual web search while preserving ordinary voice conversation.

**Architecture:** Register one search function on paid live Realtime sessions. A bounded backend Responses request returns cited evidence, followed by one final Realtime spoken response. Search is disabled in offline and one-shot modes unless explicitly enabled.

**Tech Stack:** Existing Python asyncio/websockets, official OpenAI Responses HTTPS API, existing Sage Realtime audio.

**Spec:** docs/superpowers/specs/2026-12-04-web-search-design.md

## Global Constraints

- Preserve interface, Sage selection, Wi-Fi, identity and 60-second recording limit.
- Read-only search, no arbitrary fetch/actions, no background requests or automatic retries.
- Keep credentials private; do not log raw queries, recordings or provider errors.
- Keep audio output bounded to 12 seconds and 512 tokens; search failure must be explicit.

## Review Focus

- Tool loops or multiple calls: permit at most one search per turn and one final response.
- Malformed tool arguments and oversized responses: reject or truncate before consumption.
- Search cancellation/timeout: release transport promptly, do not retry.
- Unsourced results or provider failure: do not label as successful live retrieval.
- Ordinary conversation and audition: unchanged when search is unused or disabled.

### Task 1: Search-backed voice turn

**Files:** create backend/passport_assistant/search.py and tests/test_search.py; modify realtime.py, __main__.py and tests/test_realtime.py.

**Interfaces:** SearchClient.search(query: str) asynchronously returns bounded JSON-compatible evidence with text and sources; RealtimeClient accepts an optional search client, preserved by for_voice. CLI enables this only for live mode.

- [ ] Add failing tests: query empty/oversized rejected; citations extracted only from HTTPS sources; missing actual web_search_call is failure; response byte/content bounds; sanitized provider errors; cancellation and timeout without retry.
- [ ] Run targeted tests and confirm failure before implementation.
- [ ] Implement official-endpoint-only Responses search with one request, 20-second timeout, query at most 400 characters, response at most 256 KiB, evidence at most 6000 characters and five source URLs. Choose supported economical search model from current official documentation and verify availability privately.
- [ ] Add failing Realtime tests: ordinary turn unchanged; valid function response causes one search and function_call_output followed by final audio; reject repeated/unknown tools, malformed arguments, mixed partial audio plus tool calls and mismatched response identifiers. Aggregate usage across both responses; maintain the existing whole-turn timeout and audio cap.
- [ ] Implement the bounded two-response state machine and explicit search-result/failure instructions, current date context, untrusted-evidence boundary and concise spoken source mention. Preserve no-search audition and one-shot behavior.
- [ ] Run targeted tests then full pytest, ruff and existing vendor tests where applicable. Commit implementation.

### Task 2: Review and deployment

**Files:** update English/Chinese usage and hardware-validation records; store generated records outside source.

- [ ] Perform one bounded live search and one text-triggered Realtime search-to-Sage test; retain metadata/source evidence only, no credential or raw user query logging.
- [ ] Get independent whole-change code review and address findings. Follow existing native execution method.
- [ ] Publish backend to a stable release path, update the existing service with its proxy environment, retain prior release for rollback. No serial access or firmware flash expected.
- [ ] Ask user to try one explicit search on badge; verify completed backend turn and actual audible response.
- [ ] Finish the accepted UI task separately from this independent search task, preserving both changes. Fetch actual target, validate combined head, push reviewed PR and merge under standing authorization after exact-head checks. Clean only completed task worktrees/branches.

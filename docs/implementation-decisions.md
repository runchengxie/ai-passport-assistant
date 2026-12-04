# Implementation decisions and limitations

These decisions were made during the approved offline-first implementation. Code review findings were fixed before the device was flashed; 40 regression tests and actual device checks are recorded separately.

- Ruling: bootstrap a new private repository with one empty main commit, then all product changes on feature/voice-v1 — a PR needs an existing base; no product code was pushed to main — no existing work affected.
- Ruling: use manual worktree at user-specified CODE_ROOT/.worktrees path — native worktree API has no repository selector and is anchored to the workspace container — no harness attachment for this new independent repo.
- Ruling: serve returns an async context manager rather than blocking None — lifecycle must be cancellable and testable — callers must use async with.
- Ruling: use ESP-IDF 6.1.1 patch release — available upstream patch within requested 6.1 line — must verify on real board.
- Ruling: reserve cardid and use a factory-only partition layout — vendor OTA slot overlaps identity — first release has no automatic OTA.
- Ruling: user selected offline acceptance before live service selection, then identified OpenAI and requested private key location — implement configuration boundary now and defer live network adapters/calls — end-to-end real AI Q&A is not claimed in this milestone.
- Ruling: current OpenAI docs deprecate legacy Speech API models with 2027-01-06 shutdown — future speech output should use current Realtime workflow — live adapter needs separate protocol work.
- Ruling: compile a disposable firmware source snapshot under the task data root instead of rewriting upstream hardcoded build paths — preserves canonical vendor build behavior and keeps generated output outside source — snapshot must be refreshed before final build.
- Ruling: scope 27 inherited multi-board test methods as inapplicable after verifying unmodified baseline has 17 failures/18 errors — the single-board distribution removed those fixtures — retain bodies and add Passport target tests; other board coverage is not claimed.
- Ruling: pin esp-ml307 3.7.6, pulling uart-uhci ^0.4.1 — official release fixes IDF 6.1 GDMA rename that broke 3.7.4/0.3.3 — downstream network interfaces require rebuild and smoke tests.
- Ruling: remove unused uart-eth-modem dependency from single-board firmware — its UART ^0.3 range conflicts with the fixed ^0.4 dependency, and this Wi-Fi board does not use it — no wired modem support in this distribution.
- Ruling: use plaintext authenticated WS only for local offline bring-up — endpoint guard limits device to RFC1918 IPv4 and no public exposure — transport is unencrypted; remote WSS provisioning remains future work.
- Final: minor (deferred): four main runtime statuses and settings are translated; inherited Wi-Fi/volume/network-error text falls back to English after Chinese selection.
- Final: Ruling: live OpenAI and remote WSS are deferred by user-selected offline-first milestone — no API calls or paid usage now — live Q&A remains future work.
- Final: Ruling: physical behavior requires observation — do not claim microphone/speaker/recovery tested from compilation alone — retain pending hardware gates.
- Final: Ruling: unmodified vendor features outside the local variant remain out of this review — active local dependencies and touched interfaces were inspected — other boards are unsupported here.

# Hardware acceptance

Code revision: `661dfa7fb08499a83f4964e04b81ff0daf8abf2f`. Firmware variant: `ai-passport-local`, ESP-IDF 6.1.1. This section records the accepted offline milestone. The follow-up Realtime adapter uses the same unchanged firmware.

| Check | Observed result |
|---|---|
| Backend/audio/protocol/recovery/transport tests | 40 passed |
| Vendor host tests | 83 run, OK; 27 documented inapplicable multi-board skips |
| Actual firmware build | Passed; application 2,412,192 bytes, assets 1,324,917 bytes |
| Latest full game backup | 8 MiB read; device digest comparison passed |
| Release manifest and intended device binding | Passed before writes |
| Segmented write and readback | All five segments passed digest comparison |
| Device identity partition after write | Byte-for-byte unchanged |
| Boot and audio codec initialization | Boot completed; ES8311 initialized |
| Provisioning hotspot/web server | Device reported AP and web server started |
| Wi-Fi connection to LAN | Passed; established connection observed on backend |
| Microphone upload and audible reply | User confirmed audible prerecorded reply after recording/submitting |
| Physical cancel and volume | User confirmed both work |
| Runtime language selection | User confirmed Chinese menu and main status; reboot persistence not separately exercised |
| Physical restore drill | Not performed |
| OpenAI model calls during offline milestone | Not enabled; no API call performed |

Private deployment manifests, logs and complete backup images remain outside source under the owning data directory. They include identifying information and must not be published. Runtime source is copied to a stable release path, not served from a temporary worktree. No transcript or recording is retained by the offline backend.

The independent code review found lifecycle, transport-bound and flash-approval issues; these were fixed and covered by regression tests before the device was written. Inherited Wi-Fi/volume/network-error labels still fall back to English after selecting Chinese; four main statuses, waiting state and settings have runtime translations.

## One-shot OpenAI follow-up

Backend code `586d5cc` passes 54 tests, including injected GA Realtime transport, persistent one-use reservation, cancellation and concurrent reservation checks. Independent review found no Critical or Important issues; both Minor suggestions were implemented and verified. The first one-shot attempt failed and its receipt remains consumed. Read-only model access through the shell proxy passed; a direct route probe failed. The user service lacked proxy variables, which explains a deployment connectivity problem. Proxy propagation is corrected without rearming. Actual AI playback and billed usage remain unverified; another voice call needs fresh authorization. LAN transport remains authenticated plaintext WS; the computer-to-OpenAI connection uses WSS, and the OpenAI key never reaches the device.

## Ongoing API authorization and real roundtrip

The user subsequently authorized repeated paid button-triggered Q&A. The explicit `--openai-live` mode keeps the same per-turn limits, with no background calls or automatic retry and no retained conversation context. Independent review of this new scope extension found no material issues.

A real `gpt-realtime-2.1-mini` roundtrip through the corrected proxy succeeded using up to three seconds of the existing prerecorded fixture. Generated audio and an output transcript were received but not retained. The service usage receipt reported 74 input tokens and 104 output tokens. This verifies the external audio protocol and model access, not physical playback of the model response. Actual AI playback on the badge remains pending user confirmation. No firmware change was required.

## Repeated-turn observation and longer recordings

User confirmed that two short consecutive questions succeeded after diagnostic logging was added. Backend observations: 29 frames (1.74 seconds), then 48 frames (2.88 seconds), each followed by a real model response. The earlier two failed requests lacked sufficient metadata to establish their exact cause. Do not claim that every earlier error was caused by the old 4.98-second cap.

The user requested half-minute/minute questions. Live mode now accepts up to 1,000 frames/60 seconds; one-shot mode stays at 83 frames. Directional PCM resampling bounds were raised for input only, with unchanged output limits. Tests cover a 9-second input, 999 frames, refusal at 1,001 frames, and recovery after a specific recording error on the same WebSocket. Human-readable messages come from locale catalogs; protocol errors still default to English because firmware locale negotiation is not implemented. Full-minute physical acceptance remains pending.

## Whale companion deployment

Code revision `fe684f8840520fa982265f7519af4439c0fc4523` (compiled UI/backend code `bbc0e03`, followed by documentation-only changes) was packaged with 2,417,984-byte app and 4,416,394-byte combined assets. The existing 8 MiB configured firmware was fully backed up and device-digest verified before installation. All four written segments passed explicit verification; NVS was not rewritten and the identity partition matched the pre-write backup.

Actual boot observation: `Companion: Animation initialized: yes; buffer bytes: 21504`. No panic/assert/heap-corruption marker was observed in the captured boot interval. Backend runs from stable release `whale-ui-fe684f8`; OpenAI key remains on the computer. New interface rendering, menu choice persistence and selected-voice playback still await user observation. This boot check does not establish audio-time heap headroom or long-term frame rate.

84 host/backend tests passed, vendor host tests ran 83 with 27 documented skips, and the ESP-IDF6.1.1 final board build passed. Whole-task independent review found no Critical/Important issues; the minor source-manifest filename pointer was corrected. New controls and asset provenance are documented in [the companion guide](companion-ui.md).

### Physical visibility correction

The user photograph of the first whale release showed the new colors/subtitles but no character or footer, with the old robot glyph remaining. Resource initialization alone did not establish visible rendering. Investigation traced this to companion creation in the board constructor before `Application::Initialize()` invokes deferred `display->SetupUI()`. Revision `824ba8a` attaches only after base widgets exist, rejects early attachment, and adds a failing-then-passing test that compiles the production SetupUI override. 85 tests and the actual board build pass. App size is 2,418,112 bytes; resource size is unchanged. Sage/bright defaults reflect the explicit user preference. Corrected physical display acceptance is still pending.

### Accepted transparent companion layout

Revision `3496533f0c0cbd8e108345208dab38814fc5f293` uses true RGB565/A8 animation frames (WHALE02) with a 32,256-byte frame buffer. Permanent caption/key hints were removed; a single lower conversation region is separated from the character. The neutral background and a maximum restored brightness of 65 reduce glare. Existing lower brightness values remain respected.

The app (2,418,288 bytes) and combined assets (4,705,250 bytes) were written and explicitly read-back verified after an 8 MiB backup/digest comparison. Bootloader and partition table matched without rewriting them. The entire NVS matched the backup before first boot, and identity readback was unchanged. Actual boot attached the initialized animation to the main display, joined the newly configured Wi-Fi, and obtained a LAN address. The stable alpha backend is active with Sage/bright retained. The user subsequently confirmed that the interface is now OK. Audio-time memory endurance and a full physical 60-second recording remain unmeasured; no restore drill was performed.

86 host/backend tests pass; the actual board build and prior scoped independent alpha/layout review passed. Private logs, manifests and backups remain outside source. Web search is a separate follow-up and was not enabled by this UI release.

## On-demand search follow-up

Backend revision `f05fa4a` passes 118 tests, including real search parsing with injected HTTP/Realtime transports, bounded reads, citation filtering, tool-loop refusal, cancellation, timeout, explicit search failure, ordinary no-search questions and spoken-preamble compatibility. Ruff F checks pass; vendor host tests run 83, OK with 27 documented skips. This change requires no firmware write.

A real Responses search with `gpt-5.4-mini` returned a cited Python.org result. Initial live Realtime integration revealed that the service can emit both a spoken preamble and a function call in one response. The preamble is now discarded before playback, with at most two individually bounded responses. A later real search-to-Sage roundtrip completed with 424,800 bytes of 24 kHz PCM (8.85 seconds), a 44-character transcript and aggregated Realtime usage of 1,507 input / 590 output tokens. Test audio/transcript were not retained. Search is an additional billed request; the Realtime totals do not include it. These tests verify external protocol and audio generation, not post-deployment physical playback. Physical search acceptance is pending.

The independent search review found two Important issues: citation/text limits could detach attribution, and a report-path typo could replace a startup input. Both were reproduced before fixing; 12 new regression cases cover citation association and config/provider/audio aliases (including symlinks/hardlinks). The final suite is 130/130 passing and Ruff F passes. Whole cited parts are now kept atomically within both budgets; unsafe report paths fail before service start.

Backend `410f418cb96bf6925151cf48787be7163c8bf041` is deployed from a stable release directory with on-demand search explicitly enabled and a private latest-sources HTML path. The service is active and listening on the existing LAN endpoint; the prior alpha release remains available for rollback. No device flash, Wi-Fi, identity or provider credential change was made. A post-deployment button-triggered search and audible reply are awaiting the user's test.

### Physical weather-query follow-up

The first physical search attempt reached the new backend (72 microphone frames) but returned a spoken unavailable response, as the user confirmed. Fixed public-query diagnostics isolated hosted weather-widget results without URL citations. A weather category now uses a fixed forecast-site allowlist while general queries remain unrestricted. One experimental two-tool-call probe was not adopted; the one-call limit remains.

After the local day crossed midnight, two regression cases also caught UTC-only date context lagging the user's local date. Both voice and search now receive host-local ISO time with its offset. Search-enabled answers request a shorter style while all byte/token limits remain unchanged. 135 tests and Ruff F pass. A real revised weather-to-Sage roundtrip retrieved two cited sources and completed with 10.35 seconds of final audio (1,691 input / 509 output Realtime tokens). Recordings/transcripts were not retained. This verifies generated output, not the user's post-fix physical playback.

The revised search backend is now deployed as stable release `web-search-252169d`, using the existing device endpoint and unchanged Realtime/Sage selection. Post-fix physical weather playback is awaiting user confirmation; GPT-Live samples are a separate throwaway experiment and have not replaced this production voice model.

### Search reply headroom and diagnostics

Two further physical attempts completed cited search but failed later with a generic audio/protocol error. Those sanitized historical records do not prove the exact failure condition. Search-enabled responses now have a 1,024-token/24-second bound, with matching PCM conversion; other modes retain 512 tokens/12 seconds. New safe categories distinguish audio overflow from incomplete model output. Regression coverage includes a 13-second search answer, 25-second rejection and longer-answer conversion through the live pipeline. 139 tests and Ruff F pass.

Stable backend `web-search-6c10d97` is active. A real new-budget Python.org search completed with one cited source and 6.15 seconds of generated/converted audio (1,558 input / 521 output Realtime tokens). Actual post-fix device search playback remains pending; do not infer it from backend generation. The separately selected custom GPT-Live voice is not yet a production model migration.

## Selected GPT-Live speech-layer integration

An optional speech layer now requests a text-only Realtime answer and streams `gpt-live-1.1` speech in privately selected prompt-generated voice metadata. It preserves buttons/search and does not implement full-duplex conversation. Real tests: selected16kHz speech yielded87decodable Opus frames (5.22sec), with a finalized7-second session; a fixed3-second audio input produced a12-character text answer (112input/36output reasoning tokens) and66new-voice frames, with a finalized5-second speech session. No user recording or answer transcript was retained.

Independent review found cancellation ownership, traffic-independent audio deadlines, duplicate close requests, total startup timing and TLS-input report collisions. These were reproduced and fixed; the outgoing/displayed text bound was also normalized. Full183 tests and Ruff F pass, including blocked badge-send cancellation, first/post-speech chatter, partial PCM, one close attempt, absolute startup timing and TLS path aliases. Private selected voice IDs/prompt metadata remain outside source. Deployment and combined physical search/new-voice/cancel acceptance are tracked separately; generated audio alone does not establish audible playback.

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

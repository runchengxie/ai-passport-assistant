# Offline hardware acceptance

Code revision: `661dfa7fb08499a83f4964e04b81ff0daf8abf2f`. Firmware variant: `ai-passport-local`, ESP-IDF 6.1.1. The current milestone is offline playback, not live AI Q&A.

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
| Wi-Fi connection to LAN | Awaiting user provisioning |
| Microphone upload and audible reply | Awaiting physical test |
| Physical cancel, volume and language selection | Awaiting physical test |
| Physical restore drill | Not performed |
| OpenAI model calls | Not enabled; no API call performed |

Private deployment manifests, logs and complete backup images remain outside source under the owning data directory. They include identifying information and must not be published. Runtime source is copied to a stable release path, not served from a temporary worktree. No transcript or recording is retained by the offline backend.

The independent code review found lifecycle, transport-bound and flash-approval issues; these were fixed and covered by regression tests before the device was written. Inherited Wi-Fi/volume/network-error labels still fall back to English after selecting Chinese; four main statuses, waiting state and settings have runtime translations.

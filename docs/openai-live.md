# Repeated OpenAI voice questions

[中文](openai-live.zh-CN.md)

The user explicitly authorized ongoing API use after the initial one-shot experiment. Start the existing backend with `--openai-live "$CONFIG_ROOT/projects/ai-passport-assistant/providers.toml"` instead of `--openai-once` and `--attempt-file`. Offline mode remains the default when neither provider flag is supplied. Live and one-shot flags are mutually exclusive.

Without search enabled, every button-submitted question makes one independent `gpt-realtime-2.1-mini` request. Input must be 0.12–60 seconds; output is limited to 512 tokens and 12 seconds of audio. Only one turn is active in the process. No request happens while idle, and failures are never automatically retried. Press OK to record, then OK to submit; during a reply OK cancels. AI-generated voice is identified on screen. This version does not retain conversation context.

The key remains on the computer. No audio or transcript is logged or retained; logs contain sanitized failure categories and token totals. Old one-shot receipts remain untouched. To return offline, restart with the standard offline command. Runtime source must be served from a stable release directory, with required host proxy variables explicitly forwarded when using a service manager. See [the one-shot guide](openai-once.md) for provider configuration, proxy setup and official API references.

Current implementation has automated repeated-turn and failure/recovery coverage. Real API roundtrip and device playback are recorded separately in [hardware validation](hardware-validation.md). Continuous mode permits ongoing charges as explicitly authorized, rather than promising a total dollar cap.

Recording has a 60-second wall-clock deadline; press OK before it expires. This firmware does not automatically submit or show a countdown at the limit. One-shot mode retains its original 4.98-second cap. Long input is decoded/resampled within explicit 60-second byte limits, with a 60-second external-response deadline inside the existing 90-second backend response deadline. Without search mode, output remains capped to 12 seconds/512 tokens; search mode permits up to two responses of 24 seconds/1,024 tokens each and plays only the final response. Long-input limits are automated-test verified; a full-minute physical recording has not been exercised.

Optional [on-demand web search](web-search.md) adds one read-only lookup for current-information questions; it is separately enabled and does not change the firmware.

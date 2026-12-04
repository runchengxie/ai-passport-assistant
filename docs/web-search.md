# On-demand web search

[中文](web-search.zh-CN.md)

Ask a current-information question, or explicitly say “search for …”. The voice model can request one read-only web lookup, then speak a short answer mentioning the source. Ordinary conversation skips search. Weather questions need a city; the badge does not provide location. Weather searches use a fixed forecast-site allowlist (China Weather, NMC, CMA, weather.gov, Met Office, weather.com, Météo-France, JMA and BOM) to avoid hosted weather widgets without citeable URLs. Other searches remain unrestricted. Relative dates use the computer’s local time and offset; specify another location/time zone explicitly when needed. Current information can still be unavailable or inaccurate; check the sources when it matters.

The deployed voice model and Sage voice stay unchanged. Search uses `gpt-5.4-mini` with the Responses API `web_search` tool and the existing private OpenAI key. This adds paid search/model usage only on requested lookups. It does not enable account actions, purchases, arbitrary URL fetching or background searches. There is no automatic retry.

## Enable or disable

Add these flags to the existing [live backend command](openai-live.md):

```sh
--web-search --search-report "$DATA_ROOT/ai-passport/runtime/web-search/latest-sources.html"
```

Create the report's parent directory privately before starting the service. Forward required proxy variables to the service as with the existing live backend. The new `httpx[socks]` dependency is declared in `pyproject.toml`; install the project into the backend environment before restarting. Without `--web-search`, live voice continues with no search tool; offline and one-shot modes cannot enable it. No firmware update is needed.

The source report contains clickable HTTPS source titles/URLs and the retrieval time from the latest **successful** search. It does not save the question, answer, recording or API key. Open this private HTML file on the computer; links cannot be clicked on the badge. A failed search does not replace the preceding successful report, so check its timestamp. The report may reveal the topic through source titles/URLs; it is local, not a public web server.

A search request is limited to 20 seconds, 400 query characters, 256 KiB response, 6,000 evidence characters and five source links. A button-triggered turn makes at most two Realtime responses, each capped to 1,024 tokens and 24 seconds of generated audio when search mode is enabled, plus one search request with 1,000 output tokens and one hosted tool call. Any spoken “let me check” preamble is discarded; only the final answer, at most 24 seconds, reaches the badge. Without search mode the original 512-token/12-second caps remain. The whole external turn still has a 60-second deadline. Tool arguments, returned evidence and provider errors are bounded/validated. Cancellation closes the transports. Search failure is returned explicitly as unavailable; the voice instructions require an honest failure message rather than fabricated live facts.

Queries and audio are sent to OpenAI for processing. Local logs retain only sanitized statuses, source counts and Realtime token totals (not the additional search usage). Search sets `store: false`; local recording/transcript retention remains disabled. Each question is independent, as before.

Official references: [Realtime function calling](https://developers.openai.com/api/docs/guides/realtime-conversations#function-calling), [web search and citations](https://developers.openai.com/api/docs/guides/tools-web-search), [search model capabilities](https://developers.openai.com/api/docs/models/gpt-5.4-mini).

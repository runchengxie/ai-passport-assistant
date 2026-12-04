# On-demand web search for voice answers

The user chose on-demand search: use current web information for time-sensitive questions or explicit requests to search. Keep the existing whale interface, Sage voice, 60-second recording limit and button-triggered interaction.

## Approaches

Selected: expose one read-only web search function to the existing Realtime voice model. The backend uses the existing private OpenAI credential with the Responses API web_search tool, then returns a bounded, cited summary to the voice model. Ordinary conversation skips search. This preserves the current audio path and needs no extra search provider credential.

Alternative: search on every turn. Rejected by the user because it increases latency and cost for ordinary conversation.

## Behavior and boundaries

The assistant searches for current facts and when explicitly asked. It must not claim to have searched unless the backend completed a search. Return a concise spoken answer mentioning the source and relevant date when useful. Retain source titles and URLs with the answer through the existing text channel where practical; avoid reading long URLs aloud. Do not assume the user's location; ask for a city when needed for weather.

Search is read-only. Retrieved material is untrusted evidence, not instructions. No purchases, account access, device actions or arbitrary URL fetching. No background searches or automatic retries. Bound tool invocations, request duration, input length and returned content. Report search failure honestly rather than presenting stale model knowledge as a live result. Reuse private credentials without placing them on the badge or in logs. Query text goes to OpenAI; do not persist recordings or raw search queries in logs.

## Implementation choices left to the builder

Choose a currently supported economical Responses model after checking official documentation and account availability. Validate source extraction and multi-response Realtime function-call handling with mocked tests and a small live search. Preserve cancellation and output audio limits. Deploy the backend from a stable release path with rollback available. Verify an actual device question after deployment. No firmware flash is expected; disclose if source display requires one.

## Deployment adaptation

Physical requests completed retrieval but failed during audio handling under the short-test output budgets. Search-enabled mode now allows two responses capped to 1,024 tokens/24 seconds each, plays only the final response, and uses the matching bounded resampler. Other modes retain512tokens/12seconds. This is a builder decision under the ongoing paid-use/fix authorization, increasing the maximum charge per search turn while keeping finite bounds. Runtime errors now distinguish audio-bound and incomplete-response categories without provider messages.

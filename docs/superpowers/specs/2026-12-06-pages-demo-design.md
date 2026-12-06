# Public demo and beginner introduction

The owner requested a GitHub Pages demo, prefers Astro/TypeScript, explicitly requested dark-mode switching and a plain-language newcomer README with technical detail under docs.

## Product

A static, mobile-friendly introduction with an interactive 240×320 badge simulation, clear scripted-demo labeling, setup/docs/repository links and visible artwork attribution. Preserve the whale identity; no microphone, device access, model calls, credentials, personal recordings, private voice IDs or runtime logs belong in the website.

Use Astro 7.4.14, TypeScript 7.0.2, native CSS and a small TS state machine. English default; explicit Chinese switch persisted where storage is available. Light/dark/system theme persisted; system changes affect only system mode. Respect reduced-motion preferences, keyboard focus and legible dark/light colors.

The simulation demonstrates idle/listen/think/speak/settings and interrupt/retry. Timers carry a turn generation so cancelled work cannot reappear. Settings stay on static pages. Verified physical capabilities are distinguished from the scripted browser experience and unimplemented custom wake models.

## Build and assets

Source lives under site/. tools/build_site.py copies only source inputs to an explicitly selected external work directory, installs locked public npm dependencies there, builds into an external output directory and leaves artifacts outside the repo. CI uses RUNNER_TEMP; local runs use DATA_ROOT/ai-passport task directories.

The existing CC BY-NC-SA 4.0 whale artwork is obtained at build time from the already pinned public upstream WebM, verified by its Git blob digest, and exported as a static transparent first-frame poster with ffmpeg. Do not commit the raw animation or converted packs. Retain source/creator/license and conversion attribution in the deployed site.

## Publishing and README

Use the existing Pages workflow deployment setting. PRs build/test only; reviewed main pushes deploy with the standard GitHub Pages environment and least job permissions. Verify the deployed URL and base-prefixed assets. README English/Chinese stay aligned and short: purpose, features, requirements, demo/quick start and current scope; move technical navigation and reproduction details to docs.

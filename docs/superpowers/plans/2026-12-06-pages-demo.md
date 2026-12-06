# Pages demo implementation plan

> Native execution with final independent review; standing-authorized integration/deployment.

**Goal:** Publish an accessible bilingual static demo with persisted dark/light/system themes and a newcomer-friendly README.
**Architecture:** Astro static page, typed simulation/preferences, native CSS; external build snapshot and locked dependencies; GitHub Pages Actions.
**Tech Stack:** Astro 7.4.14, TypeScript 7.0.2, Node 24, Python/ffmpeg asset preparation.
**Spec:** docs/superpowers/specs/2026-12-06-pages-demo-design.md

## Review focus

No secret/live API/device input; stale timer cancellation; denied storage and invalid preferences; complete locale/theme coverage; base paths/mobile/reduced motion; pinned artwork attribution; only intended static files published.

- [x] Failing typed-state/preferences tests, then implement simulation and theme/language controls.
- [x] Build page/styles/assets and external build runner; verify desktop/mobile and theme/locale interaction.
- [x] Add Pages PR build/main deploy workflow; align beginner READMEs and detailed docs, including actual hardware acceptance.
- [ ] Full checks and independent review; merge current-main result, verify deployment/assets and clean task-only worktree/branch.

Ruling: use native TS/CSS without an additional UI framework — the demo has small local interaction; costs revisiting the component layer if it becomes a full device console.

## Validation and review

TypeScript checks, all 3 state/preferences tests and the Astro static build passed. Isolated Firefox verified desktop and actual 390×844 CSS viewport layouts, light/dark/system switching, language/theme persistence, scripted conversation, stale timer cancellation, static menu selection and accessible status content. No physical screen-reader acceptance is claimed. The source has no microphone, model API or device integration.

Backend tests: 347 passed, 8 skipped. Vendor build-script tests: 83 run, 27 skipped. New documentation relative links resolve. Independent review found two important accessibility omissions; both were fixed with a stable localized atomic live status and re-reviewed without remaining important/critical findings. Minor localization, prose spacing and report-claim wording were corrected.

Ruling: keep the existing configurable Python backend and C++ ESP-IDF firmware; the public demo adds a static presentation layer. Runtime fault investigation remains separate and is explicitly disclosed.

Current-main combination with merged diagnostic PR24 was validated again: 357 pytest passed, 8 skipped. Site source and build inputs are unchanged from the reviewed final browser/build checks. Remote checks will cover this updated PR revision before merge.

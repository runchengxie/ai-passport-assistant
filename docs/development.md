# Development

[简体中文](development.zh-CN.md)

Use the layer appropriate to the work: ESP32 device code is C++ with ESP-IDF C drivers; the computer backend remains Python; the public static demo uses Astro and TypeScript. Rewriting the backend in C++ is not currently supported by a measured bottleneck.

## Backend

Use Python 3.12+, install `.[test]`, then run:

```sh
python -m pytest
python -m unittest discover -s firmware/scripts/tests -v
```

See [setup](setup.md) for audio dependencies and private provider configuration. Keep generated audio, builds, logs and backups under the configured project data directory, and credentials under the private configuration root.

## Device

Use ESP-IDF 6.1.1 and the canonical AI Passport board builder. Variant choices and resources are documented in [standalone firmware](standalone-firmware.md), [USB transport](usb-transport.md) and [performance analysis](performance-analysis.md). Read [recovery](recovery.md) before any device write. A build or host simulation does not establish physical acceptance.

## Static demo

Source is under `site/`; dependencies are locked in `site/package-lock.json`. Node 24 and ffmpeg are required. The build runner creates a fresh external snapshot so dependencies, generated poster, caches and output stay outside source:

```sh
python tools/build_site.py \
  --work-dir "$DATA_ROOT/ai-passport/experiments/my-demo-build" \
  --output-dir "$DATA_ROOT/ai-passport/experiments/my-demo-output"
```

Choose unused directories; existing artifacts are preserved. The runner verifies the pinned public artwork's Git blob, exports a transparent static poster, then runs TypeScript checks, state/preferences tests and Astro build. Only the output directory is publishable. The website contains no model connection or credentials.

The Pages workflow builds pull requests and deploys reviewed `main` pushes using the existing `github-pages` environment. It publishes a project site under `/ai-passport-deepseek-maid/`; test base-prefixed assets before merging. Follow [artwork attribution](../site/public/ARTWORK.txt), including noncommercial/share-alike terms.

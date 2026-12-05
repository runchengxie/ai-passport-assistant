# Dedicated firmware memory optimization

The owner delegated further route-B optimization and remaining voice work. Keep the established ESP32-C3 / ESP-IDF 6.1.1 / ESP-SR 2.4.7, alpha whale appearance, 5 FPS, buttons, protocol and identity-preserving partition contract. The existing stable local variant remains the fallback. The dedicated standalone variants are opt-in and may adopt reviewed, hardware-validated lifecycle changes. No stack size reduction: observed Opus stack use reached 19,836 of 24,576 bytes.

## Approaches and decision

A full audio/UI rewrite could remove more dependencies but would invalidate working behavior. Incremental ownership changes offer measurable RAM savings while retaining mature SDK codecs. Pursue those first; investigate streaming rendering separately, without replacing production rendering until exact pinned-LVGL display-pixel parity is demonstrated. This is the builder's choice under the owner's delegated implementation authority.

## Codec ownership

For standalone only, allocate encoder/decoder lazily inside the codec worker. Before rearming WakeNet, asynchronously request release of idle Opus handles, and defer wake allocation until the worker acknowledges. Main/audio tasks never wait for worker completion. The worker owns encoder open/process/close; decoder open/process/reset/close share its existing mutex. Same-rate reopening must work after release, allocation failure remains retryable, and queued/in-flight work plus capture/playback generation guards remain valid. Keep 24 KiB codec stack. Use the existing send-available event to wake main after release where practical. Expose `bool PrepareWakeResources()`; legacy implementation returns true without behavior changes.

Lite raw-output scratch must not retain 1,920 bytes during wake-only monitoring. Allocate it when voice processing starts and release under output mutex after disabling. Recheck processing enabled under that mutex so a waiting feed cannot refill a released buffer.

## Measurement and renderer research

Record numeric heap/largest-block deltas around codec release/allocation and resource state. Do not quote unrelated 48 kHz stereo SDK benchmarks as savings. Preserve private raw logs outside source. The current 32,256-byte source animation frame is a promising second target, but pinned LVGL incremental get_area does not preserve global transform semantics at scale384. A row cache/custom adapter must prove all200 rendered frames, clipping and chunk boundaries before adoption. Existing lossless compression trials remain storage evidence, not an installed decoder.

## Validation and boundaries

Unit/production-handler tests for lazy creation, same-rate reopen, failed allocation retry, in-flight release deferral and cancel generations; full suites and real standalone wake build. Fresh backup, pinned source/image manifests and NVS/CardID readback before device writes. Offline hardware repeat/cancel/reconnect checks, heap/stack and no-error evidence before claiming gains. Long paid use is authorized separately with current model/voice, existing per-turn bounds and search off for validation. Custom wake-word training, provider migration, measured power and exact renderer parity require their own evidence; no vendor contact or purchase is authorized by this investigation.

# Recording heap boundary diagnostics

Optional checks locate the first observed damaged heap around the recording transition on the ESP32-C3 standalone application. This is diagnostic instrumentation, not a repair or evidence of a stable device.

The assigned approach is a small inline helper and explicit checks before and after each relevant operation. Compared with periodic monitoring, these checks identify a narrower interval but pause the calling task and change timing. Full heap tracing would produce more allocation history and substantially more data; it is outside this change.

`CONFIG_LOCAL_HEAP_CHECKS` defaults off and depends on `LOCAL_STANDALONE`, `IDF_TARGET_ESP32C3` and `!LOCAL_USB_TRANSPORT` (Wi-Fi only, because ROM output must not enter framed USB). Disabled checks perform no SDK calls or logging. Enabled checks print a fixed numeric stage and label with `esp_rom_printf`, call `heap_caps_check_integrity_all(true)`, and immediately call `esp_system_abort` with a fixed reason if integrity fails. No request text, endpoint, token, model name or other dynamic data enters the marker or abort reason. There are no new tasks, timers or application buffers.

Check boundaries surround wake detection disable, WakeNet resource release and capture reset in `StartCapture`; capture reset, start-listening send, voice-processing enable and each display update in `StartAudio`; and the SDK model-list init/deinit and WakeNet create/destroy operations. Existing return paths and operation order remain intact. Concurrent tasks can still mutate the heap between checks: the first failing boundary narrows observation, not necessarily the writer or thread responsible.

Host tests compile the production helper and extracted actual methods with ESP dependencies stubbed. They verify successful ordering, fail-fast behavior at each observed boundary, and diagnostics-off behavior without linking ESP diagnostic functions. They do not simulate allocator corruption or establish the root cause.

For a controlled target build, add `CONFIG_LOCAL_HEAP_CHECKS=y` and `CONFIG_HEAP_POISONING_LIGHT=y` to an external task-specific sdkconfig defaults snapshot, and remove any conflicting `CONFIG_HEAP_POISONING_DISABLED=y` selection. Keep the ordinary board variant unchanged. Confirm generated sdkconfig selects LIGHT and not COMPREHENSIVE or DISABLED. Light poisoning checks allocation guards, adds memory/time overhead and changes allocation layout. Record exact source revision, generated config selections and installed app identity alongside results outside the repository. Target build, flash approval, device capture and review are handled by the coordinating agent; none are performed by these host tests.


## Fixed stages

Each pair is a before/after check. A marker means the integrity check is about to run, not that it passed. Only a subsequent marker known to come from the same sequential call path can establish that an earlier check completed successfully. The next marker in the combined log, global marker order and numeric stage order do not prove completion, because tasks can interleave. A failing boundary does not identify the corrupting writer. A failed check prints SDK corruption diagnostics and aborts with `Local heap integrity check failed`.

| IDs | Operation | Labels |
| --- | --- | --- |
| 100 / 101 | StartCapture disables wake detection | `capture_before_disable` / `capture_after_disable` |
| 102 / 103 | StartCapture releases WakeNet resources | `capture_before_release` / `capture_after_release` |
| 104 / 105 | StartCapture resets capture queues | `capture_before_reset` / `capture_after_reset` |
| 200 / 201 | StartAudio resets capture queues | `audio_before_reset` / `audio_after_reset` |
| 202 / 203 | StartAudio sends start-listening | `audio_before_send` / `audio_after_send` |
| 204 / 205 | StartAudio enables voice processing | `audio_before_enable` / `audio_after_enable` |
| 206 / 207 | StartAudio clears chat messages | `audio_before_clear` / `audio_after_clear` |
| 208 / 209 | StartAudio sets listening status | `audio_before_status` / `audio_after_status` |
| 210 / 211 | StartAudio sets neutral emotion | `audio_before_emotion` / `audio_after_emotion` |
| 300 / 301 | SDK model-list init | `model_before_init` / `model_after_init` |
| 302 / 303 | SDK WakeNet create | `wakenet_before_create` / `wakenet_after_create` |
| 304 / 305 | SDK WakeNet destroy | `wakenet_before_destroy` / `wakenet_after_destroy` |
| 306 / 307 | SDK model-list deinit when owned | `model_before_deinit` / `model_after_deinit` |

Markers have the fixed form `PassportHeap stage=100 label=capture_before_disable`. Different tasks may interleave markers. In particular the outer resource-release checks can enclose model-destroy/deinit checks; do not interpret numeric order as chronological order. A crash inside the integrity checker itself may leave only the preceding marker. These checks do not inspect application stacks, and a clean result cannot rule out out-of-bounds writes that have not damaged detectable heap metadata or guards.

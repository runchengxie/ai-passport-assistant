# B1 foundation and optional WakeNet

The owner approved progressive B1 development and delegated implementation details on 2026-12-05. This first increment keeps the proven board drivers, LVGL, Opus and backend protocol; it creates a hardware-independent wake eligibility policy as an application/service boundary rather than claiming a complete independent firmware.

## Approaches

Selected: incrementally separate product policy from imported Application and add an opt-in experiment variant. A second complete ESP-IDF application would duplicate lifecycle integration before resource measurements. Merely enabling the existing WakeNet flag would retain incompatible vendor wake/upload behavior.

## Behavior and constraints

Use ESP-IDF 6.1.1 and pinned ESP-SR, C3 WakeNet9s nihaoxiaozhi, no AFE/MultiNet. Default production variant remains button-only. Experimental variant exposes a persistent wake setting, off until enabled. Only configured, network-connected, idle, playback-drained, error-free, menu-closed terminals with no pending/cancelling turn may wake. A wake starts manual-stop capture through the existing local start handler; no wake cache, wake metadata or idle audio is uploaded. OK submits as before. Disable and release standalone inference before recording/connecting; restore only when eligible. Initialization failure must preserve button capture and avoid repeated allocation attempts until restart.

Add optional low-priority diagnostics with bounded task snapshots, interval CPU/idle shares, stack watermarks and internal heap free/minimum/largest block. No raw audio, tokens or transcript logging. Diagnostics are experimental overhead, not production measurements.

Preserve transparent whale assets, backend contract, NVS keys, partition table and CardID range. No device flashing, paid calls or deployment changes. Generated builds and reports belong under DATA_ROOT/ai-passport in task-specific directories. Runtime, wake accuracy and power claims require physical validation.

## Acceptance

Host tests cover wake eligibility across turn/menu/network/playback conditions and actual local wake routing and audio initialization failure fallback. Compile button-only and WakeNet experiments with the same source revision, inspect application/assets/partition sizes and record available size reports. Document the remaining physical stress-test matrix and the next B1 extraction boundary.

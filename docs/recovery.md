# Device recovery

[简体中文](recovery.zh-CN.md)

Keep the original and locally completed Lobster GO full backups private under the owning data directory. Each is exactly 8,388,608 bytes and has a manifest SHA256. Never publish a full dump: it includes device identity. Before recovery, back up the current voice terminal image/configuration and query the connected chip and MAC with esptool. Compare the observed MAC with the intended device and validate image size and SHA256; `tools.restore_image.restore_arguments` enforces these offline preconditions.

After those checks, a full backup can be written at address `0x0` with esptool. Full recovery deliberately restores that same device's identity and game/settings state. It rolls back subsequent changes, including voice Wi-Fi and backend configuration. Never use another device's dump. Recovery has not yet been exercised physically; a successful backup comparison is not a restoration test.

New voice firmware is flashed by segments from `flasher_args.json`, validated with `tools.flash_device.FlashPlan`. Bind it with `bind_release` to the independently recorded release manifest SHA256, expected source revision and intended/observed device MAC before calling `write_arguments`; unbound plans cannot produce write commands. Every erased sector must avoid identity bytes at `0x356000..0x359fff`; automatic full-chip erase and vendor OTA are disabled for the local variant. Restoring the old app alone is insufficient after changing the partition table: use the verified full game backup.

# Device backup, guarded installation and recovery

[简体中文](recovery.zh-CN.md)

Firmware installation is currently a **manual developer workflow**. There is no complete one-click installer or public device-specific approval manifest. Use your own AI Passport ESP32-C3/8MiB device, verified backup and reviewed build. The workflow was tested with Secure Boot and flash encryption disabled; do not proceed with an unknown or different security state. Commands below read/verify only; they do not grant a write approval.

## Create your own trusted backup

Use a separate environment with the tested `esptool==5.7.0`. Set `PASSPORT_PORT` to your device's actual serial port and choose a new private backup directory. Close other serial monitors first. Serial operations can reset the badge.

```sh
python -m pip install esptool==5.7.0
export PASSPORT_PORT="/dev/ttyACM0"  # replace if needed
export PASSPORT_BACKUP_DIR="$DATA_ROOT/ai-passport/backups/my-device-before-install"
(
set -e
umask 077
mkdir -p "$DATA_ROOT/ai-passport/backups"
mkdir -m 700 "$PASSPORT_BACKUP_DIR"  # choose another name if it already exists
python -m esptool --chip esp32c3 --port "$PASSPORT_PORT" --after no-reset read-mac
python -m esptool --chip esp32c3 --port "$PASSPORT_PORT" --after no-reset flash-id
python -m esptool --chip esp32c3 --port "$PASSPORT_PORT" --after no-reset get-security-info
python -m esptool --chip esp32c3 --port "$PASSPORT_PORT" --after no-reset read-flash 0x0 0x800000 "$PASSPORT_BACKUP_DIR/flash-full.bin"
python -m esptool --chip esp32c3 --port "$PASSPORT_PORT" --after no-reset verify-flash 0x0 "$PASSPORT_BACKUP_DIR/flash-full.bin"
chmod 600 "$PASSPORT_BACKUP_DIR/flash-full.bin"
sha256sum "$PASSPORT_BACKUP_DIR/flash-full.bin"
)
```

Confirm ESP32-C3,8MiB flash, the intended device MAC and disabled security features from the observations. Keep the device in download mode between reading and verification; do not boot application code that could change saved state. Reboot only after verification and recording the backup details.

Privately record the backup path, exact8,388,608-byte length, SHA256, intended MAC and verification result. Store the expected digest independently of later copies; do not regenerate the expected value from a potentially changed image. A full dump contains identity and settings; never publish or use another device's dump.

## Prepare your own release approval

Use a clean, reviewed source commit and the [asset/build workflow](companion-ui.md). Record its40-character source revision before building. `tools/build_firmware.py` creates an external build snapshot; it does **not** create an approval manifest or write the badge.

For that exact build, inspect `build/flasher_args.json` and create a private JSON manifest containing:

- `board`: `ai-passport-local`.
- `source_revision`: the recorded40-character commit.
- `segments`: a map from each hexadecimal offset (`0x0`, `0x8000`, `0x10000`, `0x360000`, and optional approved `0x9000`) to that segment's integer `size` and full lowercase SHA256 `sha256`.

`FlashPlan.from_flash_args(path, "esp32c3", 0x800000)` exposes each segment's `offset`, `size` and `digest`. Call `validate()` to reject changed files, overlaps, out-of-range sectors and identity erasure. Keep the manifest SHA256 and source revision independently as the reviewed approval; a downloaded or freshly changed manifest is not automatically trusted.

Immediately before a write, observe the connected chip/flash size and MAC again. Call `bind_release(manifest_path, expected_digest, expected_revision, expected_mac, observed_mac)` with those independent approvals, then `write_arguments()`. This returns arguments only: the operator's own serial write procedure must use the same observed device, verify every written segment and compare the identity bytes afterward. There is deliberately no blind full-chip erase or unguarded installation command here.

Every erased sector in a segmented installation must avoid `0x356000..0x359fff`. The guard checks the exact identity-preserving partition table and segment limits. Preserve NVS unless replacing settings is explicitly intended; an optional NVS segment is not required for an existing configured badge. Vendor OTA/full-chip erase are disabled in the local variant.

## Restore that same device

Back up the current state first. `tools.restore_image.restore_arguments(image, expected_digest, expected_mac, observed_mac)` rejects a wrong MAC, a non8MiB image or a digest mismatch before returning full-image write arguments at `0x0`. Full restore intentionally restores the same device's identity and saved state, rolling back subsequent Wi-Fi/backend settings. Restoring only the old app may be insufficient after partition changes.

A successful backup digest/readback comparison is **not** a physical restoration test. The original-device restore drill remains unperformed in this project's hardware records.

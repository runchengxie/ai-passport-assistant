import hashlib, json
import pytest
from tools.flash_device import FlashPlan


def make(tmp_path, offset=0x10000, size=4096):
    f = tmp_path / "app.bin"
    f.write_bytes(bytes(size))
    p = tmp_path / "flasher_args.json"
    p.write_text(
        json.dumps(
            {
                "flash_files": {hex(offset): "app.bin"},
                "extra_esptool_args": {"chip": "esp32c3"},
                "flash_settings": {"flash_size": "8MB"},
            }
        )
    )
    return p


def test_identity_guard_uses_erased_sector_range(tmp_path):
    for offset, size in [
        (0x356000, 4096),
        (0x355FFF, 1),
        (0x355000, 8192),
        (0x359FFF, 2),
    ]:
        with pytest.raises(ValueError):
            FlashPlan.from_flash_args(
                make(tmp_path, offset, size), "esp32c3", 0x800000
            ).validate()


def test_wrong_chip_out_of_bounds_and_digest_mismatch_refused(tmp_path):
    with pytest.raises(ValueError):
        FlashPlan.from_flash_args(make(tmp_path), "esp32s3", 0x800000)
    with pytest.raises(ValueError):
        FlashPlan.from_flash_args(
            make(tmp_path, 0x7FF000, 8192), "esp32c3", 0x800000
        ).validate()
    plan = FlashPlan.from_flash_args(make(tmp_path), "esp32c3", 0x800000)
    plan.validate()
    (tmp_path / "app.bin").write_bytes(b"changed")
    with pytest.raises(ValueError):
        plan.validate()


def test_safe_segment_gets_explicit_write_arguments(tmp_path):
    plan = FlashPlan.from_flash_args(make(tmp_path), "esp32c3", 0x800000)
    plan.validate()
    with pytest.raises(ValueError):
        plan.write_arguments()


def test_unapproved_plan_never_produces_write_arguments(tmp_path):
    plan = FlashPlan.from_flash_args(make(tmp_path), "esp32c3", 0x800000)
    with pytest.raises(ValueError):
        plan.write_arguments()


def release_fixture(tmp_path, wrong_layout=False):
    import struct

    files = {
        "0x0": "boot.bin",
        "0x8000": "partition.bin",
        "0x10000": "app.bin",
        "0x360000": "assets.bin",
    }
    for f in files.values():
        (tmp_path / f).write_bytes(bytes(32))
    table = bytearray()
    for name, t, st, off, size in [
        ("nvs", 1, 2, 0x9000, 0x6000),
        ("phy_init", 1, 1, 0xF000, 0x1000),
        ("factory", 0, 0, 0x10000, 0x340000),
        ("cardid", 1, 2, 0x356000, 0x4000),
        ("assets", 1, 0x82, 0x350000 if wrong_layout else 0x360000, 0x4A0000),
    ]:
        table.extend(
            struct.pack("<HBBII16sI", 0x50AA, t, st, off, size, name.encode(), 0)
        )
    table.extend(bytes([255]) * 32)
    (tmp_path / "partition.bin").write_bytes(table)
    args = tmp_path / "flasher_args.json"
    args.write_text(
        json.dumps(
            {
                "flash_files": files,
                "extra_esptool_args": {"chip": "esp32c3"},
                "flash_settings": {"flash_size": "8MB"},
            }
        )
    )
    manifest = tmp_path / "release.json"
    manifest.write_text(
        json.dumps(
            {
                "board": "ai-passport-local",
                "source_revision": "a" * 40,
                "segments": {
                    o: {
                        "size": len((tmp_path / f).read_bytes()),
                        "sha256": hashlib.sha256(
                            (tmp_path / f).read_bytes()
                        ).hexdigest(),
                    }
                    for o, f in files.items()
                },
            }
        )
    )
    return args, manifest, hashlib.sha256(manifest.read_bytes()).hexdigest()


def test_release_binding_rejects_other_device_and_partition_layout(tmp_path):
    args, manifest, digest = release_fixture(tmp_path)
    plan = FlashPlan.from_flash_args(args, "esp32c3", 0x800000)
    with pytest.raises(ValueError):
        plan.bind_release(
            manifest, digest, "a" * 40, "aa:bb:cc:dd:ee:ff", "00:11:22:33:44:55"
        )
    plan.bind_release(
        manifest, digest, "a" * 40, "aa:bb:cc:dd:ee:ff", "aa:bb:cc:dd:ee:ff"
    )
    assert plan.write_arguments()[0] == "0x0"
    (tmp_path / "app.bin").write_bytes(b"unrelated C3 image")
    replacement = FlashPlan.from_flash_args(args, "esp32c3", 0x800000)
    with pytest.raises(ValueError):
        replacement.bind_release(
            manifest, digest, "a" * 40, "aa:bb:cc:dd:ee:ff", "aa:bb:cc:dd:ee:ff"
        )
    args, manifest, digest = release_fixture(tmp_path, wrong_layout=True)
    with pytest.raises(ValueError):
        FlashPlan.from_flash_args(args, "esp32c3", 0x800000).bind_release(
            manifest, digest, "a" * 40, "aa:bb:cc:dd:ee:ff", "aa:bb:cc:dd:ee:ff"
        )


def test_failed_rebinding_revokes_previous_write_approval(tmp_path):
    args, manifest, digest = release_fixture(tmp_path)
    plan = FlashPlan.from_flash_args(args, "esp32c3", 0x800000)
    plan.bind_release(
        manifest, digest, "a" * 40, "aa:bb:cc:dd:ee:ff", "aa:bb:cc:dd:ee:ff"
    )
    with pytest.raises(ValueError):
        plan.bind_release(
            manifest, digest, "a" * 40, "aa:bb:cc:dd:ee:ff", "00:11:22:33:44:55"
        )
    with pytest.raises(ValueError):
        plan.write_arguments()

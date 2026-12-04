import json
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
    assert plan.write_arguments() == ["0x10000", str(tmp_path / "app.bin")]

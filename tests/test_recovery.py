import hashlib
import pytest
from tools.restore_image import restore_arguments


def test_full_image_size_digest_and_device_must_all_match(tmp_path):
    p = tmp_path / "flash.bin"
    p.write_bytes(bytes(0x800000))
    digest = hashlib.sha256(p.read_bytes()).hexdigest()
    assert restore_arguments(p, digest, "aa:bb:cc:dd:ee:ff", "aa:bb:cc:dd:ee:ff") == [
        "0x0",
        str(p.resolve()),
    ]
    with pytest.raises(ValueError):
        restore_arguments(p, "0" * 64, "aa:bb:cc:dd:ee:ff", "aa:bb:cc:dd:ee:ff")
    with pytest.raises(ValueError):
        restore_arguments(p, digest, "aa:bb:cc:dd:ee:ff", "00:11:22:33:44:55")
    p.write_bytes(b"short")
    with pytest.raises(ValueError):
        restore_arguments(
            p,
            hashlib.sha256(b"short").hexdigest(),
            "aa:bb:cc:dd:ee:ff",
            "aa:bb:cc:dd:ee:ff",
        )

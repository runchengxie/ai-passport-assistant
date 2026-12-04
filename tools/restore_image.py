"""Validate full-device recovery against an observed device identity."""

from pathlib import Path
import hashlib
import re


def restore_arguments(image: Path, digest: str, expected_mac: str, observed_mac: str):
    mac_pattern = r"(?:[0-9a-f]{2}:){5}[0-9a-f]{2}"
    if (
        not re.fullmatch(mac_pattern, expected_mac.lower())
        or expected_mac.lower() != observed_mac.lower()
    ):
        raise ValueError("Device identity does not match")
    data = image.read_bytes()
    if len(data) != 0x800000:
        raise ValueError("Expected full 8 MiB backup")
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("Backup digest mismatch")
    return ["0x0", str(image.resolve())]

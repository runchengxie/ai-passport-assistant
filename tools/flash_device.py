"""Reviewable segmented flash plan. Never erase the whole chip."""

from dataclasses import dataclass
from pathlib import Path
import hashlib, json


@dataclass(frozen=True)
class Segment:
    offset: int
    path: Path
    size: int
    digest: str


@dataclass
class FlashPlan:
    segments: list[Segment]
    flash_size: int

    @classmethod
    def from_flash_args(cls, path, chip, flash_size):
        data = json.loads(path.read_text())
        if (
            chip != "esp32c3"
            or data.get("extra_esptool_args", {}).get("chip") != "esp32c3"
        ):
            raise ValueError("Wrong chip")
        if (
            flash_size != 0x800000
            or data.get("flash_settings", {}).get("flash_size") != "8MB"
        ):
            raise ValueError("Wrong flash size")
        segments = []
        for address, name in data["flash_files"].items():
            f = (path.parent / name).resolve()
            b = f.read_bytes()
            segments.append(
                Segment(int(address, 0), f, len(b), hashlib.sha256(b).hexdigest())
            )
        if not segments:
            raise ValueError("No segments")
        return cls(sorted(segments, key=lambda s: s.offset), flash_size)

    def validate(self, identity_start=0x356000, identity_end=0x35A000):
        previous = 0
        for s in self.segments:
            b = s.path.read_bytes()
            if len(b) != s.size or hashlib.sha256(b).hexdigest() != s.digest:
                raise ValueError("Artifact changed")
            start = s.offset // 4096 * 4096
            end = (s.offset + s.size + 4095) // 4096 * 4096
            if (
                s.offset % 4096
                or not s.size
                or start < previous
                or start < 0
                or end > self.flash_size
            ):
                raise ValueError("Invalid or overlapping segment")
            if start < identity_end and end > identity_start:
                raise ValueError("Identity sector would be erased")
            previous = end

    def write_arguments(self):
        self.validate()
        return [a for s in self.segments for a in (hex(s.offset), str(s.path))]

"""Reviewable segmented flash plan. Never erase the whole chip."""

from dataclasses import dataclass
from pathlib import Path
import hashlib, json, re, struct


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
    approval: dict | None = None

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

    def bind_release(
        self, manifest, expected_digest, expected_revision, expected_mac, observed_mac
    ):
        self.approval = None
        raw = manifest.read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected_digest:
            raise ValueError("Release manifest changed")
        if (
            not re.fullmatch(r"(?:[0-9a-f]{2}:){5}[0-9a-f]{2}", expected_mac.lower())
            or expected_mac.lower() != observed_mac.lower()
        ):
            raise ValueError("Wrong device")
        data = json.loads(raw)
        if (
            data.get("board") != "ai-passport-local"
            or data.get("source_revision") != expected_revision
            or not re.fullmatch(r"[0-9a-f]{40}", expected_revision)
        ):
            raise ValueError("Unapproved source or board")
        self.approval = data
        self._validate_release()
        return self

    def _validate_release(self):
        self.validate()
        if self.approval is None:
            raise ValueError(
                "A verified release and observed device identity are required"
            )
        actual = {
            hex(s.offset): {"size": s.size, "sha256": s.digest} for s in self.segments
        }
        if actual != self.approval.get("segments"):
            raise ValueError("Release artifacts do not match approval")
        limits = {
            0: 0x8000,
            0x8000: 0x9000,
            0x9000: 0xF000,
            0x10000: 0x350000,
            0x360000: 0x800000,
        }
        offsets = {s.offset for s in self.segments}
        if not {0, 0x8000, 0x10000, 0x360000} <= offsets or offsets - set(limits):
            raise ValueError("Unexpected release segments")
        for s in self.segments:
            if s.offset + s.size > limits[s.offset]:
                raise ValueError("Segment exceeds its partition")
        table = next(s.path.read_bytes() for s in self.segments if s.offset == 0x8000)
        partitions = {}
        for offset in range(0, len(table) - 31, 32):
            magic, t, st, start, size, name, flags = struct.unpack_from(
                "<HBBII16sI", table, offset
            )
            if magic != 0x50AA:
                break
            label = name.split(b"\0")[0].decode("ascii")
            if label in partitions or flags:
                raise ValueError("Unexpected partition")
            partitions[label] = (t, st, start, size)
        expected = {
            "nvs": (1, 2, 0x9000, 0x6000),
            "phy_init": (1, 1, 0xF000, 0x1000),
            "factory": (0, 0, 0x10000, 0x340000),
            "cardid": (1, 2, 0x356000, 0x4000),
            "assets": (1, 0x82, 0x360000, 0x4A0000),
        }
        if partitions != expected:
            raise ValueError("Partition layout does not preserve identity")

    def write_arguments(self):
        self._validate_release()
        return [a for s in self.segments for a in (hex(s.offset), str(s.path))]

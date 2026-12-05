"""Compare lossless animation payload sizes without changing device assets."""
import argparse
import hashlib
import json
from pathlib import Path
import zlib

from companion_pack import encode_values

WIDTH, HEIGHT, FRAMES = 96, 112, 50
ACTIONS = ("idle", "cube", "happy", "alert")


def benchmark(directory: Path) -> dict:
    pixels = WIDTH * HEIGHT
    report = {"clips": {}, "input_sha256": {}}
    totals = {"rle": 0, "xor_rle_key10": 0, "zlib_frame_level1": 0}
    for action in ACTIONS:
        path = directory / f"{action}.rgba"
        raw = path.read_bytes()
        if len(raw) != pixels * 4 * FRAMES:
            raise ValueError(f"{path.name}: expected {FRAMES} frames at {WIDTH}x{HEIGHT} RGBA")
        report["input_sha256"][path.name] = hashlib.sha256(raw).hexdigest()
        sizes = dict.fromkeys(totals, 0)
        previous = None
        for frame in range(FRAMES):
            rgba = raw[frame * pixels * 4 : (frame + 1) * pixels * 4]
            colors = [
                (((rgba[i] >> 3) << 11) | ((rgba[i + 1] >> 2) << 5) | (rgba[i + 2] >> 3))
                if rgba[i + 3] else 0
                for i in range(0, len(rgba), 4)
            ]
            alpha = list(rgba[3::4])
            full = 4 + len(encode_values(colors, 2)) + len(encode_values(alpha, 1))
            delta = full
            if previous is not None and frame % 10:
                delta = (4 + len(encode_values([a ^ b for a, b in zip(colors, previous[0])], 2))
                         + len(encode_values([a ^ b for a, b in zip(alpha, previous[1])], 1)))
            sizes["rle"] += full
            sizes["xor_rle_key10"] += min(full, delta)
            planar = b"".join(value.to_bytes(2, "little") for value in colors) + bytes(alpha)
            compressed = zlib.compress(planar, 1)
            if zlib.decompress(compressed) != planar:
                raise ValueError("Lossless verification failed")
            sizes["zlib_frame_level1"] += len(compressed)
            previous = colors, alpha
        report["clips"][action] = sizes
        for codec in totals:
            totals[codec] += sizes[codec]
    # Compare equal frame/index counts. Candidate codec flags/decoder code are not included.
    allowance = 32 + len(ACTIONS) * FRAMES * 8
    report["bytes_with_existing_header_index_allowance"] = {
        codec: size + allowance for codec, size in totals.items()
    }
    report["scope"] = (
        "Storage experiment only; no device format change or embedded decoder. "
        "Lossless relative to existing RGB565+A8 representation. Candidate flags, decoder code, "
        "RAM, CPU, seek latency and power are not measured. XOR uses keyframes every ten frames "
        "and selects full frames whenever smaller; zlib uses independent frames at level 1."
    )
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = benchmark(args.frames_dir)
    # Exclusive creation protects existing authoritative inputs and previous reports.
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2)
        output.write("\n")
    print(json.dumps(report["bytes_with_existing_header_index_allowance"]))


if __name__ == "__main__":
    main()

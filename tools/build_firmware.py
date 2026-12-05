"""Build a disposable source snapshot under DATA_ROOT; source checkout stays clean."""

import argparse, shutil, subprocess, sys
from pathlib import Path


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--companion-pack", type=Path, required=True)
    p.add_argument(
        "--variant",
        choices=("ai-passport-local", "ai-passport-local-diagnostics", "ai-passport-local-wakenet",
                 "ai-passport-standalone", "ai-passport-standalone-wakenet"),
        default="ai-passport-local",
        help="Stable button-only firmware or an opt-in diagnostic experiment",
    )
    p.add_argument("--asset-layout", choices=("legacy", "compact"),
                   help="Defaults to compact for standalone variants, legacy otherwise")
    a = p.parse_args()
    source = Path(__file__).resolve().parents[1] / "firmware"
    output = a.output.resolve()
    if output == source or source in output.parents:
        raise SystemExit("Build output must be outside firmware source")
    if output.exists():
        raise SystemExit("Use a new output directory; existing builds are preserved")
    shutil.copytree(
        source,
        output,
        ignore=shutil.ignore_patterns(
            "build", "managed_components", "sdkconfig", "sdkconfig.old", "__pycache__"
        ),
    )
    subprocess.run(
        [
            sys.executable,
            str(output / "scripts/build.py"),
            "folotoy/ai-passport",
            "--name",
            a.variant,
            "--language",
            "en-US",
            *(["--wake-word", "wn9s_nihaoxiaozhi"] if a.variant.endswith("wakenet") else []),
        ],
        cwd=output,
        check=True,
    )
    from companion_pack import combine_assets
    asset_file = output / "build/generated_assets.bin"
    base = asset_file.read_bytes()
    pack = a.companion_pack.read_bytes()
    if pack[:8] != b"WHALE02\0":
        raise ValueError("Invalid companion frame pack")
    asset_file.with_name("generated_assets-base.bin").write_bytes(base)
    compact = a.asset_layout == "compact" if a.asset_layout else a.variant.startswith("ai-passport-standalone")
    asset_file.write_bytes(combine_assets(base, pack, compact=compact))


if __name__ == "__main__":
    main()

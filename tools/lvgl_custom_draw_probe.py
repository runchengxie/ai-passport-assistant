"""Build the actual pinned LVGL headless custom-decoder dispatch experiment.

This is an integration seam experiment, not a bounded whale renderer. All source
files are compiled unmodified; no opaque decoded pixel pointer is ever supplied.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import re
from pathlib import Path
import subprocess

CONF = '''#ifndef LV_CONF_H
#define LV_CONF_H
#define LV_COLOR_DEPTH 16
#define LV_USE_OS LV_OS_NONE
#define LV_USE_LOG 0
#define LV_USE_STDLIB_MALLOC LV_STDLIB_CLIB
#define LV_USE_STDLIB_STRING LV_STDLIB_CLIB
#define LV_USE_STDLIB_SPRINTF LV_STDLIB_CLIB
#define LV_USE_THORVG_INTERNAL 0
#define LV_USE_THORVG 0
#endif
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lvgl', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    vendor = args.lvgl.resolve()
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=False)
    version = (vendor / 'lv_version.h').read_text()
    values = [int(re.search(rf'#define LVGL_VERSION_{name} (\d+)', version)[1])
              for name in ('MAJOR', 'MINOR', 'PATCH')]
    if values != [9, 5, 0]:
        raise ValueError('experiment requires pinned LVGL9.5.0')
    config = output / 'lv_conf.h'
    config.write_text(CONF)
    flags = ['-O1', f'-DLV_CONF_PATH="{config}"', '-I', str(vendor)]
    sources = sorted((vendor / 'src').rglob('*.c'))
    if not sources:
        raise ValueError('no LVGL C sources')
    def compile_source(source):
        obj = output / (str(source.relative_to(vendor)).replace('/', '_') + '.o')
        subprocess.run(['gcc', '-c', *flags, str(source), '-o', str(obj)], check=True)
        return obj
    with ThreadPoolExecutor(8) as pool:
        objects = list(pool.map(compile_source, sources))
    library = output / 'liblvgl.a'
    subprocess.run(['ar', 'rcs', str(library), *map(str, objects)], check=True)
    harness = Path(__file__).with_suffix('.cc')
    binary = output / 'probe'
    subprocess.run(['g++', '-std=c++17', *flags, str(harness), str(library), '-lm', '-o', str(binary)], check=True)
    result = subprocess.run([str(binary)], check=True, text=True, capture_output=True)
    report = json.loads(result.stdout)
    report['integration_gate'] = 'rejected: custom callback clip dispatch differs from stock at scale384'
    report['lvgl_version'] = '.'.join(map(str, values))
    report['scope'] = 'Actual LVGL headless partial-buffer CUSTOM_DRAW decoder lifecycle; fill descriptors only. No bounded whale transform, reusable strip, target CPU or heap claim.'
    files = [*sources, *sorted((vendor / 'src').rglob('*.h')), vendor / 'lvgl.h', vendor / 'lv_version.h']
    digest = hashlib.sha256()
    for source in files:
        digest.update(str(source.relative_to(vendor)).encode() + b'\0' + source.read_bytes())
    report['vendor_tree_sha256'] = digest.hexdigest()
    report['vendor_c_sources'] = len(sources)
    report['harness_sha256'] = hashlib.sha256(harness.read_bytes()).hexdigest()
    report['runner_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    report['config_sha256'] = hashlib.sha256(config.read_bytes()).hexdigest()
    (output / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()

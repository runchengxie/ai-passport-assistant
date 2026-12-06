"""The optional binary executes real LVGL; ordinary suite checks artifact safety."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('custom_draw_probe', ROOT / 'tools/lvgl_custom_draw_probe.py')
PROBE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PROBE)


def test_existing_artifacts_are_never_overwritten(tmp_path, monkeypatch):
    marker = tmp_path / 'report.json'
    marker.write_text('retained report')
    monkeypatch.setattr('sys.argv', ['probe', '--lvgl', str(tmp_path / 'absent'), '--output-dir', str(tmp_path)])
    with pytest.raises(FileExistsError):
        PROBE.main()
    assert marker.read_text() == 'retained report'


def test_actual_lvgl_decoder_lifecycle_and_pixels():
    binary = os.environ.get('LVGL_CUSTOM_DRAW_PROBE_BINARY')
    if not binary:
        pytest.skip('set LVGL_CUSTOM_DRAW_PROBE_BINARY to the built actual-LVGL experiment')
    result = subprocess.run([binary], check=True, capture_output=True, text=True)
    report = json.loads(result.stdout)
    assert report['opens'] > report['draws'] > 0
    assert report['draws'] <= report['closes'] <= report['opens']
    assert report['scaled_custom_vs_stock_mismatches'] == 80
    assert report['prepared_extent_mismatches'] == 0
    assert report['flushes'] > 0

import importlib.util
from pathlib import Path


def test_actual_input_scratch_reuse_and_lifecycle():
    path = Path(__file__).resolve().parents[1] / 'tools/audio_input_reuse_probe.py'
    spec = importlib.util.spec_from_file_location('audio_reuse_probe', path)
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
    results = probe.run_probe()['results']
    # One allocation per active interval; cancellation/error must overwrite old PCM.
    assert results[0]['allocations'] == 100
    assert results[4]['allocations'] == 100
    assert results[5]['allocations'] == 100
    assert results[6]['allocations'] == 100
    assert results[0]['fed'] == 10000
    assert results[5]['fed'] == 8889
    assert results[6]['fed'] == 8571
    # Move-consuming engine and queue retain original ownership semantics.
    assert results[1]['allocations'] == 10000
    assert results[3]['allocations'] == 10000
    assert results[2]['fed'] == 10000
    assert results[7]['allocations'] == 100
    assert results[7]['wake_feeds'] == 10000
    assert results[7]['fed'] == 0
    assert results[8]['allocations'] == 10000
    assert results[9]['allocations'] == 100
    for result in results:
        assert result['live_after_stop'] == 0
        assert result['idle_pcm_bytes'] == 0


def test_legacy_input_allocation_unchanged():
    path = Path(__file__).resolve().parents[1] / 'tools/audio_input_reuse_probe.py'
    spec = importlib.util.spec_from_file_location('audio_reuse_probe_legacy', path)
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
    results = probe.run_probe(standalone=False)['results']
    assert results[0]['allocations'] == 10000
    assert results[0]['fed'] == 10000
    assert all(result['live_after_stop'] == 0 for result in results)


def test_probe_refuses_existing_output_before_compiling(tmp_path, monkeypatch):
    import pytest

    path = Path(__file__).resolve().parents[1] / 'tools/audio_input_reuse_probe.py'
    spec = importlib.util.spec_from_file_location('audio_reuse_probe_output', path)
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
    report = tmp_path / 'retained.json'
    report.write_text('retained report')
    source_before = path.read_bytes()

    def unexpected_compile(*args, **kwargs):
        raise AssertionError('must reject existing output before compiling')

    monkeypatch.setattr(probe.subprocess, 'run', unexpected_compile)
    for target in (report, path):
        before = target.read_bytes()
        with pytest.raises(FileExistsError, match='Refusing to replace'):
            probe.run_probe(output=target)
        assert target.read_bytes() == before
    assert path.read_bytes() == source_before

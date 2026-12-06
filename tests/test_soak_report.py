import importlib.util
from pathlib import Path
import pytest

spec = importlib.util.spec_from_file_location('soak', Path(__file__).parents[1]/'tools/analyze_soak.py')
soak = importlib.util.module_from_spec(spec)
spec.loader.exec_module(soak)

def heap(t, value=1000):
    return f'I ({t}) PassportPerf: heap_internal={value} heap_min=500 heap_largest=600\n'

def test_gaps_and_ambiguous_reset_wrap():
    result = soak.analyze([heap(1000),heap(6000),heap(21000),heap(10),heap(5010),heap(4294967290),heap(4)])
    assert len(result['epochs']) == 3
    assert result['ambiguous_boundaries'] == 2
    assert result['epochs'][0]['gap_count'] == 1
    assert result['epochs'][0]['missing_expected_samples'] == 2
    assert result['epochs'][0]['covered_interval_ms'] == 10000

def test_private_unknown_malformed_and_bounds():
    result = soak.analyze(['secret private text\n','I (1) PassportPerf: task=private cpu_pct=3 stack_min_bytes=42\n',heap(1,4294967296),heap(2)+'truncated',heap(4)])
    assert 'private' not in str(result)
    assert 'secret' not in str(result)
    assert result['malformed_records'] == 3
    assert result['accepted_perf_records'] == 1

def test_empty_and_single():
    assert soak.analyze([])['epochs'] == []
    assert soak.analyze([heap(10)])['epochs'][0]['observed_span_ms'] == 0

def test_artifact_overwrite_protected(tmp_path):
    out = tmp_path/'report'
    out.mkdir()
    with pytest.raises(FileExistsError):
        soak.write_report([], out)

def test_strict_prefixes_and_truncation():
    result=soak.analyze(['private '+heap(1), heap(10).split(' heap_min')[0],
                         'I (4294967296) PassportPerf: heap_internal=1000 heap_min=500 heap_largest=600\n',
                         'I (20) PassportPerf: state_start=3 state_end=3 cpu_pct=101 idle_pct=0\n',
                         'I (21) PassportPerf: task=main cpu_pct=1 stack_min_bytes=4294967296\n'])
    assert result['accepted_perf_records']==0
    assert result['malformed_records']==5
    assert result['epochs']==[]

def test_jitter_is_bounded_coverage_and_fault_counts_only():
    result=soak.analyze([heap(100),heap(5170),heap(10200),
        'E (10201) PassportFault: reason=remote_alert boot=1 link=2 rid=3 phase=4\n',
        'E (10202) PassportFault: reason=remote_alert boot=1 link=2 rid=3 phase=999\n'])
    assert result['epochs'][0]['covered_interval_ms']==10000
    assert result['epochs'][0]['gap_count']==0
    assert result['fault_counts']['remote_alert']==1
    assert result['malformed_records']==1

def test_written_manifest_and_separate_source_epochs(tmp_path):
    a,b=tmp_path/'a.log',tmp_path/'b.log'
    a.write_text(heap(5000))
    b.write_text(heap(10000))
    report=soak.write_report([a,b],tmp_path/'out')
    assert len(report['reports'])==2
    assert all(r['epochs'][0]['observed_span_ms']==0 for r in report['reports'])
    import hashlib
    assert report['sources'][0]['sha256']==hashlib.sha256(a.read_bytes()).hexdigest()
    assert (tmp_path/'out/source-manifest.json').exists()

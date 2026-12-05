from test_performance_report import tool


def test_playback_cumulative_and_codec():
    report = tool('analyze_performance').analyze([
        'I (1) PassportAudio: event=write_return playback_id=7 frames=64 samples=32000 max_write_us=9 max_gap_us=11',
        'I (2) PassportAudio: event=write_return playback_id=7 frames=128 samples=64000 max_write_us=10 max_gap_us=12',
        'W (3) PassportAudio: event=decode_full decode_depth=40 limit=40 playback_depth=2 encode_inflight=0 decode_inflight=1 output_inflight=1',
        'I (4) PassportCodec: action=release heap_before=100 heap_after=200 largest_before=50 largest_after=120',
        'W (5) PassportFault: reason=decode_rejected boot=1 link=2 rid=3 phase=4',
    ])
    assert report['playback']['max_frames_observed'] == 128
    assert report['playback']['max_samples_observed'] == 64000
    assert report['playback']['max_write_us'] == 10
    assert report['playback']['max_gap_us'] == 12
    assert report['playback']['decode_full_log_observations'] == 1
    assert 'rate-limited' in report['playback']['decode_full_evidence']
    assert report['codec']['release']['heap_delta']['max'] == 100
    assert report['fault_counts']['decode_rejected'] == 1


def test_reserved_invalid_records_never_copy_text():
    records = [
        'PassportAudio: event=write_return playback_id=1 frames=2 samples=3 max_write_us=4 max_gap_us=5 private',
        'PassportAudio: event=private frames=2',
        'PassportFault: reason=private boot=1 link=2 rid=3 phase=4',
        'PassportCodec: action=private heap_before=1 heap_after=2 largest_before=3 largest_after=4',
        'PassportAudio: event=write_return playback_id=1 frames=2 samples=3 max_write_us=4',
        'PassportCodec: action=release heap_before=99999999999999999999 heap_after=2 largest_before=3 largest_after=4',
        'PassportAudio: event=decode_full decode_depth=40 limit=40 playback_depth=2 encode_inflight=2 decode_inflight=1 output_inflight=1',
        'PassportFault: reason=work_overflow boot=1 link=18446744073709551616 rid=3 phase=4',
    ]
    report = tool('analyze_performance').analyze(records)
    assert report['malformed_records'] == len(records)
    assert 'private' not in str(report)


def test_numeric_bounds_and_fixed_fault_catalog():
    m = tool('analyze_performance')
    rows = ['PassportFault: reason='+reason+' boot=1 link=2 rid=3 phase=4'
            for reason in m.FAULT_REASONS]
    rows += ['PassportAudio: event=write_return playback_id=1 frames=2 samples=3 max_write_us=4 max_gap_us='+str(2**63),
             'PassportAudio: '+('x'*17000)]
    report = m.analyze(rows)
    assert all(count == 1 for count in report['fault_counts'].values())
    assert report['malformed_records'] == 2
    assert report['playback']['max_frames_observed'] is None

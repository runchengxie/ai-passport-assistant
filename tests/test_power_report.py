import io
import pytest
from test_performance_report import tool


def test_power_integrates_irregular_samples_without_runtime_claim():
    m=tool('analyze_power')
    r=m.analyze(io.StringIO('elapsed_s,current_ma,voltage_v\n0,100,5\n1,200,5\n3,100,5\n'))
    assert r['duration_s']==3 and r['samples']==3
    assert r['mean_current_ma']==150
    assert r['mean_power_mw']==750
    assert r['charge_mah']==pytest.approx(0.125)
    assert r['energy_mwh']==pytest.approx(0.625)
    assert 'runtime' not in r


@pytest.mark.parametrize('rows', [
    '0,10,5\n0,20,5\n', '2,10,5\n1,20,5\n', '0,nan,5\n1,20,5\n',
    '0,-10,5\n1,20,5\n', '0,10,inf\n1,20,5\n', '0,10,5\n',
    '0,10,5\n1,20,5,extra\n', '0,10,5\n1,20,0\n'])
def test_power_rejects_invalid_or_insufficient_samples(rows):
    with pytest.raises(ValueError):
        tool('analyze_power').analyze(io.StringIO('elapsed_s,current_ma,voltage_v\n'+rows))


def test_power_cli_preserves_existing_output(tmp_path,monkeypatch):
    m=tool('analyze_power');src=tmp_path/'meter.csv';src.write_text('elapsed_s,current_ma,voltage_v\n0,10,5\n1,20,5\n')
    import sys
    monkeypatch.setattr(sys,'argv',['power',str(src),'--output',str(src),'--supply','usb','--wake','on','--brightness','75'])
    with pytest.raises(FileExistsError):m.main()
    assert src.read_text().startswith('elapsed_s')

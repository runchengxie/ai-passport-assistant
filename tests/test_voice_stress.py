import pytest
from test_performance_report import tool


async def test_stress_reconnects_and_measures_isolation_and_cleanup():
    report = await tool('voice_stress').run(25)
    assert (report['completed'], report['cancelled']) == (17, 8)
    assert report['connections'] == 2 and report['reconnections'] == 1
    assert report['history_scope'] == 'connection; cleared on reconnect'
    assert report['history_checks'] == 25
    assert report['capture_isolation_checks'] == 25
    assert report['stale_audio_injected'] == 24
    assert report['stale_controls_injected'] == 24
    assert report['late_provider_audio_attempts'] == 8
    assert report['provider_finalized'] == 25
    assert report['history_reset_checks'] == 2
    assert report['codec_exercised'] is False


@pytest.mark.parametrize('cycles', [0, 1001, True, 1.5, '10'])
async def test_stress_rejects_invalid_bounds(cycles):
    with pytest.raises(ValueError):
        await tool('voice_stress').run(cycles)


async def test_stress_never_loads_configuration_or_codec(monkeypatch):
    from passport_assistant.config import Config
    from passport_assistant.audio import OpusCodec

    def forbidden(*args, **kwargs):
        raise AssertionError('Stress must not load configuration or real codec')

    monkeypatch.setattr(Config, 'load', forbidden)
    monkeypatch.setattr(OpusCodec, '__init__', forbidden)
    monkeypatch.setenv('OPENAI_API_KEY', 'must-not-be-used')
    report = await tool('voice_stress').run(1)
    assert report['completed'] == 1
    assert report['reconnections'] == 0
    assert not report['codec_exercised']

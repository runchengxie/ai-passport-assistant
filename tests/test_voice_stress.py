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


async def test_actual_host_codec_covers_capture_reply_cancel_and_reconnect(monkeypatch):
    from passport_assistant.config import Config
    monkeypatch.setattr(Config, 'load', lambda *args: pytest.fail('No private config'))
    report = await tool('voice_stress').run(25, with_codec=True)
    assert report['completed'] == 17 and report['cancelled'] == 8
    assert report['reconnections'] == 1
    assert report['codec_exercised'] is True
    assert report['codec_release_verified'] is True
    assert report['codec_capture_decodes'] == 25
    assert report['codec_reply_decodes'] == 17
    assert report['codec_scope'] == 'host libopus; synthetic PCM; no device or acoustic acceptance'


async def test_actual_codec_is_closed_if_server_start_fails(monkeypatch):
    from contextlib import asynccontextmanager
    from passport_assistant.audio import OpusCodec
    observed = []
    close = OpusCodec.close
    def tracked_close(self):
        close(self)
        observed.append((self.encoder, self.decoder))
    @asynccontextmanager
    async def failure(*args):
        raise RuntimeError('controlled server failure')
        yield
    mod = tool('voice_stress')
    monkeypatch.setattr(OpusCodec, 'close', tracked_close)
    monkeypatch.setattr(mod, 'serve', failure)
    with pytest.raises(RuntimeError, match='controlled server failure'):
        await mod.run(1, with_codec=True)
    assert observed == [(None, None)]


@pytest.mark.parametrize('setting', [1, 'yes', None])
async def test_codec_mode_requires_explicit_boolean(setting):
    with pytest.raises(ValueError):
        await tool('voice_stress').run(1, with_codec=setting)


async def test_repeated_codec_batches_release_every_instance():
    report = await tool('voice_stress').run_batches(3, 2, with_codec=True)
    assert report['cycles'] == 6
    assert report['completed'] == 4 and report['cancelled'] == 2
    assert report['batches'] == 2 and report['codec_batches_released'] == 2
    assert report['codec_capture_decodes'] == 6 and report['codec_reply_decodes'] == 4
    assert report['connections'] == 2
    assert report['between_batch_reconnections'] == 1
    assert len(report['batch_elapsed_s']) == 2


@pytest.mark.parametrize('batches', [0, 101, True, 1.5])
async def test_batch_count_is_bounded_before_start(batches):
    with pytest.raises(ValueError):
        await tool('voice_stress').run_batches(1, batches, with_codec=True)

import math, struct
import pytest
from passport_assistant.audio import OpusCodec


def test_real_opus_roundtrip_has_expected_duration_and_nonzero_signal():
    pcm = struct.pack(
        "<960h",
        *[int(6000 * math.sin(i * 2 * math.pi * 440 / 16000)) for i in range(960)],
    )
    with OpusCodec() as codec:
        packet = codec.encode(pcm)
        decoded = codec.decode(packet)
        assert 0 < len(packet) <= 1275 and len(decoded) == 1920
        assert max(abs(v) for v in struct.unpack("<960h", decoded)) > 1000


def test_bad_opus_and_unaligned_pcm_rejected():
    with OpusCodec() as codec:
        with pytest.raises(ValueError):
            codec.encode(b"12")
        with pytest.raises(ValueError):
            codec.decode(b"")

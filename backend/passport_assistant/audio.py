"""Bounded raw Opus/PCM conversion; no Ogg container crosses the wire."""

import ctypes as C
from ctypes.util import find_library


class OpusCodec:
    def __init__(self):
        self.lib = C.CDLL(find_library("opus") or "libopus.so.0")
        l = self.lib
        l.opus_encoder_create.argtypes = [C.c_int, C.c_int, C.c_int, C.POINTER(C.c_int)]
        l.opus_encoder_create.restype = C.c_void_p
        l.opus_decoder_create.argtypes = [C.c_int, C.c_int, C.POINTER(C.c_int)]
        l.opus_decoder_create.restype = C.c_void_p
        l.opus_encode.argtypes = [
            C.c_void_p,
            C.POINTER(C.c_int16),
            C.c_int,
            C.POINTER(C.c_ubyte),
            C.c_int32,
        ]
        l.opus_encode.restype = C.c_int32
        l.opus_decode.argtypes = [
            C.c_void_p,
            C.POINTER(C.c_ubyte),
            C.c_int32,
            C.POINTER(C.c_int16),
            C.c_int,
            C.c_int,
        ]
        l.opus_decode.restype = C.c_int
        l.opus_encoder_destroy.argtypes = [C.c_void_p]
        l.opus_decoder_destroy.argtypes = [C.c_void_p]
        err = C.c_int()
        self.encoder = l.opus_encoder_create(16000, 1, 2048, C.byref(err))
        if err.value or not self.encoder:
            raise ValueError("Opus encoder unavailable")
        self.decoder = l.opus_decoder_create(16000, 1, C.byref(err))
        if err.value or not self.decoder:
            l.opus_encoder_destroy(self.encoder)
            self.encoder = None
            raise ValueError("Opus decoder unavailable")

    def encode(self, pcm):
        if len(pcm) != 1920:
            raise ValueError("Expected 60 ms mono PCM16 at 16 kHz")
        samples = (C.c_int16 * 960).from_buffer_copy(pcm)
        out = (C.c_ubyte * 1275)()
        n = self.lib.opus_encode(self.encoder, samples, 960, out, 1275)
        if n < 0:
            raise ValueError("Opus encoding failed")
        return bytes(out[:n])

    def decode(self, packet):
        if not 0 < len(packet) <= 1275:
            raise ValueError("Invalid Opus packet size")
        raw = (C.c_ubyte * len(packet)).from_buffer_copy(packet)
        out = (C.c_int16 * 1920)()
        n = self.lib.opus_decode(self.decoder, raw, len(packet), out, 1920, 0)
        if n != 960:
            raise ValueError("Expected a 60 ms Opus packet")
        return C.string_at(out, n * 2)

    def close(self):
        if self.encoder:
            self.lib.opus_encoder_destroy(self.encoder)
            self.encoder = None
        if self.decoder:
            self.lib.opus_decoder_destroy(self.decoder)
            self.decoder = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

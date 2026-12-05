"""Off-by-default energy endpoint experiment. No neural speech classification."""
from array import array
from dataclasses import dataclass
import sys


@dataclass(frozen=True)
class EndpointConfig:
    threshold: int = 450
    min_speech_ms: int = 300
    silence_ms: int = 900
    no_speech_ms: int = 8000

    def __post_init__(self):
        for value, lower, upper in ((self.threshold,1,32767), (self.min_speech_ms,60,3000),
                                    (self.silence_ms,120,5000), (self.no_speech_ms,1000,60000)):
            if type(value) is not int or not lower <= value <= upper:
                raise ValueError('Invalid endpoint configuration')
        if self.min_speech_ms >= self.no_speech_ms:
            raise ValueError('Speech minimum must precede no-speech limit')


class EnergyEndpoint:
    def __init__(self, config):
        self.config = config
        self.has_speech = False
        self.voiced_ms = self.silence_ms = self.elapsed_ms = 0

    def feed(self, pcm):
        if len(pcm) != 1920:
            raise ValueError('Expected one 60 ms PCM16 mono frame')
        samples = array('h', pcm)
        if sys.byteorder != 'little':
            samples.byteswap()
        voiced = sum(x*x for x in samples) >= len(samples) * self.config.threshold**2
        self.elapsed_ms += 60
        if voiced:
            self.voiced_ms += 60
            self.silence_ms = 0
            if self.voiced_ms >= self.config.min_speech_ms:
                self.has_speech = True
        else:
            self.voiced_ms = 0
            if self.has_speech:
                self.silence_ms += 60
        if self.has_speech and self.silence_ms >= self.config.silence_ms:
            return 'submit'
        if not self.has_speech and self.elapsed_ms >= self.config.no_speech_ms:
            return 'no_speech'
        return None

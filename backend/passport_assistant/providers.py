"""Offline provider and explicit, private live-provider configuration."""

from dataclasses import dataclass, field
from pathlib import Path
import tomllib


@dataclass(frozen=True)
class OpenAIConfig:
    api_key: str = field(repr=False)
    llm_model: str
    base_url: str = "https://api.openai.com/v1"
    asr_model: str = "gpt-transcribe"
    speech_model: str = ""
    voice: str = "marin"


def load_openai_config(path: Path, *, allow_live: bool):
    if not allow_live:
        raise ValueError("Live provider calls are not enabled")
    with path.open("rb") as f:
        data = tomllib.load(f)["openai"]
    config = OpenAIConfig(**data)
    if not config.api_key.strip() or not config.llm_model.strip():
        raise ValueError("API key and text model are required")
    if not config.base_url.startswith("https://"):
        raise ValueError("Provider endpoint must use HTTPS")
    return config


class MockProvider:
    """Explicit offline playback test. Does not recognize speech or query an AI."""

    def __init__(self, audio_file: Path | None = None):
        self.audio_file = audio_file

    async def transcribe(self, pcm, rate):
        if rate != 16000 or not pcm:
            raise ValueError("Invalid recording")
        return "[Offline test recording]"

    async def answer(self, messages):
        turn = sum(m["role"] == "user" for m in messages)
        yield f"Offline audio test {turn}. Your microphone stream reached the computer. This is a prerecorded reply, not an AI answer."

    async def synthesize(self, text, rate):
        if rate != 16000:
            raise ValueError("Unsupported rate")
        if self.audio_file:
            with self.audio_file.open("rb") as f:
                while chunk := f.read(1920):
                    yield chunk
        else:
            # Deterministic silence for protocol tests. CLI requires a speech fixture.
            yield bytes(1920)

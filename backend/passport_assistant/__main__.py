import argparse, asyncio
from pathlib import Path
from .config import Config
from .providers import MockProvider
from .pipeline import Pipeline
from .server import serve


async def main():
    p = argparse.ArgumentParser(description="AI Passport offline voice bring-up")
    p.add_argument("--config", required=True, type=Path)
    p.add_argument(
        "--audio",
        required=True,
        type=Path,
        help="Prerecorded mono PCM16 speech at 16 kHz",
    )
    args = p.parse_args()
    if not args.audio.is_file():
        p.error("Speech fixture does not exist")
    async with serve(Config.load(args.config), Pipeline(MockProvider(args.audio))):
        print(
            "Offline voice backend ready. Replies are prerecorded; no model API is called.",
            flush=True,
        )
        await asyncio.Future()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass

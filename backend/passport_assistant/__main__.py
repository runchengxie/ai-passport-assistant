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
    p.add_argument("--openai-once", type=Path, metavar="PROVIDERS_TOML",
                   help="Explicitly allow one bounded paid Realtime turn, then offline")
    p.add_argument("--attempt-file", type=Path,
                   help="Persistent private single-use receipt; never delete to retry")
    args = p.parse_args()
    if bool(args.openai_once) != bool(args.attempt_file):
        p.error("--openai-once and --attempt-file must be provided together")
    if not args.audio.is_file():
        p.error("Speech fixture does not exist")
    pipeline = Pipeline(MockProvider(args.audio))
    if args.openai_once:
        from .realtime import OneShotPipeline, RealtimeClient, RealtimeConfig
        pipeline = OneShotPipeline(
            RealtimeClient(RealtimeConfig.load(args.openai_once)), pipeline, args.attempt_file
        )
    async with serve(Config.load(args.config), pipeline):
        print(
            ("One-shot OpenAI test armed (maximum 5 seconds input); later turns are offline."
             if args.openai_once and not args.attempt_file.exists()
             else "Offline voice backend ready. Replies are prerecorded; no model API is called."),
            flush=True,
        )
        await asyncio.Future()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass

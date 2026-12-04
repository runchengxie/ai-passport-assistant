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
    live = p.add_mutually_exclusive_group()
    live.add_argument("--openai-live", type=Path, metavar="PROVIDERS_TOML",
                      help="Explicitly enable repeated bounded paid voice turns")
    live.add_argument("--openai-once", type=Path, metavar="PROVIDERS_TOML",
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
    if args.openai_live:
        from .realtime import LivePipeline, RealtimeClient, RealtimeConfig
        pipeline = LivePipeline(RealtimeClient(RealtimeConfig.load(args.openai_live)))
    async with serve(Config.load(args.config), pipeline):
        if args.openai_live:
            message = "OpenAI live voice ready; each button-submitted question is a bounded paid turn."
        elif args.openai_once and not args.attempt_file.exists():
            message = "One-shot OpenAI test armed (maximum 5 seconds input); later turns are offline."
        else:
            message = "Offline voice backend ready. Replies are prerecorded; no model API is called."
        print(message, flush=True)
        await asyncio.Future()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass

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
    p.add_argument("--web-search", action="store_true",
                   help="Enable one read-only web lookup when a live voice question needs it")
    p.add_argument("--search-report", type=Path,
                   help="Private HTML file for clickable source links from the latest successful search")
    p.add_argument("--gpt-live-voice-selection", type=Path,
                   help="Use a private selected GPT-Live voice to speak text-only Realtime answers")
    p.add_argument('--companion-directory', type=Path,
                   help='Enable paid transcription, short dialogue context and explicit private records')
    args = p.parse_args()
    if args.companion_directory and not args.gpt_live_voice_selection:
        p.error('--companion-directory requires --gpt-live-voice-selection')
    if args.gpt_live_voice_selection and not args.openai_live:
        p.error("--gpt-live-voice-selection requires --openai-live")
    if args.web_search and (not args.openai_live or not args.search_report):
        p.error("--web-search requires --openai-live and --search-report")
    if args.search_report and not args.web_search:
        p.error("--search-report requires --web-search")
    if args.search_report and not args.search_report.parent.is_dir():
        p.error("Source report directory must already exist")
    if args.search_report:
        inputs = (args.config, args.audio, args.openai_live, args.openai_once, args.attempt_file,
                  args.gpt_live_voice_selection)
        for input_path in inputs:
            if input_path and (args.search_report.resolve() == input_path.resolve()
                or (args.search_report.exists() and input_path.exists()
                    and args.search_report.samefile(input_path))):
                p.error("Source report must not replace a startup input")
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
        config = RealtimeConfig.load(args.openai_live)
        search = None
        if args.web_search:
            from .search import SearchClient
            search = SearchClient(config.api_key, report=args.search_report)
        speaker = None
        if args.gpt_live_voice_selection:
            from .live_voice import LiveVoiceClient, LiveVoiceSelection
            selected = LiveVoiceSelection.load(args.gpt_live_voice_selection)
            if args.search_report and (args.search_report.resolve() == selected.metadata_path
                or (args.search_report.exists() and args.search_report.samefile(selected.metadata_path))):
                p.error("Source report must not replace voice metadata")
            speaker = LiveVoiceClient(config.api_key, selected)
        pipeline = LivePipeline(RealtimeClient(config, search=search), speaker=speaker)
    server_config = Config.load(args.config)
    if args.search_report:
        for name in (server_config.tls_cert, server_config.tls_key):
            if name:
                tls_path = Path(name)
                if (args.search_report.resolve() == tls_path.resolve()
                    or (args.search_report.exists() and tls_path.exists()
                        and args.search_report.samefile(tls_path))):
                    p.error("Source report must not replace a TLS input")
    if args.companion_directory:
        from .companion import CompanionPipeline, NoteStore, Transcriber
        database = args.companion_directory / 'companion.sqlite3'
        inputs = [args.config, args.audio, args.openai_live, args.gpt_live_voice_selection,
                  selected.metadata_path, args.search_report]
        inputs += [Path(v) for v in (server_config.tls_cert, server_config.tls_key) if v]
        for input_path in inputs:
            if input_path and (database.resolve() == input_path.resolve()
                or (database.exists() and input_path.exists() and database.samefile(input_path))):
                p.error('Companion database must not replace a startup input or report')
        pipeline = CompanionPipeline(RealtimeClient(config, search=search), speaker,
                                     Transcriber(config.api_key), NoteStore(args.companion_directory))
    async with serve(server_config, pipeline):
        if args.openai_live:
            message = "OpenAI live voice ready; each button-submitted question is a bounded paid turn."
        elif args.openai_once and not args.attempt_file.exists():
            message = "One-shot OpenAI test armed (maximum 5 seconds input); later turns are offline."
        else:
            message = "Offline voice backend ready. Replies are prerecorded; no model API is called."
        if args.web_search:
            message += " On-demand web search enabled; source links are available in the private HTML report."
        if args.gpt_live_voice_selection:
            message += " GPT-Live selected-voice speech layer enabled; reasoning remains Realtime."
        if args.companion_directory:
            message += ' Companion text context and explicit local records enabled.'
        print(message, flush=True)
        await asyncio.Future()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass

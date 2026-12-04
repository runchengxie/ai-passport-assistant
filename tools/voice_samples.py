"""Generate a small, explicitly paid set of fixed-text voice auditions."""
import argparse
import asyncio
from dataclasses import replace
import json
import os
from pathlib import Path
import wave

from passport_assistant.realtime import RealtimeClient, RealtimeConfig
from passport_assistant.voices import valid_voice

PHRASE = '你好，我是你的鲸鱼助手。今天也一起探索新鲜事吧。'


async def generate(args):
    config = RealtimeConfig.load(args.config)
    args.output.mkdir(parents=True, exist_ok=True, mode=0o700)
    results = []
    for voice in args.voices:
        target = args.output / (voice + '.wav')
        if target.exists():
            raise ValueError('Refusing to overwrite an existing audition')
        audio, _, usage = await RealtimeClient(replace(config, voice=voice, voice_style=args.style)).run_text(
            '请只原样朗读下面这句话，不添加其他内容：' + PHRASE
        )
        fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, 'wb') as stream:
            with wave.open(stream, 'wb') as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(24000)
                wav.writeframes(audio)
        results.append({'voice': voice, 'seconds': len(audio) / 48000, 'usage': usage})
        print(json.dumps(results[-1]), flush=True)
    (args.output / 'samples.json').write_text(json.dumps({'phrase': PHRASE, 'style': args.style, 'samples': results}, ensure_ascii=False, indent=2))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--voices', nargs='+', default=['marin', 'coral', 'shimmer'])
    p.add_argument('--style', choices=['natural', 'bright', 'soft'], default='natural')
    p.add_argument('--allow-paid', action='store_true')
    args = p.parse_args()
    if not args.allow_paid:
        p.error('Paid API generation requires --allow-paid')
    if len(args.voices) > 3 or len(set(args.voices)) != len(args.voices) or not all(valid_voice(v) for v in args.voices):
        p.error('Select at most three distinct supported voices')
    asyncio.run(generate(args))


if __name__ == '__main__':
    main()

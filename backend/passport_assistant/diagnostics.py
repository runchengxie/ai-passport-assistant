"""Numeric, content-free monotonic stage records; no cross-clock subtraction."""
import time

EVENTS = frozenset(('request_start','capture_first_packet','submit_received','provider_started',
                   'stt_sent','tts_started','audio_first_sent','reply_done','cancel_received',
                   'cancel_done','endpoint_submit','no_speech','failure',
                   'asr_start','asr_done','llm_start','llm_done','synthesis_start','synthesis_done'))


class StageTrace:
    def __init__(self, boot, link, emit=None):
        if type(boot) is not int or not 0 <= boot <= 0xFFFFFFFF or type(link) is not int or link < 1:
            raise ValueError('Trace identifiers must be numeric')
        self.boot, self.link = boot, link
        self.emit = emit or (lambda line: print(line, flush=True))

    def mark(self, request_id, event):
        if event not in EVENTS or type(request_id) is not int or not 0 <= request_id <= 0xFFFFFFFF:
            return
        self.emit(f'PassportBackend boot={self.boot} link={self.link} rid={request_id} '
                  f'event={event} t_us={time.monotonic_ns()//1000}')


def mark_stage(session, event):
    mark = getattr(session, 'mark_stage', None)
    if mark:
        mark(event)

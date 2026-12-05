"""Extract numeric diagnostics only; never copy arbitrary log content into reports."""
import argparse
import csv
import json
import math
import re
from collections import defaultdict
from pathlib import Path

TASKS = frozenset(('main','IDLE','IDLE0','audio_input','audio_output','opus_codec',
                   'passport_perf','passport_connect','esp_timer','Tmr Svc','wifi','tiT','sys_evt',
                   'lvgl','lvgl_task','button','ipc0','network','websocket'))

TRACE = re.compile(r'^(?:I \(\d{1,20}\) )?Passport(Trace|Backend)\b[): ]*\s*boot=(\d{1,20}) link=(\d{1,20}) rid=(\d{1,20}) event=([a-z_]+) t_us=(\d{1,20})\s*$')
PAIRS = {
    'Trace': {'wake_to_capture_ms': ('wake_detected', 'record_start'),
              'capture_ms': ('record_start', 'record_stop'),
              'reply_wait_ms': ('upload_done', 'reply_start'),
              'cancel_ms': ('cancel_sent', 'cancel_done'),
              'first_driver_write_ms': ('upload_done', 'audio_write'),
              'turn_ms': ('request_start', 'reply_done')},
    'Backend': {'provider_ms': ('provider_started', 'reply_done'),
                'asr_ms': ('asr_start', 'asr_done'), 'llm_ms': ('llm_start', 'llm_done'),
                'synthesis_ms': ('synthesis_start', 'synthesis_done'),
                'first_audio_ms': ('submit_received', 'audio_first_sent'),
                'cancel_ms': ('cancel_received', 'cancel_done')}}
EVENTS = {d: {e for pair in pairs.values() for e in pair} for d, pairs in PAIRS.items()}
EVENTS['Trace'].add('audio_received')
EVENTS['Backend'].update(('request_start', 'capture_first_packet', 'stt_sent', 'tts_started',
                           'endpoint_submit', 'no_speech', 'failure'))


def summary(values):
    values = sorted(values)
    return {'count': len(values), 'min': values[0] if values else None,
            'max': values[-1] if values else None,
            'median': (values[(len(values)-1)//2] + values[len(values)//2])/2 if values else None,
            'p95': values[math.ceil(len(values)*.95)-1] if values else None}


def analyze(lines):
    turns, metrics, stacks = defaultdict(dict), defaultdict(list), defaultdict(list)
    ignored = malformed = mixed = duplicates = 0
    for line in lines:
        if len(line) > 16384:
            ignored += 1
            continue
        line = re.sub(r'\x1b\[[0-9;]*m', '', line).rstrip('\r\n')
        match = TRACE.fullmatch(line)
        if match:
            domain, boot, link, rid, event, timestamp = match.groups()
            if event not in EVENTS[domain] or max(int(boot), int(rid)) > 0xFFFFFFFF:
                malformed += 1
                continue
            key = (domain, int(boot), int(link), int(rid))
            if event in turns[key]:
                duplicates += 1
            else:
                turns[key][event] = int(timestamp)
            continue
        if not re.match(r'^(?:[IWE] \(\d{1,20}\) )?PassportPerf[: ]+', line):
            ignored += 1
            continue
        task = re.search(r'\btask=([A-Za-z0-9_.-]{1,32}) cpu_pct=(\d{1,20}) stack_min_bytes=(\d{1,20})\s*$', line)
        cpu = re.search(r'\bstate_start=(\d{1,20}) state_end=(\d{1,20}) cpu_pct=(\d{1,20}) idle_pct=(\d{1,20})\s*$', line)
        heap = re.search(r'\bheap_internal=(\d{1,20}) heap_min=(\d{1,20}) heap_largest=(\d{1,20})\s*$', line)
        if task and task[1] in TASKS and int(task[2]) <= 100:
            stacks[task[1]].append(int(task[3]))
        elif cpu and int(cpu[3]) <= 100 and int(cpu[4]) <= 100 and int(cpu[3])+int(cpu[4]) == 100:
            if cpu[1] != cpu[2]:
                mixed += 1
            else:
                metrics['cpu_pct_state_'+cpu[1]].append(int(cpu[3]))
        elif heap:
            for name, value in zip(('heap_internal', 'heap_min', 'heap_largest'), heap.groups()):
                metrics[name].append(int(value))
        else:
            malformed += 1
    latency, coverage = defaultdict(list), {}
    for domain, pairs in PAIRS.items():
        samples = [events for key, events in turns.items() if key[0] == domain]
        for label, (start, end) in pairs.items():
            name = domain+'.'+label
            for events in samples:
                if start in events and end in events:
                    if events[end] >= events[start]:
                        latency[name].append((events[end]-events[start])/1000)
                    else:
                        malformed += 1
            coverage[name] = {'complete': len(latency[name]), 'observed_turns': len(samples)}
    outcomes = {}
    for domain in PAIRS:
        observations = [events for key, events in turns.items() if key[0] == domain]
        outcomes[domain] = {event:sum(event in events for events in observations)
                            for event in ('reply_done','cancel_done','no_speech','failure')}
    return {'outcomes': outcomes, 'schema': 1, 'evidence': 'log observations; no hardware acceptance inferred',
            'clock_rule': 'device and backend monotonic clocks are analyzed separately',
            'metrics': {k: summary(v) for k,v in sorted(metrics.items())},
            'task_stack_min_bytes': {k:min(v) for k,v in sorted(stacks.items())},
            'latency': {k: summary(v) for k,v in sorted(latency.items())}, 'coverage': coverage,
            'turns': len(turns), 'ignored_lines': ignored, 'malformed_records': malformed,
            'duplicate_events': duplicates, 'mixed_state_intervals_excluded': mixed}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('logs', type=Path, nargs='+')
    parser.add_argument('--json', type=Path, required=True)
    parser.add_argument('--csv', type=Path)
    args=parser.parse_args()
    def lines():
        for path in args.logs:
            with path.open(errors='replace') as stream:
                # readline bounds memory even for corrupted, very long input lines.
                while chunk := stream.readline(16385):
                    if len(chunk) == 16385 and not chunk.endswith('\n'):
                        while tail := stream.readline(16385):
                            if tail.endswith('\n'): break
                        yield 'x'*16385
                    else: yield chunk
    report=analyze(lines())
    with args.json.open('x') as stream:
        stream.write(json.dumps(report, indent=2)+'\n')
    if args.csv:
        with args.csv.open('x', newline='') as stream:
            writer=csv.writer(stream);writer.writerow(('domain','metric','count','min','median','p95','max'))
            for domain in ('metrics','latency'):
                for name, values in report[domain].items():
                    writer.writerow((domain,name,*[values[k] for k in ('count','min','median','p95','max')]))


if __name__ == '__main__': main()

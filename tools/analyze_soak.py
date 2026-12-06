"""Strict numeric serial observation report; no hardware or stress acceptance inferred."""
import argparse
import hashlib
import json
import re
from pathlib import Path

U32 = 2**32-1
TASKS = frozenset(('main','IDLE','IDLE0','audio_input','audio_output','opus_codec','passport_perf','passport_connect','esp_timer','Tmr Svc','wifi','tiT','tcpip','sys_evt','lvgl','taskLVGL','lvgl_task','button','ipc0','network','websocket'))
FAULTS = ('work_overflow','invalid_reply_id','transport_error','transport_closed','decode_rejected','remote_alert')
PREFIX = r'[IWE] \((\d{1,10})\) '
PERF = re.compile('^'+PREFIX+r'PassportPerf: (.*)$')
HEAP = re.compile(r'heap_internal=(\d{1,10}) heap_min=(\d{1,10}) heap_largest=(\d{1,10})')
CPU = re.compile(r'state_start=(\d{1,3}) state_end=(\d{1,3}) cpu_pct=(\d{1,3}) idle_pct=(\d{1,3})')
TASK = re.compile(r'task=([A-Za-z0-9_ ]{1,32}) cpu_pct=(\d{1,3}) stack_min_bytes=(\d{1,10})')
FAULT = re.compile('^'+PREFIX+r'PassportFault: reason=('+'|'.join(FAULTS)+r') boot=(\d{1,10}) link=(\d{1,20}) rid=(\d{1,10}) phase=(\d{1,3})$')


def resource(rows, index):
    values = [r[index] for r in rows]
    return dict(count=len(values), first=values[0], last=values[-1], minimum=min(values), maximum=max(values), endpoint_delta=values[-1]-values[0])


def analyze(lines, expected_ms=5000, tolerance_ms=1000):
    epochs = []
    epoch = None
    accepted = malformed = ignored = 0
    faults = dict.fromkeys(FAULTS, 0)
    for raw in lines:
        line = re.sub(r'\x1b\[[0-9;]*m', '', raw).rstrip('\r\n') if len(raw) <= 16384 else ''
        f = FAULT.fullmatch(line)
        if f and int(f[1]) <= U32 and int(f[3]) <= U32 and int(f[4]) <= 2**64-1 and int(f[5]) <= U32 and int(f[6]) <= 255:
            faults[f[2]] += 1
            continue
        p = PERF.fullmatch(line)
        valid = False
        row = None
        task = None
        cpu = None
        if p and int(p[1]) <= U32:
            h, c, t = HEAP.fullmatch(p[2]), CPU.fullmatch(p[2]), TASK.fullmatch(p[2])
            if h:
                row = tuple(map(int,h.groups()))
                valid = max(row) <= U32 and row[1] <= row[0] and row[2] <= row[0]
            elif c:
                cpu = tuple(map(int,c.groups()))
                valid = max(cpu[:2]) <= 255 and max(cpu[2:]) <= 100 and sum(cpu[2:]) == 100
            elif t and t[1] in TASKS:
                task = (t[1],int(t[3]))
                valid = int(t[2]) <= 100 and task[1] <= U32
        if not valid:
            if 'PassportPerf' in raw or 'PassportFault' in raw:
                malformed += 1
            else:
                ignored += 1
            continue
        accepted += 1
        timestamp = int(p[1])
        if epoch is None or timestamp < epoch['last_timestamp_ms']:
            epoch = dict(first_timestamp_ms=timestamp,last_timestamp_ms=timestamp,heap=[],stacks={},states={},timestamps=[])
            epochs.append(epoch)
        epoch['last_timestamp_ms'] = timestamp
        if row is not None:
            epoch['heap'].append((timestamp,*row))
            epoch['timestamps'].append(timestamp)
        if task:
            epoch['stacks'][task[0]] = min(epoch['stacks'].get(task[0],U32),task[1])
        if cpu:
            key = str(cpu[0]) if cpu[0] == cpu[1] else 'mixed'
            epoch['states'][key] = epoch['states'].get(key,0)+1
    reports=[]
    for e in epochs:
        times=sorted(set(e.pop('timestamps')))
        deltas=[b-a for a,b in zip(times,times[1:])]
        gaps=[d for d in deltas if d > expected_ms+tolerance_ms]
        rows=e.pop('heap')
        reports.append(dict(**e,heap_samples=len(rows),observed_span_ms=(times[-1]-times[0] if times else 0),covered_interval_ms=sum(min(d,expected_ms) for d in deltas),gap_count=len(gaps),maximum_gap_ms=max(deltas,default=0),missing_expected_samples=sum(max(0,d//expected_ms-1) for d in gaps),resources={name:resource(rows,i) for i,name in enumerate(('heap_internal','heap_min','heap_largest'),1)} if rows else {}))
    return dict(schema=1,expected_interval_ms=expected_ms,gap_tolerance_ms=tolerance_ms,resource_bound_bytes=U32,resource_acceptance_threshold_bytes=None,accepted_perf_records=accepted,malformed_records=malformed,ignored_lines=ignored,ambiguous_boundaries=max(0,len(epochs)-1),epochs=reports,fault_counts=faults,limitations=['Decreasing device timestamps create ambiguous restart/wrap/order boundaries; epochs are never joined.','Coverage uses heap sample timestamps; each interval contributes at most expected_interval_ms; no wall-clock continuity or boot count inferred.','Endpoint deltas are observations, not leak estimates; workload and gaps can change resources.','Fault counts are retained strict log observations only; absence does not establish fault freedom.','No acoustic, gesture, battery, power, continuous stress or hardware acceptance inferred.'])


def bounded_lines(path):
    with path.open(errors='replace') as stream:
        while chunk := stream.readline(16385):
            if len(chunk)==16385 and not chunk.endswith('\n'):
                while tail := stream.readline(16385):
                    if tail.endswith('\n'): break
            yield chunk


def write_report(paths, output):
    # Exclusive directory prevents partial multi-artifact overwrites and source replacement.
    output.mkdir(parents=True,exist_ok=False)
    manifests=[]
    reports=[]
    for path in paths:
        digest=hashlib.sha256()
        with path.open('rb') as stream:
            while chunk := stream.read(1024*1024): digest.update(chunk)
        manifests.append(dict(path=str(path.resolve()),bytes=path.stat().st_size,sha256=digest.hexdigest()))
        reports.append(analyze(bounded_lines(path)))
    report=dict(sources=manifests,reports=reports)
    (output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    (output/'source-manifest.json').write_text(json.dumps(manifests,indent=2)+'\n')
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('logs',nargs='+',type=Path)
    parser.add_argument('--output-dir',required=True,type=Path)
    args=parser.parse_args()
    write_report(args.logs,args.output_dir)

if __name__ == '__main__': main()

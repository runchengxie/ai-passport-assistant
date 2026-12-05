"""Integrate external meter samples; does not estimate battery runtime."""
import argparse
import csv
import json
import math
from pathlib import Path


def analyze(stream):
    rows = csv.DictReader(stream)
    if rows.fieldnames != ['elapsed_s', 'current_ma', 'voltage_v']:
        raise ValueError('Expected elapsed_s,current_ma,voltage_v columns')
    previous = None
    samples = 0
    charge = energy = 0.0
    first = 0.0
    for row in rows:
        try:
            if None in row or any(v is None for v in row.values()):
                raise ValueError('Invalid sample columns')
            t, current, voltage = (float(row[k]) for k in rows.fieldnames)
        except (TypeError, ValueError) as error:
            raise ValueError('Invalid numeric sample') from error
        if not all(math.isfinite(v) for v in (t,current,voltage)) or t < 0 or current < 0 or voltage <= 0:
            raise ValueError('Samples require finite nonnegative time/current and positive voltage')
        if previous:
            pt, pc, pv = previous
            if t <= pt:
                raise ValueError('Sample time must increase strictly')
            dt = t - pt
            charge += dt * (pc + current) / 2
            energy += dt * (pc * pv + current * voltage) / 2
        else:
            first = t
        previous = t,current,voltage
        samples += 1
    if samples < 2:
        raise ValueError('At least two samples are required')
    duration = previous[0] - first
    result = {'schema':1,'evidence':'external meter samples; supply includes meter placement losses',
              'samples':samples,'duration_s':duration,'mean_current_ma':charge/duration,
              'mean_power_mw':energy/duration,'charge_mah':charge/3600,'energy_mwh':energy/3600}
    if not all(math.isfinite(v) for v in result.values() if isinstance(v,float)):
        raise ValueError('Integrated sample range overflow')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--supply',choices=('usb','battery'),required=True)
    parser.add_argument('--wake',choices=('off','on'),required=True)
    parser.add_argument('--brightness',type=int,choices=range(101),required=True,metavar='0..100')
    args=parser.parse_args()
    if args.output.exists():
        raise FileExistsError('Choose a new output path')
    with args.csv.open(newline='') as stream:
        report=analyze(stream)
    report['conditions']={'supply':args.supply,'wake':args.wake,'brightness':args.brightness}
    with args.output.open('x') as stream:
        stream.write(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':main()

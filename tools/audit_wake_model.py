"""Offline WakeNet9s package inventory, not a model authenticity/inference test."""
import argparse
import hashlib
import json
from pathlib import Path
import stat

FILES=('_MODEL_INFO_','wn9_index','wn9_data')
MAX_FILE_BYTES=4*1024*1024


def audit(directory, byte_budget):
    directory=Path(directory)
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError('Expected a real model directory')
    if type(byte_budget) is not int or not 1 <= byte_budget <= 8*1024*1024:
        raise ValueError('Byte budget must be 1..8 MiB')
    blobs={}
    for name in FILES:
        path=directory/name
        try:
            status=path.lstat()
        except FileNotFoundError as error:
            raise ValueError('Required model file missing') from error
        limit=4096 if name=='_MODEL_INFO_' else MAX_FILE_BYTES
        if not stat.S_ISREG(status.st_mode) or not 0 < status.st_size <= limit:
            raise ValueError('Expected bounded nonempty regular model files')
        # These are explicitly selected local model files; never traverse or load code.
        with path.open('rb') as stream:
            blob=stream.read(limit+1)
        if not 0 < len(blob) <= limit:
            raise ValueError('Model file changed size during audit')
        blobs[name]=blob
    try:
        info=blobs['_MODEL_INFO_'].decode('utf-8').strip()
    except UnicodeError as error:
        raise ValueError('Invalid model metadata encoding') from error
    if not info.startswith('wakenet9s_') or '\x00' in info:
        raise ValueError('Package must declare WakeNet9s for the pinned C3 runtime')
    files={name:{'bytes':len(blob),'sha256':hashlib.sha256(blob).hexdigest()} for name,blob in blobs.items()}
    total=sum(f['bytes'] for f in files.values())
    return {'schema':1,'declared_family':'wakenet9s','files':files,'total_bytes':total,
            'byte_budget':byte_budget,'fits_byte_budget':total <= byte_budget,
            'scope':'structural inventory only; packing metadata, runtime RAM and code are excluded',
            'sdk_compatibility_verified':False,'inference_verified':False,'license_verified':False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--byte-budget',type=int,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():raise FileExistsError('Choose a new output path')
    report=audit(args.directory,args.byte_budget)
    with args.output.open('x') as stream:stream.write(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':main()

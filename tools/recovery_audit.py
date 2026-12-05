"""Read-only backup verification. Never opens a device or writes flash."""
import argparse
import hashlib
import json
import re
import stat
import os
from pathlib import Path


def audit(path, expected_sha256):
    if not re.fullmatch('[0-9a-fA-F]{64}', expected_sha256):
        raise ValueError('An explicit SHA-256 reference is required')
    path=Path(path)
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError('Backup must be a regular file, not a device, pipe or symlink')
    digest=hashlib.sha256()
    size=0
    descriptor=os.open(path,os.O_RDONLY | getattr(os,'O_NOFOLLOW',0) | getattr(os,'O_NONBLOCK',0))
    with os.fdopen(descriptor,'rb') as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError('Backup must be a regular file')
        while block := stream.read(65536):
            size+=len(block);digest.update(block)
    actual=digest.hexdigest()
    return {'schema':1, 'size_bytes':size, 'sha256':actual,
            'backup_verified': size==8*1024*1024 and actual==expected_sha256.lower(),
            'identity_range_in_full_image':size==8*1024*1024,
            'hardware_restore_tested':False,
            'pending':['confirm target device identity against original backup record',
                       'perform supervised restore using existing recovery procedure',
                       'read back and compare full image and preserved identity range',
                       'boot and verify buttons, display, audio and Wi-Fi']}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('backup',type=Path);p.add_argument('--expected-sha256',required=True)
    p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    report=audit(a.backup,a.expected_sha256)
    with a.output.open('x') as stream:
        stream.write(json.dumps(report,indent=2)+'\n')
    return 0 if report['backup_verified'] else 1


if __name__=='__main__':raise SystemExit(main())

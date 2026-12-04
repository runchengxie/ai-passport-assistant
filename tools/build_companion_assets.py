"""Convert exact-hash licensed whale clips to a bounded RGB565 frame pack."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess

from companion_pack import encode_alpha_frame

WIDTH, HEIGHT, FPS, FRAMES = 96, 112, 5, 50
ACTIONS = ('idle', 'cube', 'happy', 'alert')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True, help='Source clips verified against the pinned project manifest')
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((Path(__file__).resolve().parents[1]/'firmware/main/local_terminal/assets/sources.json').read_text())
    actions = {a['id']: a for a in manifest['actions']}
    frames = []
    provenance = []
    for name in ACTIONS:
        path = args.source/(name+'.webm')
        data = path.read_bytes()
        expected = actions[name]['webm']['sha']
        digest = hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        if digest != expected:
            raise ValueError('Source clip hash mismatch: '+name)
        graph = f'[0:v]fps={FPS},scale=230:130:flags=lanczos,crop=96:112:67:8,format=rgba[out]'
        raw = subprocess.run(['ffmpeg','-v','error','-threads','1','-c:v','libvpx-vp9','-i',str(path),
            '-filter_complex_threads','1','-filter_complex',graph,'-map','[out]',
            '-frames:v',str(FRAMES),'-f','rawvideo','pipe:1'],check=True,stdout=subprocess.PIPE).stdout
        frame_size = WIDTH*HEIGHT*4
        if len(raw) != frame_size*FRAMES:
            raise ValueError('Unexpected decoded clip size: '+name)
        raw_path=args.output/(name+'.rgba')
        raw_path.write_bytes(raw)
        for pos in range(0,len(raw),frame_size):
            frames.append(encode_alpha_frame(raw[pos:pos+frame_size]))
        subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pixel_format','rgba',
            '-video_size',f'{WIDTH}x{HEIGHT}','-framerate',str(FPS),'-i',str(raw_path),
            '-plays','0','-f','apng',str(args.output/(name+'.png'))],check=True)
        provenance.append({'action':name,'git_blob':digest,'source':actions[name]['webm']['path']})
        print('Converted '+name,flush=True)
    table_size=len(frames)*8
    cursor=32+table_size
    entries=[]
    for frame in frames:
        entries.append(struct.pack('<II',cursor,len(frame)))
        cursor+=len(frame)
    header=struct.pack('<8sHHBBHII8x',b'WHALE02\0',WIDTH,HEIGHT,FPS,len(ACTIONS),FRAMES,cursor,table_size)
    if cursor > 0x2a0000:
        raise ValueError('Companion pack exceeds reserved asset space: '+str(cursor))
    pack=header+b''.join(entries)+b''.join(frames)
    (args.output/'whale.pack').write_bytes(pack)
    (args.output/'provenance.json').write_text(json.dumps({'reference_revision':'0d14e6039c5f1ed497eddd212092ac4ed745799f',
        'license':'CC BY-NC-SA 4.0','sources':provenance,'frames':len(frames),'fps':FPS,
        'width':WIDTH,'height':HEIGHT,'alpha':'RGB565 color plane plus full A8 mask','pack_bytes':len(pack),'sha256':hashlib.sha256(pack).hexdigest()},indent=2))
    print('Frame pack bytes: '+str(len(pack)),flush=True)


if __name__=='__main__':main()

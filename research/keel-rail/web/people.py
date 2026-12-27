#!/usr/bin/env python3
"""Puts the line's people in the page.   people.py PEOPLE PAGE

PEOPLE: what people/passengers.sh made: a light person each (research/keel-people), and in ways/ how they hold themselves. people/passengers.txt says who.
Gives PAGE/people.bin, which has everybody's two smallest sizes and every way they hold themselves, and for each of them who_N.bin and small_N.bin (for phones): how long its three parts are, then the whole shape, packed, and its two pictures. The page fetches those once the train can be driven, the nearest first.
Packed as the carnival packs its people (research/keel-carnival/people/pack_fair.py), so that one page can read the other's."""
import gzip, io, json, struct, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

BONES = 66
HERE = Path(__file__).resolve(); sys.path.insert(0, str(HERE.parents[2] / 'keel-people')); from told import Text
def told(path):
    """Every way of holding oneself, and how long a stride is, mm."""
    poses, stride, t = [], 0, Text(path); assert t.named(b'KFG1')
    while what := t.whole(1):
        if what == 2: name = bytes(t.many([1], t.whole(1)).ravel().tolist()).decode(); poses.append((name, t.many([4] * 12, BONES) - 2 ** 31))
        elif what == 3: stride = t.whole(2)
        else: raise ValueError(what)
    return poses, stride
def bones_of(m):
    """Where a bone takes a place of the page's: three rows of four. What was written is three ways, x, y and z, and a shift."""
    A = m[:, :9].reshape(BONES, 3, 3) / 2 ** 20; s = m[:, 9:] / 256. / 32000.; P = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float); return np.concatenate([P @ A @ P.T, (s @ P.T)[:, :, None]], 2)
BEHIND, CLOSE = 22, 32                                      # mm
def tucked(b):
    """The same file with all skin that lies close to cloth drawn a little farther off, so that it stays inside it as they move: keel-people's lay.py marks only what it could not see at all. Not the face, which would sink into hair and hat."""
    n = struct.unpack('<I', b[4:8])[0]; h = json.loads(b[8:8 + n]); a = np.frombuffer(b, np.uint8).copy(); v = a[8 + n:8 + n + max(h['corners']) * h['stride']].reshape(-1, h['stride']); p = v[:, :6].copy().view('<i2') / 16; kind = v[:, 6] & 127
    skin = np.flatnonzero((kind == 1) & (p[:, 1] < h['level'] - 190)); near = cKDTree(p[kind == 0]).query(p[skin])[0] < CLOSE; v[skin[near], 7] = np.maximum(v[skin[near], 7], BEHIND); return a.tobytes()
def front(b, keep=2):
    """The same file with its smallest sizes only."""
    n = struct.unpack('<I', b[4:8])[0]; h = json.loads(b[8:8 + n]); at = 8 + n; v, t = h['corners'], h['triangles']; k = len(v) - keep; put = max(v[k:]); tri = sum(t[k:]) * 6; whole = at + max(v) * h['stride']; h['corners'] = [0] * k + v[k:]; h['triangles'] = [0] * k + t[k:]
    head = json.dumps(h, separators=(',', ':')).encode(); head += b' ' * (-len(head) % 4); return b'KLP1' + struct.pack('<I', len(head)) + head + b[at:at + put * h['stride']] + b[whole:whole + tri], h
def picture(path, side): i = Image.open(path).convert('RGBA'); i = i.resize((side, side), Image.BOX) if i.width != side else i; o = io.BytesIO(); i.save(o, 'WEBP', quality=80, method=5, exact=True); return o.getvalue()
def main(people, page):
    index, blobs, bones, at = dict(people=[], poses=[]), [], [], 0
    def put(b):
        nonlocal at; b += b'\0' * (-len(b) % 4); blobs.append(b); at += len(b); return at - len(b)
    for line in (HERE.parents[1] / 'people/passengers.txt').read_text().split('\n'):
        if not line or line[0] == '#': continue
        n, woman = line.split()[:2]; whole = tucked((people / f'{n}.klp').read_bytes()); small, h = front(whole); poses, stride = told(people / 'ways' / f'{n}.kfg'); index['poses'] = [p for p, _ in poses]; bones += [bones_of(m) for _, m in poses]; k = len(index['people'])
        index['people'].append(dict(of=n, tall=round(h['tall'] / 1000, 3), stride=stride, at=put(small), n=len(small))); shape = gzip.compress(whole, 9, mtime=0)
        for name, side in (('who', 1024), ('small', 512)): l = [shape, picture(people / f'{n}.webp', side), picture(people / f'{n}-slope.webp', side // 2)]; (page / f'{name}_{k}.bin').write_bytes(struct.pack('<3I', *map(len, l)) + b''.join(l))
        print(n, len(poses), 'ways, a stride of', stride, 'mm; triangles', json.loads(whole[8:8 + struct.unpack('<I', whole[4:8])[0]])['triangles'], [len(x) for x in l], flush=True)
    b = np.array(bones); b[..., :3] *= 16384; b[..., 3] *= 8192; b = np.round(b).clip(-32768, 32767).astype(np.int16).reshape(len(index['people']), -1); b[1:] -= b[:1].copy(); b = b.astype('<i2').view(np.uint8).reshape(-1, 2); index['bones'] = put(b[:, 0].tobytes() + b[:, 1].tobytes())          # everybody's as how they differ from the first's, all low bytes and then all high ones: a third of the size once packed
    head = json.dumps(index, separators=(',', ':')).encode(); head += b' ' * (-(len(head) + 1) % 4) + b'\n'; z = gzip.compress(head + b''.join(blobs), 9, mtime=0); (page / 'people.bin').write_bytes(z); print(len(index['people']), 'people,', at, 'bytes in', len(z))
if __name__ == '__main__': main(*map(Path, sys.argv[1:3]))

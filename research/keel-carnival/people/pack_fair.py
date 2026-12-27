#!/usr/bin/env python3
"""Puts the fair's people in the page.   pack_fair.py PEOPLE WAYS LIST PAGE

PEOPLE: what research/keel-people's people.sh made; WAYS: NUMBER.kfg for each from people/fairgoer_ways.cap; LIST: NUMBER WOMAN HOME OTHER [UNIFORM] a line, those in a uniform being who works there.
Gives PAGE/people.bin, which has everybody's two smallest sizes and every way they hold themselves, and for each of them who_N.bin and small_N.bin (for phones): how long its three parts are, then the whole shape, packed, and its two pictures. The page fetches those once the park is open, the nearest first."""
import gzip, io, json, struct, sys
from pathlib import Path
import numpy as np
from PIL import Image

BONES = 66
to_page = lambda a: np.stack([-a[..., 2], a[..., 1], a[..., 0]], -1)
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'keel-people')); from told import Text
def told(path):
    """Every way of holding oneself, how long a stride is, where the floss is in each, and when a mouthful comes away."""
    poses, stride, hold, comes = [], 0, {}, {}; t = Text(path); assert t.named(b'KFG1')
    while what := t.whole(1):
        if what == 2: name = bytes(t.many([1], t.whole(1)).ravel().tolist()).decode(); poses.append((name, t.many([4] * 12, BONES) - 2 ** 31))
        elif what == 3: stride = t.whole(2)
        elif what == 4: hold[len(poses) - 1] = np.array([t.whole(3) - 8388608 for _ in range(9)]).reshape(3, 3) / np.array([32000., 8192., 32000.])[:, None]          # where the floss is, which way the stick points, and a tuft in the other hand
        elif what == 6: hold[len(poses) - 1] = np.concatenate([hold[len(poses) - 1], np.array([[t.whole(3) - 8388608 for _ in range(3)]]) / 32000.])          # and where a chip in that hand ends
        elif what == 5: name = ('', 'bite', 'tuft')[t.whole(1)]; comes[name] = t.whole(2)
        else: raise ValueError(what)
    return poses, stride, [np.round(to_page(hold[k]), 4).ravel().tolist() if k in hold else 0 for k in range(len(poses))], comes
def bones_of(m):
    """Where a bone takes a place of the page's: three rows of four. What was written is three ways, x, y and z, and a shift."""
    A = m[:, :9].reshape(BONES, 3, 3) / 2 ** 20; s = m[:, 9:] / 256. / 32000.; P = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float); return np.concatenate([P @ A @ P.T, (s @ P.T)[:, :, None]], 2)
def front(b, keep=2):
    """The same file with its smallest sizes only."""
    n = struct.unpack('<I', b[4:8])[0]; h = json.loads(b[8:8 + n]); at = 8 + n; v, t = h['corners'], h['triangles']; k = len(v) - keep; put = max(v[k:]); tri = sum(t[k:]) * 6; whole = at + max(v) * h['stride']; h['corners'] = [0] * k + v[k:]; h['triangles'] = [0] * k + t[k:]; head = json.dumps(h, separators=(',', ':')).encode(); head += b' ' * (-len(head) % 4)
    return b'KLP1' + struct.pack('<I', len(head)) + head + b[at:at + put * h['stride']] + b[whole:whole + tri], h
def in_skirt(b):
    """Whether cloth hangs between the legs from front to back, a little above the knee."""
    n = struct.unpack('<I', b[4:8])[0]; h = json.loads(b[8:8 + n]); v = np.frombuffer(b, np.uint8, h['corners'][0] * h['stride'], 8 + n).reshape(-1, h['stride']); p = v[:, :6].copy().view('<i2') / 16; at = p[((v[:, 6] & 127) == 0) & (abs(p[:, 1] - .34 * h['tall']) < .02 * h['tall']) & (abs(p[:, 2]) < 12), 0]; return bool(len(at) and np.ptp(at) > 180)
def picture(path, side): i = Image.open(path).convert('RGBA'); i = i.resize((side, side), Image.BOX) if i.width != side else i; o = io.BytesIO(); i.save(o, 'WEBP', quality=80, method=5, exact=True); return o.getvalue()
def main(people, ways, list_, page):
    index, blobs, bones, at = dict(people=[], poses=[]), [], [], 0
    def put(b):
        nonlocal at; b += b'\0' * (-len(b) % 4); blobs.append(b); at += len(b); return at - len(b)
    for line in list_.read_text().split('\n'):
        v = line.split()
        if not v or not (people / f'{v[0]}.klp').exists(): continue
        n = v[0]; whole = (people / f'{n}.klp').read_bytes(); small, h = front(whole); poses, stride, hold, comes = told(ways / f'{n}.kfg'); index['poses'] = [p for p, _ in poses]; bones += [bones_of(m) for _, m in poses]
        index['people'].append(dict(of=n, tall=round(h['tall'] / 1000, 3), stride=stride, hold=hold, comes=comes, works=len(v) > 4, skirt=in_skirt(whole), at=put(small), n=len(small))); shape = gzip.compress(whole, 9, mtime=0); k = len(index['people']) - 1
        for name, side in (('who', 1024), ('small', 512)): l = [shape, picture(people / f'{n}.webp', side), picture(people / f'{n}-slope.webp', side // 2)]; (page / f'{name}_{k}.bin').write_bytes(struct.pack('<3I', *map(len, l)) + b''.join(l))
        print(n, len(poses), 'poses', stride, len(small), [len(x) for x in l], flush=True)
    b = np.array(bones); b[..., :3] *= 16384; b[..., 3] *= 8192; b = np.round(b).clip(-32768, 32767).astype(np.int16).reshape(len(index['people']), -1); b[1:] -= b[:1].copy(); b = b.astype('<i2').view(np.uint8).reshape(-1, 2); index['bones'] = put(b[:, 0].tobytes() + b[:, 1].tobytes())          # everybody's as how they differ from the first's, all low bytes and then all high ones: a third of the size once packed
    head = json.dumps(index, separators=(',', ':')).encode(); head += b' ' * (-(len(head) + 1) % 4) + b'\n'; z = gzip.compress(head + b''.join(blobs), 9, mtime=0); (page / 'people.bin').write_bytes(z); print(len(index['people']), 'people,', at, 'bytes in', len(z))
if __name__ == '__main__': main(*map(Path, sys.argv[1:5]))

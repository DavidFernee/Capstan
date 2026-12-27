#!/usr/bin/env python3
"""The crowd as the page reads it, from racegoers that research/keel-people made light (people/racegoers.sh).   goers.py OUT MOVES_FOLDER PERSON.klp...
Each once, in the seven moments fans.py names, held as Keel Crowds' people hold themselves: MOVES_FOLDER has its crowd_*.kfn, of which only the movements of the bones are used, from
somebody of the same sex and nearest height. OUT is as fans.py writes it. A corner has its colour from the person's picture; it is 1 if it is cloth, which the page may dye for somebody else,
and 0 for all that stays as it is. Needs numpy, Pillow and meshoptimizer."""
import glob
import json
import struct
import sys

import numpy as np
from PIL import Image, ImageFilter

from fans import SHOWN, pose_at, read
from horses import fewer, folded

WANT = [160, 2200, 1500, 900, 3000]                    # triangles: eyes, face, the rest of the skin, hair, clothes and shoes
CLOTH, SKIN, HAIR, SHOE, EYE, LOCK, HARD = range(7)


def light(path):
    b = open(path, 'rb').read()
    assert b[:4] == b'KLP1'
    n = struct.unpack_from('<I', b, 4)[0]
    h = json.loads(b[8:8 + n])
    at, corners, tris = 8 + n, h['corners'], h['triangles']
    raw = np.frombuffer(b, np.uint8, max(corners) * h['stride'], at).reshape(-1, h['stride'])
    at += max(corners) * h['stride']
    # every size draws on the same corners; the largest is for the face, and the next for all the rest
    fine, t = (np.frombuffer(b, '<u2', tris[k] * 3, at + sum(tris[k + 1:]) * 6).reshape(-1, 3).astype(np.int64) for k in (0, 1))
    p = raw[:, :6].copy().view('<i2').astype(float)
    leaf = raw[:, 12:16].copy().view('<u2') / 65535.
    look = raw[:, 8:11].copy().view('i1').astype(float)
    pic = Image.open(path[:-4] + '.webp').convert('RGBA')
    pic = np.asarray(pic.convert('RGB').filter(ImageFilter.BoxBlur(2))).astype(float)
    x = np.clip((leaf * [pic.shape[1], pic.shape[0]]).astype(int), 0, [pic.shape[1] - 1, pic.shape[0] - 1])
    rgb = pic[x[:, 1], x[:, 0]]
    own = raw[:, 6] > 127
    rgb[own] = raw[own, 12:15]
    # theirs is x backwards and z to the left, in 1/16 mm; the crowd's faces +z with x to the left, in 1/32
    turned = lambda a: np.column_stack([a[:, 2], a[:, 1], -a[:, 0]])
    return h, turned(p) * 2, turned(look), rgb, raw[:, 6] & 127, raw[:, 16:20].astype(int), raw[:, 20:24].astype(float), t, fine


if __name__ == '__main__':
    out, crowd = sys.argv[1:3]
    movers = []
    for path in sorted(glob.glob(crowd + '/crowd_*.kfn')):
        woman, moves, parts = read(path, 4)
        movers.append((woman, max(p[0][:, 1].max() for p in parts) / 32., moves))
    index, blob = [], b''
    for path in sys.argv[3:]:
        h, place, slope, rgb, kind, bone, share, t, fine = light(path)
        women = {int(l.split()[0]): int(l.split()[1]) for l in open(sys.path[0] + '/../people/racegoers.txt') if l[:1].isdigit()}
        woman = women[int(path.split('/')[-1][:-4])]
        _, tall, moves = min((m for m in movers if m[0] == woman), key=lambda m: abs(m[1] - h['tall']))
        size = h['tall'] / tall
        # movements made before feet had toes: a toe goes with its foot
        for toe in range(moves.shape[1], 66):
            on = (bone == toe) & (share > 0)
            mate = np.where((bone < moves.shape[1]) & (share > 0) & on.any(1)[:, None], bone, -1)
            if (mate >= 0).any():
                bone[bone == toe] = np.bincount(mate[mate >= 0]).argmax()
# a face and the hands are looked at first, so each has its own share, and what it joins on to stays joined
        most = place[kind == SKIN][:, 1].max() / 32
        parts = lambda f, low: (kind[f[:, 0]], place[f].mean(1)[:, 1] / 32 > most - low)
        look = np.column_stack([slope / 127., rgb / 255., (kind == CLOTH) * 1.])
        what, head = parts(fine, 275)                       # an inch further down than where the rest leaves off, so that there is no gap
        some = [fine[what == EYE], fine[(what == SKIN) & head]]
        what, head = parts(t, 250)
        some += [t[(what == SKIN) & ~head], t[np.isin(what, (HAIR, LOCK))], t[~np.isin(what, (EYE, SKIN, HAIR, LOCK))]]
        t = np.concatenate([fewer(place / 32000., look, [.1, .1, .1, .3, .3, .3, .3], f, want, False, 1) for f, want in zip(some, WANT) if len(f)])
        used, i = np.unique(t, return_inverse=True)
        place, slope, rgb, kind, bone, share = place[used], slope[used], rgb[used], kind[used], np.minimum(bone[used], moves.shape[1] - 1), share[used]
        grey = rgb.max(1) - rgb.min(1) < 28                # white, black and grey stay so on everybody
        c = np.column_stack([rgb, np.where((kind == CLOTH) & ~grey, 1, 0)]).astype(np.uint8)
        e = dict(woman=woman, v=len(used), f=t.size, c=len(blob), poses=[])
        blob += c.tobytes()
        e['t'] = len(blob)
        blob += i.astype('<u2').tobytes() + b'\0' * (i.size % 2 * 2)
        w = share / np.maximum(share.sum(1), 1)[:, None]
        for manner, moment in SHOWN:
            m = moves[pose_at(manner, moment)]
            turn, shift = m[:, :9].reshape(-1, 3, 3) / 2**20, m[:, 9:] / 256. * size
            q, s = np.zeros((len(used), 3)), np.zeros((len(used), 3))
            for k in range(4):
                r = turn[bone[:, k]]
                q += w[:, k:k + 1] * (np.einsum('nij,nj->ni', r, place) + shift[bone[:, k]])
                s += w[:, k:k + 1] * np.einsum('nij,nj->ni', r, slope)
            o = np.zeros(len(used), np.dtype([('p', '<i2', 3), ('n', 'i1', 2)]))
            o['p'] = np.clip(np.round(q / 4), -32767, 32767)
            o['n'] = folded(s / np.maximum(np.linalg.norm(s, axis=1), 1e-6)[:, None])
            e['poses'].append(len(blob))
            blob += o.tobytes()
        index.append(e)
        print(path.split('/')[-1], 'woman' if woman else 'man', len(used), 'corners', len(t), 'triangles', moves.shape, round(size, 3), (q.min(0) / 32).round(), (q.max(0) / 32).round())
    top = json.dumps(index, separators=(',', ':')).encode()
    top += b' ' * (-(len(top) + 1) % 4) + b'\n'
    open(out, 'wb').write(top + blob)
    print(len(top) + len(blob))

#!/usr/bin/env python3
"""The crowd as the page reads it, from Keel Crowds' files (research/keel-athletes/crowd, whose lib/flock gives their form).   fans.py OUT DETAIL FAN.kfn...
Each of them once, in seven moments: standing, two of cheering, a fist up, sitting, clapping, and arms up. They face +z with their feet on the floor at nought.
A line of JSON, then for each: colours and what each corner is (0 as it says, 1 a top, 2 trousers or skirt, 3 a hat, 4 skin), triangles, and the seven sets of places in 1/8 mm with a slope in two bytes."""
import json
import struct
import sys

import numpy as np

from horses import folded

BONES, GAZES, FACES, DETAILS = 64, 5, 7, 5
MOMENTS = [1, 1, 1, 1, 6, 1, 1, 1, 6, 1, 6, 6, 6, 1, 1, 1]
UPRIGHT, CLAPPING, ARMS_UP, ON_FEET, CHEERING, FIST_UP = 1, 4, 8, 9, 11, 12
SHOWN = [(ON_FEET, 0), (CHEERING, 1), (CHEERING, 4), (FIST_UP, 2), (UPRIGHT, 0), (CLAPPING, 2), (ARMS_UP, 3)]


def pose_at(manner, moment, gaze=2):
    return (sum(MOMENTS[:manner]) + moment) * GAZES + gaze


def read(path, detail):
    b = open(path, 'rb').read()
    assert b[:4] == b'KFN1'
    woman, poses = b[4], struct.unpack_from('<H', b, 5)[0]
    bones = BONES
    at = 7
    size = 48 * bones
    # the number of bones has grown from 64 to 66 in newer people: whichever makes the file come out whole
    for bones in (64, 66):
        try:
            return woman, *body(b, 7, poses, bones, detail)
        except (AssertionError, struct.error, ValueError, IndexError):
            continue
    raise SystemExit('cannot read ' + path)


def body(b, at, poses, bones, detail):
    moves = np.frombuffer(b, '<u4', poses * bones * 12, at).astype(np.int64).reshape(poses, bones, 12) - 2**31
    assert np.abs(moves[0, :, :9]).max() <= 1.2 * 2**20
    at += poses * bones * 48 + 27
    face_of = b[at:at + 16]
    assert max(face_of) < FACES
    at += 16
    parts = []
    for d in range(DETAILS):
        for piece in range(1 + (FACES if d < 3 else 1)):
            n, t = struct.unpack_from('<II', b, at)
            assert n < 400000 and t < 800000
            at += 8
            if d == detail and piece < 2:
                raw = np.frombuffer(b, np.uint8, n * 28, at).reshape(n, 28).astype(np.int64)
                three = lambda k, w: sum(raw[:, k + i] << 8 * i for i in range(w))
                place = np.column_stack([three(k * 3, 3) for k in range(3)]) - 2**23
                slope = np.column_stack([three(9 + k * 2, 2) for k in range(3)]) - 2**15
                light = three(15, 4)
                tri = np.frombuffer(b, np.uint8, t * 9, at + n * 28).reshape(t, 3, 3).astype(np.int64)
                parts.append((place, slope, light, raw[:, 19], raw[:, 20:24], raw[:, 24:28], tri[..., 0] | tri[..., 1] << 8 | tri[..., 2] << 16))
            at += n * 28 + t * 9
    assert at == len(b)
    return moves, parts


if __name__ == '__main__':
    out, detail = sys.argv[1], int(sys.argv[2])
    index, blob = [], b''
    for path in sys.argv[3:]:
        woman, moves, parts = read(path, detail)
        base, cols, tris = 0, [], []
        for p in parts:
            tris.append(p[6] + base)
            base += len(p[0])
            cols.append(p[:6])
        place, slope, light, kind, bone, share = (np.concatenate([c[i] for c in cols]) for i in range(6))
        tri = np.concatenate(tris)
        used, i = np.unique(tri, return_inverse=True)
        place, slope, light, kind, bone, share = place[used], slope[used], light[used], kind[used], bone[used], share[used]
        rgb = np.column_stack([light & 1023, light >> 10 & 1023, light >> 20 & 1023]) / 1023.
        c = np.column_stack([np.clip(np.sqrt(rgb) * 255, 0, 255), kind]).astype(np.uint8)
        e = dict(woman=woman, v=len(used), f=tri.size, c=len(blob), poses=[])
        blob += c.tobytes()
        e['t'] = len(blob)
        blob += i.astype('<u2').tobytes() + b'\0' * (i.size % 2 * 2)
        w = share / np.maximum(share.sum(1), 1)[:, None]
        for manner, moment in SHOWN:
            m = moves[pose_at(manner, moment)]
            turn, shift = m[:, :9].reshape(-1, 3, 3) / 2**20, m[:, 9:] / 256.
            q = np.zeros((len(used), 3))
            s = np.zeros((len(used), 3))
            for k in range(4):
                r = turn[bone[:, k]]
                q += w[:, k:k + 1] * (np.einsum('nij,nj->ni', r, place.astype(float)) + shift[bone[:, k]])
                s += w[:, k:k + 1] * np.einsum('nij,nj->ni', r, slope.astype(float))
            o = np.zeros(len(used), np.dtype([('p', '<i2', 3), ('n', 'i1', 2)]))
            o['p'] = np.clip(np.round(q / 4), -32767, 32767)
            o['n'] = folded(s / np.maximum(np.linalg.norm(s, axis=1), 1)[:, None])
            e['poses'].append(len(blob))
            blob += o.tobytes()
        index.append(e)
        print(path.split('/')[-1], 'woman' if woman else 'man', len(used), 'corners', len(tri), 'triangles', np.unique(kind).tolist(), (q.min(0) / 32).round(), (q.max(0) / 32).round())
    top = json.dumps(index, separators=(',', ':')).encode()
    top += b' ' * (-(len(top) + 1) % 4) + b'\n'
    open(out, 'wb').write(top + blob)
    print(len(top) + len(blob))

#!/usr/bin/env python3
"""Packs what Capstan wrote about a match into the files the page beside this loads.

  pack.py SKINS MOVES OUT

Either of the first two may be - to leave that out. SKINS holds nTP.kns and fTP.kns, near and far, by programs/skin for team T and position P; and f20, f21, n20, n21 for the umpires; MOVES holds m0 to m18 by programs/moved. Nothing is worked out here: numbers are only
rounded, put in an order that packs well, and compressed.

  far.bin, nearTP.bin     corners of 32 bytes: place in 1/16 mm, what it is made of, roughness; slope; colour; where on the cloth, 1/16 mm; four bones and four shares; then triangles
  match.json              who has it when, the clock, what happened, each player's measure, how fingers close
  ball.bin                the ball every 10 ms: where, 1/16 mm, and how it is turned, four numbers of 1/4096; written as moveN is
  moveN.bin               a minute of everybody: each number's change of change from moment to moment, low bytes and then high bytes
"""
import sys, os, json, gzip, base64, numpy as np
SK, MV, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True); MINUTE = 1500
def u24(b): return b[..., 0].astype(np.int64) | b[..., 1].astype(np.int64) << 8 | b[..., 2].astype(np.int64) << 16
def write(name, data): open(f'{OUT}/{name}', 'wb').write(gzip.compress(data, 9, mtime=0)); print(name, len(data), os.path.getsize(f'{OUT}/{name}'), flush=True)
def skin(path):
    b = np.fromfile(path, np.uint8); assert bytes(b[:4]) == b'KNS1'; n, t = (int(x) for x in b[4:12].view('<u4')); rest = u24(b[12:12 + 576].reshape(64, 3, 3)) - 2**23
    c = b[588:588 + n * 35].reshape(n, 35); tri = u24(b[588 + n * 35:588 + n * 35 + t * 9].reshape(t, 3, 3)).astype(np.uint32); p = u24(c[:, :9].reshape(n, 3, 3)) - 2**23
    v = np.zeros((n, 32), np.uint8); v[:, 0:6] = np.clip(np.round(p / 2), -32768, 32767).astype('<i2').view(np.uint8).reshape(n, 6); v[:, 6] = c[:, 19]; v[:, 7] = c[:, 26]
    s = c[:, 9:15].copy().view('<u2').astype(float) - 32768; s /= np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1); v[:, 8:11] = np.round(s * 127).astype(np.int8).view(np.uint8)
    ink = c[:, 15:19].copy().view('<u4')[:, 0]; rgb = np.stack([(ink >> k) & 1023 for k in (0, 10, 20)], 1) / 1023; v[:, 12:15] = np.round(np.clip(rgb, 0, 1) ** (1 / 2.2) * 255)
    v[:, 16:22] = (c[:, 20:26].copy().view('<u2').astype(int) - 32768).astype('<i2').view(np.uint8).reshape(n, 6); v[:, 24:32] = c[:, 27:35]
    # near ones first, so that a graphics card finds corners it has just used
    return n, t, rest, v, tri
def body(n, t, rest, v, tri): return np.array([n, t], '<u4').tobytes() + rest.astype('<i4').tobytes() + v.T.tobytes() + tri.astype('<u4').tobytes()
far = b''
for team in range(3) if SK != '-' else []:
    for pos in range(7 if team < 2 else 2):
        far += body(*skin(f'{SK}/f{team}{pos}.kns'))
        if os.path.exists(f'{SK}/n{team}{pos}.kns'): write(f'near{team}{pos}.bin', body(*skin(f'{SK}/n{team}{pos}.kns')))
if far: write('far.bin', far)
if MV == '-': sys.exit()
def turns(b, n):                                             # so many turns of five bytes, a moment to a row, each going on from the one before
    many = len(b); q5 = b.reshape(-1, n, 5).astype(np.uint64); bits = sum(q5[..., k] << np.uint64(8 * k) for k in range(5)); big = (bits & np.uint64(3)).astype(int)
    three = np.stack([((bits >> np.uint64(2 + 12 * k)) & np.uint64(4095)).astype(float) - 2048 for k in range(3)], -1) / 2895; last = np.sqrt(np.maximum(1 - (three**2).sum(-1), 0)); q = np.zeros((many, n, 4))
    for k in range(4):
        rest = [e for e in range(4) if e != k]; on = big == k; q[..., k][on] = last[on]
        for j, e in enumerate(rest): q[..., e][on] = three[..., j][on]
    turn = np.sign((q[1:] * q[:-1]).sum(-1)); turn[turn == 0] = 1; q[1:] *= np.cumprod(turn, 0)[..., None]; return np.round(q * 4096).astype(np.int64).reshape(many, n * 4)
def places(b): return np.round((u24(b.reshape(-1, 3, 3)) - 2**23) / 16).astype(np.int64)
def written(name, m):                                      # each number's change of change, down the columns
    d = m.copy(); d[1:] -= m[:-1]; e = d.copy(); e[2:] -= d[1:-1]; e = e.T; z = ((e << 1) ^ (e >> 63)).astype(np.int64); assert z.max() < 65536 * 256
    write(name, (z & 255).astype(np.uint8).tobytes() + ((z >> 8) & 255).astype(np.uint8).tobytes() + ((z >> 16) & 255).astype(np.uint8).tobytes())
meta = json.load(open(f'{MV}/m16')); many = meta['many']; cols = []; meta['who'] = []
for w in [*range(14), 17, 18]:
    b = np.fromfile(f'{MV}/m{w}', np.uint8); meta['who'].append([int(x) for x in b[:6].view('<u2')]); f = b[6:].reshape(-1, 93); assert len(f) == many, (w, len(f), many)
    cols.append(np.concatenate([places(f[:, :9]), turns(f[:, 9:89], 16), f[:, 89:93].astype(np.int64)], 1))
a = np.concatenate(cols, 1); print('columns', a.shape)
b = np.fromfile(f'{MV}/m14', np.uint8).reshape(-1, 14); assert len(b) == (many - 1) * 4 + 1; written('ball.bin', np.concatenate([places(b[:, :9]), turns(b[:, 9:], 1)], 1))
fingers = np.fromfile(f'{MV}/m15', np.uint8); meta['fingers'] = base64.b64encode(fingers.tobytes()).decode(); meta['minute'] = MINUTE
for k in range(0, (many + MINUTE - 1) // MINUTE):
    # one more than a minute, so that the last moment has the next to go to
    written(f'move{k}.bin', a[k * MINUTE:(k + 1) * MINUTE + 1].copy())
json.dump(meta, open(f'{OUT}/match.json', 'w'), separators=(',', ':'))

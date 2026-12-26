#!/usr/bin/env python3
"""Packs what Capstan wrote about a match into the files the page beside this loads.

  pack.py SKINS MOVES OUT

SKINS holds, or is - to leave the bodies as they are, nTP.kns and fTP.kns, near and far, by programs/skin for team T and position P; MOVES holds m0 to m13, m14, m15 and m16 by programs/moved. Nothing is worked out here: numbers are only
rounded, put in an order that packs well, and compressed.

  far.bin, nearTP.bin     corners of 32 bytes: place in 1/16 mm, what it is made of, roughness; slope; colour; where on the cloth, 1/16 mm; four bones and four shares; then triangles
  match.json              who has it when, the clock, what happened, each player's measure, how fingers close
  moveN.bin               a minute of everybody and the ball: each number's change of change from moment to moment, low bytes and then high bytes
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
for team in range(2) if SK != '-' else []:
    for pos in range(7):
        far += body(*skin(f'{SK}/f{team}{pos}.kns'))
        if os.path.exists(f'{SK}/n{team}{pos}.kns'): write(f'near{team}{pos}.bin', body(*skin(f'{SK}/n{team}{pos}.kns')))
if far: write('far.bin', far)
meta = json.load(open(f'{MV}/m16')); many = meta['many']; cols = []; meta['who'] = []
for w in range(14):
    b = np.fromfile(f'{MV}/m{w}', np.uint8); meta['who'].append([int(x) for x in b[:6].view('<u2')]); f = b[6:].reshape(-1, 93); assert len(f) == many, (w, len(f), many)
    hips = np.round((u24(f[:, :9].reshape(-1, 3, 3)) - 2**23) / 16).astype(np.int64); q5 = f[:, 9:89].reshape(-1, 16, 5).astype(np.uint64); bits = sum(q5[..., k] << np.uint64(8 * k) for k in range(5)); big = (bits & np.uint64(3)).astype(int)
    three = np.stack([((bits >> np.uint64(2 + 12 * k)) & np.uint64(4095)).astype(float) - 2048 for k in range(3)], -1) / 2895; last = np.sqrt(np.maximum(1 - (three**2).sum(-1), 0)); q = np.zeros((many, 16, 4))
    for k in range(4):
        rest = [e for e in range(4) if e != k]; on = big == k; q[..., k][on] = last[on]
        for j, e in enumerate(rest): q[..., e][on] = three[..., j][on]
    turn = np.sign((q[1:] * q[:-1]).sum(-1)); turn[turn == 0] = 1; q[1:] *= np.cumprod(turn, 0)[..., None]; cols.append(np.concatenate([hips, np.round(q * 4096).astype(np.int64).reshape(many, 64), f[:, 89:93].astype(np.int64)], 1))
ball = np.round((u24(np.fromfile(f'{MV}/m14', np.uint8).reshape(-1, 3, 3)) - 2**23) / 16).astype(np.int64); a = np.concatenate(cols + [ball], 1); print('columns', a.shape)
fingers = np.fromfile(f'{MV}/m15', np.uint8); meta['fingers'] = base64.b64encode(fingers.tobytes()).decode(); meta['minute'] = MINUTE
for k in range(0, (many + MINUTE - 1) // MINUTE):
    # one more than a minute, so that the last moment has the next to go to
    m = a[k * MINUTE:(k + 1) * MINUTE + 1].copy(); d = m.copy(); d[1:] -= m[:-1]; e = d.copy(); e[2:] -= d[1:-1]; e = e.T; z = ((e << 1) ^ (e >> 63)).astype(np.int64); assert z.max() < 65536 * 256
    write(f'move{k}.bin', (z & 255).astype(np.uint8).tobytes() + ((z >> 8) & 255).astype(np.uint8).tobytes() + ((z >> 16) & 255).astype(np.uint8).tobytes())
json.dump(meta, open(f'{OUT}/match.json', 'w'), separators=(',', ':'))

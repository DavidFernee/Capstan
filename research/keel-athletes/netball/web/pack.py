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
import sys, os, json, gzip, base64, multiprocessing, numpy as np
SK, MV, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True); MINUTE = 1500
def numbers(name): return np.array(open(f'{MV}/{name}').read().split(), np.int64)      # as keel-athletes' lib/sender writes them, in words
def u24(b): return b[..., 0].astype(np.int64) | b[..., 1].astype(np.int64) << 8 | b[..., 2].astype(np.int64) << 16
def write(name, data): open(f'{OUT}/{name}', 'wb').write(gzip.compress(data, 9, mtime=0)); print(name, len(data), os.path.getsize(f'{OUT}/{name}'), flush=True)
WAYS, MM = 72, 32
def open_to_the_sky(p, slope, tri):
    """How much of what is round a place on a head can be seen from it, 0 to 255: little inside a nostril, between lips, under a brow or behind an ear. The head is looked at from 72 sides, 1 mm to a step, and a
    corner is in the open from a side when nothing lies more than 2 mm nearer to that side. Everywhere else is 255."""
    out = np.full(len(p), 255, np.uint8); top = p[:, 1].max(); mine = (p[:, 1] > top - 330 * MM) & (np.hypot(p[:, 0], p[:, 2] - p[p[:, 1] > top - 200 * MM][:, 2].mean()) < 190 * MM); keep = mine[tri].all(1); q = p[tri[keep]] / MM
    size = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1) / 2; long_ = np.sqrt(((q - np.roll(q, 1, 1))**2).sum(-1)).max(1); many = np.clip(np.ceil(np.maximum(size * 2.5, long_ * 1.2)), 1, 4000).astype(int); which = np.repeat(np.arange(len(q)), many); dice = np.random.default_rng(7); a, b = dice.random((2, len(which))); f = a + b > 1; a[f], b[f] = 1 - a[f], 1 - b[f]
    dots = q[which, 0] + (q[which, 1] - q[which, 0]) * a[:, None] + (q[which, 2] - q[which, 0]) * b[:, None]; mid = dots.mean(0); dots = dots - mid; at = p[mine] / MM - mid; n = slope[mine]; seen = np.zeros(len(at)); all_ = np.full(len(at), 1e-6); R = 330
    for k in range(WAYS):
        y = 1 - (k + .5) * 2 / WAYS; r = np.sqrt(1 - y * y); w = k * 2.39996; d = np.array([r * np.cos(w), y, r * np.sin(w)]); u = np.cross(d, [0, 1, 0] if abs(y) < .9 else [1, 0, 0]); u /= np.linalg.norm(u); v = np.cross(d, u)
        def cell(x): return np.clip((x @ u + R).astype(int), 0, 2 * R - 1) * 2 * R + np.clip((x @ v + R).astype(int), 0, 2 * R - 1)
        deep = dots @ d; order = np.argsort(deep, kind='stable'); near = np.full(4 * R * R, -1e9); near[cell(dots)[order]] = deep[order]; c = np.maximum(n @ d, 0); all_ += c; seen += c * np.clip(1 - (near[cell(at)] - at @ d - 2) / 2, 0, 1)
    out[mine] = np.round(np.clip(seen / all_, 0, 1) * 255); return out
def under_hair(p, rgb, kind):
    """A page draws many hairs as one, with square ends. Skin that hair grows from is given the hair's colour, less and less over 7 mm, so that a hairline fades out as short hairs make it do. Brows and lashes are fine enough to be left alone.
    The hair beside it keeps light off it too, the light that comes in low above all: the second answer is how much still comes, so that a parting does not shine."""
    open_ = np.ones(len(p))
    top = p[:, 1].max(); mid = p[p[:, 1] > top - 200 * MM][:, 2].mean(); hair = np.flatnonzero((kind == 3) & (p[:, 1] > top - 260 * MM) & ~((p[:, 1] < top - 75 * MM) & (p[:, 2] > mid + 50 * MM))); bare = np.flatnonzero((kind == 0) & (p[:, 1] > top - 230 * MM)); rgb = np.clip(rgb, 0, 1).copy()
    if len(hair) == 0 or len(bare) == 0: return rgb, open_
    lo = p[hair].min(0) / MM - 15; at = lambda i: tuple(np.clip((p[i] / MM - lo) / 2.5, 0, N - 1).astype(int).T); N = np.ceil((p[hair].max(0) / MM - lo) / 2.5 + 6).astype(int); g = np.zeros((*N, 4)); np.add.at(g, at(hair), np.c_[rgb[hair], np.ones(len(hair))]); g /= np.maximum(g[..., 3:], 1)
    for axis in range(3): c = np.cumsum(np.concatenate([np.zeros_like(np.take(g, range(4), axis)), g, np.zeros_like(np.take(g, range(3), axis))], axis), axis); n = N[axis]; g = np.take(c, range(6, n + 6), axis) - np.take(c, range(0, n), axis)      # a sum over 15 mm each way
    q = g[at(bare)]; w = np.clip(q[:, 3] / 36 * 1.5 - .25, 0, 1); w = w * w * (3 - 2 * w); rgb[bare] += (q[:, :3] / np.maximum(q[:, 3:], 1e-6) * .3 - rgb[bare]) * (w * .85)[:, None]; open_[bare] = 1 - .5 * w; return rgb, open_
def skin(path):
    b = np.fromfile(path, np.uint8); assert bytes(b[:4]) == b'KNS1'; n, t = (int(x) for x in b[4:12].view('<u4')); rest = u24(b[12:12 + 594].reshape(66, 3, 3)) - 2**23
    c = b[606:606 + n * 35].reshape(n, 35); tri = u24(b[606 + n * 35:606 + n * 35 + t * 9].reshape(t, 3, 3)).astype(np.uint32); p = u24(c[:, :9].reshape(n, 3, 3)) - 2**23
    v = np.zeros((n, 32), np.uint8); v[:, 0:6] = np.clip(np.round(p / 2), -32768, 32767).astype('<i2').view(np.uint8).reshape(n, 6); v[:, 6] = c[:, 19]; v[:, 7] = c[:, 26]
    s = c[:, 9:15].copy().view('<u2').astype(float) - 32768; s /= np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1); v[:, 8:11] = np.round(s * 127).astype(np.int8).view(np.uint8)
    ink = c[:, 15:19].copy().view('<u4')[:, 0]; rgb = np.stack([(ink >> k) & 1023 for k in (0, 10, 20)], 1) / 1023; v[:, 12:15] = np.round(np.clip(rgb, 0, 1) ** (1 / 2.2) * 255)
    v[:, 16:22] = (c[:, 20:26].copy().view('<u2').astype(int) - 32768).astype('<i2').view(np.uint8).reshape(n, 6); v[:, 24:32] = c[:, 27:35]
    plain = ~np.isin(c[:, 19], (1, 6)); rgb, shade = under_hair(p, rgb, c[:, 19]); v[:, 12:15] = np.round(rgb ** (1 / 2.2) * 255)
    v[plain, 16:18] = (open_to_the_sky(p, s, tri) * shade)[plain].astype('<i2').view(np.uint8).reshape(-1, 2)      # cloth says where on a top it is there
    # near ones first, so that a graphics card finds corners it has just used
    return n, t, rest, v, tri
def body(n, t, rest, v, tri): return np.array([n, t], '<u4').tobytes() + rest.astype('<i4').tobytes() + v.T.tobytes() + tri.astype('<u4').tobytes()
def far_one(w): return body(*skin(f'{SK}/f{w}.kns'))
def near_one(w): return body(*skin(f'{SK}/n{w}.kns'))
far = b''
if SK != '-':
    all_ = [f'{t}{p}' for t in range(3) for p in range(7 if t < 2 else 2)]
    with multiprocessing.Pool(min(4, os.cpu_count())) as pool:
        far = b''.join(pool.map(far_one, all_, 1)); near = [w for w in all_ if os.path.exists(f'{SK}/n{w}.kns')]
        for w, b in zip(near, pool.imap(near_one, near, 1)): write(f'near{w}.bin', b)
if far: write('far.bin', far)
if MV == '-': sys.exit()
def turns(b, n):                                             # so many turns of five bytes, a moment to a row, each going on from the one before
    many = len(b); bits = b.reshape(-1, n).astype(np.uint64); big = (bits & np.uint64(3)).astype(int)
    three = np.stack([((bits >> np.uint64(2 + 12 * k)) & np.uint64(4095)).astype(float) - 2048 for k in range(3)], -1) / 2895; last = np.sqrt(np.maximum(1 - (three**2).sum(-1), 0)); q = np.zeros((many, n, 4))
    for k in range(4):
        rest = [e for e in range(4) if e != k]; on = big == k; q[..., k][on] = last[on]
        for j, e in enumerate(rest): q[..., e][on] = three[..., j][on]
    turn = np.sign((q[1:] * q[:-1]).sum(-1)); turn[turn == 0] = 1; q[1:] *= np.cumprod(turn, 0)[..., None]; return np.round(q * 4096).astype(np.int64).reshape(many, n * 4)
def places(b): return np.round((b - 2**23) / 16).astype(np.int64)
def written(name, m):                                      # each number's change of change, down the columns
    d = m.copy(); d[1:] -= m[:-1]; e = d.copy(); e[2:] -= d[1:-1]; e = e.T; z = ((e << 1) ^ (e >> 63)).astype(np.int64); assert z.max() < 65536 * 256
    write(name, (z & 255).astype(np.uint8).tobytes() + ((z >> 8) & 255).astype(np.uint8).tobytes() + ((z >> 16) & 255).astype(np.uint8).tobytes())
meta = json.load(open(f'{MV}/m16')); many = meta['many']; cols = []; meta['who'] = []
everybody = numbers('m0').reshape(14, -1)      # the fourteen come out of one program together, each as long as the next
for w in [*range(14), 17, 18]:
    b = everybody[w] if w < 14 else numbers(f'm{w}'); meta['who'].append([int(x) for x in b[:3]]); f = b[3:].reshape(-1, 25); assert len(f) == many, (w, len(f), many)
    cols.append(np.concatenate([places(f[:, :3]), turns(f[:, 3:19], 16), f[:, 19:25]], 1))
a = np.concatenate(cols, 1); print('columns', a.shape)
b = numbers('m14').reshape(-1, 4); assert len(b) == (many - 1) * 4 + 1; written('ball.bin', np.concatenate([places(b[:, :3]), turns(b[:, 3:], 1)], 1))
fingers = numbers('m15').astype('<u2'); meta['fingers'] = base64.b64encode(fingers.tobytes()).decode(); meta['minute'] = MINUTE
for k in range(0, (many + MINUTE - 1) // MINUTE):
    # one more than a minute, so that the last moment has the next to go to
    written(f'move{k}.bin', a[k * MINUTE:(k + 1) * MINUTE + 1].copy())
json.dump(meta, open(f'{OUT}/match.json', 'w'), separators=(',', ':'))

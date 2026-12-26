"""Packs what Capstan wrote down of the dancer (programs/bake, programs/plan) for the page: numbers as a graphics chip reads them, and coarser cuts of her for far off and for shadows.
      python3 -I pack.py FOLDER OUT       writes OUT/her-1.bin and her-2.bin (one row of numbers in two halves, each gzip), OUT/cloth.webp, OUT/boards.webp; and FOLDER/order.npy, which of her corners went where, for the check"""
import sys, os, json, gzip, ctypes; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, meshoptimizer as mo, kept
from PIL import Image
from meshoptimizer import simplifier
SKIN, EYE, HAIR, NET, FEATHER, SATIN, TIGHT, BODICE, SHOE = 1, 2, 3, 42, 43, 44, 45, 46, 50
KINDS = {EYE: 2, FEATHER: 3, TIGHT: 4, BODICE: 5, SHOE: 6, HAIR: 7}                 # 0: plain, 1: skin, 6: satin that shines along its thread
MID = 28800                                                                          # a rest place's height is told from here, 1/32 mm, so that it goes in 16 bits
HAIR_ITEM = 0
_z, _p = ctypes.c_size_t, ctypes.c_void_p; simplifier.lib.meshopt_simplifyWithAttributes.argtypes = [_p, _p, _z, _p, _z, _z, _p, _z, _p, _z, _p, _z, ctypes.c_float, ctypes.c_uint, _p]      # the package leaves them to be guessed, and guesses wrong
def i16(a): a = np.asarray(a); return np.clip(a, -32768, 32767).astype(np.int16)
def two(a, b): return (np.asarray(a).astype(np.int64) & 65535 | (np.asarray(b).astype(np.int64) & 65535) << 16).astype(np.uint32)
def octa(n):
    n = n.astype(float); n = n / np.maximum(np.abs(n).sum(1), 1e-9)[:, None]; x, y = n[:, 0], n[:, 1]; low = n[:, 2] < 0; sx, sy = np.where(x >= 0, 1, -1), np.where(y >= 0, 1, -1)
    return two(np.round(np.where(low, (1 - np.abs(y)) * sx, x) * 32767), np.round(np.where(low, (1 - np.abs(x)) * sy, y) * 32767))
def root(c, most, bits): return np.round(np.sqrt(np.clip(c / most, 0, 1)) * ((1 << bits) - 1)).astype(np.uint32)
def looks_packed(l):
    c = root(l[:, 0], 4096, 11) | root(l[:, 1], 4096, 11) << 11 | root(l[:, 2], 4096, 10) << 22
    q = lambda v, most: np.clip(np.round(np.maximum(v, 0) * 255 / most), 0, 255).astype(np.uint32)
    return c, q(l[:, 3], 1000) | root(l[:, 4], 16384, 8) << 8 | q(l[:, 5], 5200) << 16 | q(l[:, 6], 1024) << 24
def threads(pos, grain, tri):
    """Which way the thread of the satin runs: across the slope of its third grain, in the sheet."""
    p = pos.astype(float); a, b, c = tri.T; e1, e2 = p[b] - p[a], p[c] - p[a]; d1, d2 = (grain[b, 2] - grain[a, 2])[:, None], (grain[c, 2] - grain[a, 2])[:, None]
    t = np.cross(np.cross(e1, e2), e2 * d1 - e1 * d2); t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]; o = np.zeros_like(p)
    for k in range(3): np.add.at(o, tri[:, k], t)
    o[np.linalg.norm(o, axis=1) < 1e-6] = (1, 0, 0); return o
WEIGHTS = np.array([9.] * 3 + [60.] * 3 + [9.] * 3, np.float32)       # how far wrong a slope, a colour or the bones followed may go before it counts as much as a place a whole step out
def follows(bone, share):
    """Three numbers that change where the bones a corner follows change, so that the coarser cuts keep corners at her joints."""
    k = np.random.default_rng(1).normal(size=(66, 3)); return (k[bone] * (share / 1024)[:, :, None]).sum(1)
# Spots: a few thousand places that stand for all of her when light is passed from one part to another. Places finer than these share the light of the four nearest.
UNDER = (TIGHT, SHOE)                                                             # what hangs below the skirt, which it keeps apart from the rest
def spots(items, V, order, meta):
    from scipy.spatial import cKDTree
    put = []; near = np.zeros((len(V), 3), np.uint32); tops = {}; sizes = {}
    for it in meta['items']:
        t = items[it['i']]; k = slice(it['base'], it['base'] + it['n']); old = order[k, 1]; p = t['pos'].astype(float); n = t['nor'] / 16384; tri = t['tri']; sizes[it['i']] = np.ptp(p, 0).max(); area = np.zeros(len(p)); w = np.linalg.norm(np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]]), axis=1) / 6
        for c in range(3): np.add.at(area, tri[:, c], w)
        hidden = it['i'] in (19, 20); small = it['n'] < 14000 or it['matter'] in (FEATHER, HAIR, EYE)
        if hidden or small: continue
        cell = np.where(p[:, 1] > 1520 * 32, 13, 30) * 32. if it['matter'] == SKIN and sizes[it['i']] < 330 * 32 else np.full(len(p), 32 * 32.); cell = np.full(len(p), 13 * 32.) if it['matter'] == SKIN and sizes[it['i']] < 230 * 32 else cell
        key = np.c_[np.floor(p / cell[:, None]).astype(np.int64), (n > 0).astype(np.int64)]; _, of = np.unique(key[old], axis=0, return_inverse=True); of = of.reshape(-1); m = of.max() + 1; a = np.bincount(of, area[old], m); mid = np.stack([np.bincount(of, p[old, c] * area[old], m) for c in range(3)], 1) / np.maximum(a, 1e-9)[:, None]
        off = ((p[old] - mid[of]) ** 2).sum(1); sort = np.lexsort((off, of)); first = np.r_[True, of[sort][1:] != of[sort][:-1]]; who = sort[first]; big = a > np.median(a) * .12; who, a = who[big], a[big]
        c = V[k][who, 5]; rgb = np.stack([(c & 2047) / 2047, (c >> 11 & 2047) / 2047, (c >> 22) / 1023], 1) ** 2; tops[it['i']] = (sum(len(x) for x in put), p[old][who], n[old][who]); put.append(np.c_[who + it['base'], a * area[old].sum() / a.sum() / 32000 ** 2, rgb, np.full(len(who), it['matter'] in UNDER)])
    put = np.concatenate(put); every = (0, np.concatenate([t[1] for t in tops.values()]), np.concatenate([t[2] for t in tops.values()]))
    for it in meta['items']:
        t = items[it['i']]; k = slice(it['base'], it['base'] + it['n']); old = order[k, 1]; at, p, n = tops.get(it['i'], every); q = np.c_[t['pos'][old], t['nor'][old] / 16384 * 700.]; d, j = cKDTree(np.c_[p, n * 700.]).query(q, k=5); w = np.maximum(1 / np.maximum(d[:, :4], 1) - 1 / np.maximum(d[:, 4:], 1), 1e-9) ** 1; w = w / w.sum(1)[:, None]; b = np.round(w * 255).astype(np.uint32); b[:, 0] += (255 - b.sum(1)).astype(np.uint32); j = (j + at).astype(np.uint32)
        near[k] = np.stack([j[:, 0] | j[:, 1] << 16, j[:, 2] | j[:, 3] << 16, b[:, 0] | b[:, 1] << 8 | b[:, 2] << 16 | b[:, 3] << 24], 1)
    print('spots', len(put)); o = np.zeros((len(put), 8), np.float32); o[:, 0] = put[:, 1]; o[:, 1:4] = put[:, 2:5]; u = o.view(np.uint32); u[:, 4] = put[:, 0].astype(np.uint32); u[:, 5] = put[:, 5].astype(np.uint32); return u, near
def main(folder, out):
    os.makedirs(out, exist_ok=True); d = kept.dancer(folder); look, more, head = kept.looks(folder, len(d['items'])); items = d['items']; parts = {}; meta = dict(mid=MID, eye=d['eye'].tolist(), head=head.tolist(), items=[])
    V = []; order = []; base = 0; gives = []; learn_of = []; learn = []; who_all = []; ring = []; first = [0]; part_w = []; edge_total = 0; cuts = {k: [] for k in range(4)}; learnt = {l[0]: l for l in d['learnt']}
    for i, t in enumerate(items):
        if i == HAIR_ITEM: continue
        n0 = len(t['pos']); tri = t['tri'].astype(np.uint32); used = np.zeros(n0, bool); used[tri] = True; tri = np.ascontiguousarray(tri)
        buf = np.zeros(tri.size, np.uint32); mo.optimize_vertex_cache(buf, tri.reshape(-1), tri.size, n0); tri = buf.reshape(-1, 3)
        seen, at = np.unique(tri.reshape(-1), return_index=True); old = seen[np.argsort(at)]; new = np.full(n0, -1, np.int64); new[old] = np.arange(len(old)); n = len(old); tri = new[tri].astype(np.uint32)
        pos, nor, grain, bone, share, l = t['pos'][old], t['nor'][old], t['grain'][old], t['bone'][old].copy(), t['share'][old], look[i][old]; matter = np.zeros(n0, np.int64)
        for c in range(3): matter[t['tri'][:, c]] = t['parts'][t['of'], 0]
        matter = matter[old]; seed = t['parts'][0, 2]; kind = np.array([KINDS.get(m, 0) for m in matter]); kind[l[:, 6] == -1] = 1
        if matter[0] == SHOE and seed != 0: kind[:] = 0
        if i == d['eyes']: q = (pos - head[0]) @ head[1:].T / 1048576; bone[:, 0] = np.where(q[:, 0] < 0, 65, 64)
        g = np.zeros(n, np.uint32)
        if matter[0] == BODICE: g = two(grain[:, 0], grain[:, 1] - 80000)
        if matter[0] == EYE: g = two(grain[:, 0] + 1024, grain[:, 1] + 1024 + 32768 * (grain[:, 2] < 0))
        if matter[0] == FEATHER: g = (np.clip(grain[:, 0], 0, 1023) | np.clip(grain[:, 1] + 1000, 0, 2047) << 10 | (grain[:, 2] & 2047) << 21).astype(np.uint32)
        if matter[0] == SHOE and seed == 0: g = octa(threads(pos, grain, tri))
        c, r = looks_packed(l); s = share; packed = np.stack([two(pos[:, 0], pos[:, 1] - MID), two(pos[:, 2], kind | i << 8), octa(nor), (bone[:, 0] | bone[:, 1] << 8 | bone[:, 2] << 16 | bone[:, 3] << 24).astype(np.uint32),
            (np.minimum(s[:, 1], 1023) | np.minimum(s[:, 2], 1023) << 10 | np.minimum(s[:, 3], 1023) << 20).astype(np.uint32), c, r, g], 1); V.append(packed); order.append(np.stack([np.full(n, i), old], 1))
        # What gives: which corner, how far, how its slope changes, by what. A breath in is thing 91.
        for k, e in enumerate(t['gives']):
            if len(e): v = new[e[:, 0] // 3]; ok = (v >= 0) & ((np.abs(e[:, 1:4]).max(1) >= 6) | (np.abs(e[:, 4:]).max(1) >= 60)); gives.append(np.concatenate([(v[ok] + base)[:, None], e[ok, 1:], np.full((ok.sum(), 1), k)], 1))
        e = more[i]['airy']
        if len(e): v = new[e[:, 0]]; ok = v >= 0; gives.append(np.concatenate([(v[ok] + base)[:, None], e[ok, 1:] * 16, np.zeros((ok.sum(), 3), int), np.full((ok.sum(), 1), 91)], 1))
        if i in learnt:
            _, who, about, by = learnt[i]; v = new[who]; ok = (v >= 0) & (np.abs(by).max((0, 2)) > 0); rows = by.transpose(1, 0, 2)[ok].reshape(-1, 30); learn_of.append(np.stack([v[ok] + base, about[ok]], 1)); learn.append(rows)
        # Shoulders: each corner drawn smooth, with the two others of every triangle it is in, the right way round.
        w = np.zeros(n0, int); w[more[i]['who']] = more[i]['part']; w = w[old]; who = np.flatnonzero(w)
        if len(who):
            a, b, c = tri.astype(np.int64).T; e = np.concatenate([np.stack([a, b, c], 1), np.stack([b, c, a], 1), np.stack([c, a, b], 1)]); e = e[w[e[:, 0]] > 0]; e = e[np.argsort(e[:, 0], kind='stable')]; count = np.bincount(e[:, 0], minlength=n)[who]
            who_all.append(who + base); part_w.append(w[who]); ring.append(e[:, 1:] + base); first.extend((np.cumsum(count) + edge_total).tolist()); edge_total += len(e)
        # Coarser cuts of the same corners: within 0.2, 0.7 and 2.5 mm.
        whole = tri.reshape(-1); cuts[0].append(whole + base); f = np.ascontiguousarray(pos.astype(np.float32)); thin = matter[0] in (FEATHER, HAIR)
        marks = np.ascontiguousarray(np.concatenate([nor / 16384, np.sqrt(np.maximum(l[:, :3], 0) / 4096), follows(bone, share)], 1).astype(np.float32))
        for k, mm in ((1, .2), (2, .7), (3, 2.5)):
            if thin: cuts[k].append(whole + base); continue
            o = np.zeros(whole.size, np.uint32); got = int(mo.simplify_with_attributes(o, whole.astype(np.uint32), f, marks, (WEIGHTS * mm * 32 / np.ptp(pos, 0).max()).astype(np.float32), target_index_count=12, target_error=mm * 32, options=mo.SIMPLIFY_ERROR_ABSOLUTE)); o = o[:got]; o2 = np.zeros(got, np.uint32); mo.optimize_vertex_cache(o2, o, got, n); cuts[k].append(o2 + base)
        meta['items'].append(dict(i=i, matter=int(matter[0]), base=base, n=n, cuts=[int(cuts[k][-1].size) for k in range(4)])); base += n
    V = np.concatenate(V); order = np.concatenate(order); N = len(V); np.save(os.path.join(folder, 'order.npy'), order)
    G = np.concatenate(gives); G = G[np.argsort(G[:, 0], kind='stable')]; start = np.zeros(N + 1, np.uint32); start[1:] = np.cumsum(np.bincount(G[:, 0], minlength=N)); lof = np.concatenate(learn_of); lid = np.full(N, 0xFFFFFFFF, np.uint32); lid[lof[:, 0]] = np.arange(len(lof)) | lof[:, 1] << 28
    small = lambda a: np.clip(np.round(a / 128), -127, 127).astype(np.int64) & 255       # a change of slope, 1/2^14 over 128
    parts['V'] = V; parts['start'] = start; parts['lid'] = lid; parts['gives'] = np.stack([two(G[:, 1], G[:, 2]), two(G[:, 3], G[:, 7] | small(G[:, 4]) << 8), (small(G[:, 5]) | small(G[:, 6]) << 8).astype(np.uint32)], 1)[:, :3]
    parts['learn'] = i16(np.concatenate(learn)); parts['who'] = np.stack([np.concatenate(who_all), np.concatenate(part_w)], 1).astype(np.uint32); parts['first'] = np.array(first, np.uint32); parts['ring'] = np.concatenate(ring).astype(np.uint32)
    for k in range(4): parts[f'cut{k}'] = np.concatenate(cuts[k]).astype(np.uint32)
    parts['spots'], parts['by_spots'] = spots(items, V, order, meta)
    # Hair: each strand a row of places along its middle, the strands in no order, so that any first part of them is thinner hair of the same shape.
    t = items[HAIR_ITEM]; p = t['pos']; m = (p[0::2] + p[1::2]) / 2; wide = np.linalg.norm(p[0::2] - p[1::2], axis=1); tr = t['tri']; a, b = tr.min(1) // 2, tr.max(1) // 2; link = np.zeros(len(m), bool); link[a[b == a + 1]] = True; ends = np.flatnonzero(~link); begins = np.r_[0, ends[:-1] + 1]; l = look[0][0::2]
    rng = np.random.default_rng(3); pick = rng.permutation(len(ends)); rows = []; seg = []; at = 0; mid = np.round(head[0]).astype(int); amount = []
    for s in pick:
        z, e = begins[s], ends[s]
        if e - z < 2: continue
        k = np.arange(z, e + 1); rows.append(k); seg.append(np.arange(at, at + len(k) - 1)); at += len(k); amount.append(len(k) - 1)
    k = np.concatenate(rows); c, _ = looks_packed(l[k]); q = np.round((m[k] - mid) * 4); parts['hair'] = np.stack([two(q[:, 0], q[:, 1]), two(q[:, 2], np.round(wide[k] * 16)), c], 1); parts['long'] = np.array(amount, np.uint16); meta['hair'] = dict(mid=mid.tolist(), points=at, strands=len(amount))
    plan = kept.Row(os.path.join(folder, 'plan.txt')); meta['per'] = plan.one(); net = plan.all().reshape(-1, 4); fea = plan.all().reshape(-1, 12); assert plan.done()
    parts['net'] = net.astype(np.int32); parts['plume'] = fea.astype(np.int32); parts['sheet'] = np.concatenate([[len(a), *a] for a in (d['rest'], d['spoke'], d['hoop'])]).astype(np.int32)
    ready = kept.Row(os.path.join(folder, 'ready.txt')); r = ready.n; parts['ready'] = r.astype(np.int32); meta['stage'] = []
    sv = []; si = []; at = 0; to = 0
    for matter, pos, nor, tri, l in kept.stage(folder):
        c, r = looks_packed(l); f = pos.astype(np.float32); o = np.zeros((len(pos), 8), np.uint32); o[:, :3] = f.view(np.uint32); o[:, 3] = octa(nor); o[:, 4] = c; o[:, 5] = r; o[:, 6] = matter; sv.append(o); si.append(tri.reshape(-1) + at); meta['stage'].append(dict(matter=matter, first=to, count=int(tri.size))); at += len(pos); to += tri.size
    parts['set'] = np.concatenate(sv); parts['set_tri'] = np.concatenate(si).astype(np.uint32)
    where = {}; at = 0; blobs = []
    for k, a in parts.items():
        a = np.ascontiguousarray(a); b = a.tobytes(); b += b'\0' * (-len(b) % 4); where[k] = [at, a.size, a.dtype.str, len(b)]; blobs.append(b); at += len(b); print(f'{k:8} {a.shape} {len(b)/1e6:.2f} MB')
    meta['parts'] = where; h = json.dumps(meta).encode(); h += b' ' * (-len(h) % 4); raw = np.array([len(h)], np.uint32).tobytes() + h + b''.join(blobs); cut = where['cut0'][0]; body = b''.join(blobs)
    for name, b in (('her-1.bin', raw[:4 + len(h) + cut]), ('her-2.bin', body[cut:])): z = gzip.compress(b, 6); open(os.path.join(out, name), 'wb').write(z); print('whole', name, len(b) / 1e6, 'packed', len(z) / 1e6, 'corners', N)
    for name, w, h in (('cloth', 1024, 632), ('boards', 1024, 704)):
        im = Image.new('RGB', (w * 4, h * 4))
        for q in range(16): im.paste(Image.open(os.path.join(folder, f'{name}-{q}.png')).convert('RGB'), (q % 4 * w, q // 4 * h))
        im.save(os.path.join(out, name + '.webp'), quality=93, method=4)
if __name__ == '__main__': main(*sys.argv[1:3])

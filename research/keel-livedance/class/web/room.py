"""The studio for the page. Its light never changes, so programs/class_room works it out once for every corner of it.
      python3 -I room.py points FOLDER        reads room-told.txt; writes points.txt, where light is wanted
      python3 -I room.py pack FOLDER OUT      reads lit-*.txt as well, and floor-*.png; writes OUT/room.bin and OUT/floor.webp"""
import sys, os, glob; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(1, os.path.join(sys.path[0], '..', '..', 'web'))
import numpy as np, kept
from boxed import boxed, octa, coloured, looked
MM = 32; WALLS, RAILS, PANES, BODY, LID, UP, DOWN = range(7); FINE = {WALLS: 550, RAILS: 900, PANES: 4000, BODY: 450, LID: 260, UP: 4000}
FLOOR = (240, 160); PROBES = [np.linspace(-5500, 5500, 12), np.linspace(250, 3250, 6), np.linspace(-3600, 3600, 9)]; WINDOWS = np.array([[6300, 6500, 6900]] * 4 + [[8200, 8100, 7900]] * 2) / 1.; GLASS = np.array([.93, .95, .94])
def told(folder):
    r = kept.Row(f'{folder}/room-told.txt'); o = []
    for _ in range(7):
        t = dict(pos=r.all().reshape(-1, 3), nor=r.all().reshape(-1, 3), tri=r.all().reshape(-1, 3), of=r.all()); t['matter'] = r.take(r.one()); t['look'] = r.take(6 * len(t['pos'])).reshape(-1, 6); t['is'] = np.zeros(len(t['pos']), int); t['key'] = np.zeros(len(t['pos']), int)
        for c in range(3): t['is'][t['tri'][:, c]] = t['matter'][t['of']]
        o.append(t)
    assert r.done(); return o
def within(t, lo, hi):
    """What of it lies in the box from lo to hi: faces that reach out of it are cut at its sides."""
    pos, rest, tri = t['pos'].astype(float), np.c_[t['nor'], t['look'], t['is']].astype(float), t['tri']; X = np.c_[pos, rest]; out = []
    for f in X[tri]:
        for c in range(3):
            for side, at in ((1, lo[c] * MM), (-1, hi[c] * MM)):
                keep = []
                for i in range(len(f)):
                    a, b = f[i], f[(i + 1) % len(f)]; da, db = (a[c] - at) * side, (b[c] - at) * side
                    if da >= 0: keep.append(a)
                    if (da > 0 > db) or (da < 0 < db): keep.append(a + (b - a) * da / (da - db))
                f = np.array(keep)
                if len(f) < 3: break
            if len(f) < 3: break
        for i in range(1, len(f) - 1): out.append([f[0], f[i], f[i + 1]])
    X = np.array(out); size = np.linalg.norm(np.cross(X[:, 1, :3] - X[:, 0, :3], X[:, 2, :3] - X[:, 0, :3]), axis=1); X = X[size > 32]; u, inv = np.unique(np.round(X.reshape(-1, X.shape[2])), axis=0, return_inverse=True)
    return dict(pos=u[:, :3], nor=u[:, 3:6], look=u[:, 6:12], tri=inv.reshape(-1, 3), **{'is': u[:, 12]})
def finer(t, most):
    """Every edge longer than `most` halved, again and again. Whether one is halved goes by its length alone, so two faces that share one still do."""
    pos, rest, tri = t['pos'].astype(float), np.c_[t['nor'], t['look'], t['is']].astype(float), t['tri']
    while True:
        e = np.stack([np.linalg.norm(pos[tri[:, (k + 1) % 3]] - pos[tri[:, k]], axis=1) for k in range(3)], 1); k = e.argmax(1); long = e.max(1) > most * MM
        if not long.any(): break
        r = np.arange(len(tri))[long]; k = k[long]; a, b, c = tri[r, k], tri[r, (k + 1) % 3], tri[r, (k + 2) % 3]; pair = np.sort(np.stack([a, b], 1), 1); u, inv = np.unique(pair, axis=0, return_inverse=True); m = len(pos) + inv.reshape(-1); pos = np.r_[pos, (pos[u[:, 0]] + pos[u[:, 1]]) / 2]; rest = np.r_[rest, (rest[u[:, 0]] + rest[u[:, 1]]) / 2]; tri = np.r_[tri[~long], np.stack([a, m, c], 1), np.stack([m, b, c], 1)]
    return pos, rest, tri
def standing(folder):
    """All of the room but its floor, cut fine enough for light to be kept at its corners; the keys with where they are when pressed."""
    T = told(folder); T[UP]['down'] = T[DOWN]['pos']; at = 0; P, R, I, D = [], [], [], []
    for i in (WALLS, RAILS, PANES, BODY, LID, UP):
        t = within(T[i], (-6000, 0, -4000), (6184, 4000, 4184)) if i == WALLS else T[i]; pos, rest, tri = finer(t, FINE[i]) if i != UP else (t['pos'].astype(float), np.c_[t['nor'], t['look'], t['is']].astype(float), t['tri'])
        down = t['down'].astype(float) if i == UP else pos; mid = pos[tri].mean(1) / MM
        if i == WALLS: ok = (np.abs(mid[:, 0]) < 6185) & (mid[:, 0] > -6001) & (mid[:, 1] < 4001) & (mid[:, 1] > -1) & (mid[:, 2] > -4001) & (mid[:, 2] < 4185); tri = tri[ok]
        if i == PANES: n = rest[tri[:, 0], :3]; tri = tri[(n * np.array([0, 0, -1])).sum(1) + (n * np.array([-1, 0, 0])).sum(1) > 8000]
        # which key a corner of the keyboard is of: each has its own few faces, in order (keel-studio's lib/grand, keys_at)
        key = np.zeros(len(pos), int)
        if i == UP: tall = pos[:, 1]; n = 0; k = 0; step = lambda k: 4 * 4 + (24 if k < 66 else 0); key = np.concatenate([np.full(step(k), k + 1) for k in range(88)]); assert len(key) == len(pos), (len(key), len(pos))
        rest = np.c_[rest, key]; q = np.round(np.c_[pos, rest[:, :3] / 64, down]).astype(np.int64); _, one, inv = np.unique(np.c_[q, rest[:, 9:]].astype(np.int64), axis=0, return_index=True, return_inverse=True); tri = inv.reshape(-1)[tri]; used = np.unique(tri); new = np.full(len(one), -1); new[used] = np.arange(len(used)); one = one[used]; P.append(pos[one]); R.append(rest[one]); D.append(down[one]); I.append(new[tri] + at); at += len(one)
    return np.concatenate(P), np.concatenate(R), np.concatenate(D), I
def spots(folder):
    pos, rest, down, tris = standing(folder); tri = np.concatenate(tris); mid = np.zeros_like(pos); many = np.zeros(len(pos)); c = pos[tri].mean(1)
    for k in range(3): np.add.at(mid, tri[:, k], c); np.add.at(many, tri[:, k], 1)
    go = mid / many[:, None] - pos; long = np.linalg.norm(go, axis=1); a = np.c_[pos + go * np.minimum(1, 10 * MM / np.maximum(long, 1))[:, None], rest[:, :3]]                     # a little in from the edges, or a corner of the room would lie inside the next wall
    x, z = np.meshgrid((np.arange(FLOOR[0]) + .5) * 12000 / FLOOR[0] - 6000, (np.arange(FLOOR[1]) + .5) * 8000 / FLOOR[1] - 4000); f = np.c_[x.ravel() * MM, np.zeros(x.size), z.ravel() * MM, np.zeros(x.size), np.full(x.size, 16384), np.zeros(x.size)]
    g = np.stack(np.meshgrid(*PROBES, indexing='ij'), -1).reshape(-1, 3) * MM; ways = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]]) * 16384; p = np.c_[np.repeat(g, 6, 0), np.tile(ways, (len(g), 1))]
    return pos, rest, down, tris, np.round(np.concatenate([a, f, p])).astype(np.int64), len(a), len(f)
def mended(E, tri, nor, pos):
    """Corners that lie inside something that stands against them, or in the crack beside it, see little, and would darken the wide faces round them: they take the light of their neighbours in the same plane."""
    a = np.r_[tri, tri[:, [1, 2, 0]], tri[:, [2, 0, 1]]]; a = np.r_[a[:, :2], a[:, 1::-1]]; n = nor / np.maximum(np.linalg.norm(nor, axis=1), 1)[:, None]; a = a[((n[a[:, 0]] * n[a[:, 1]]).sum(1) > .99) & (np.abs(((pos[a[:, 0]] - pos[a[:, 1]]) * n[a[:, 0]]).sum(1)) < 32)]; E = E.copy(); dark = E[:, 1] < 25; wide = np.zeros(len(E)); np.maximum.at(wide, a[:, 0], np.linalg.norm(pos[a[:, 0]] - pos[a[:, 1]], axis=1))
    for _ in range(3):
        most = np.zeros(len(E)); np.maximum.at(most, a[:, 0], E[a[:, 1], 1]); dark |= (E[:, 1] < .8 * most) & (wide > 150 * MM)
    for _ in range(12):
        ok = ~dark[a[:, 1]] & dark[a[:, 0]]; n = np.zeros(len(E)); s = np.zeros_like(E); np.add.at(n, a[ok, 0], 1); np.add.at(s, a[ok, 0], E[a[ok, 1]]); got = n > 0
        if not got.any(): break
        E[got] = s[got] / n[got][:, None]; dark[got] = False
    return E
def lit(folder, n): return np.concatenate([np.fromstring(open(p).read(), np.int64, sep=' ').reshape(-1, 15) for p in sorted(glob.glob(f'{folder}/lit-*.txt'), key=lambda p: int(p.split('-')[-1][:-4]))]).astype(float)
def pack(folder, out):
    from PIL import Image
    pos, rest, down, tris, pts, na, nf = spots(folder); L = lit(folder, len(pts)); assert len(L) == len(pts), (len(L), len(pts)); colours = np.r_[WINDOWS, WINDOWS * GLASS]; look = np.c_[rest[:, 3:9], np.zeros(len(pos))]
    L[:na, 3:] /= 16; E = mended(L[:na, :3] + L[:na, 3:] @ colours / 1024, np.concatenate(tris), rest[:, :3], pos); o = np.zeros((na, 8), np.uint32); o[:, :3] = (pos / 32000).astype(np.float32).view(np.uint32); o[:, 3] = octa(rest[:, :3]); o[:, 4] = coloured(look); o[:, 5] = looked(look) & 0xFFFFFF; o[:, 6] = coloured(E, 8192); o[:, 7] = rest[:, 9].astype(np.uint32) | rest[:, 10].astype(np.uint32) << 8
    key = rest[:, 10] > 0; first = int(np.argmax(key)); meta = dict(cuts=[], first_key=first, floor=FLOOR, probes=[[p[0] / 1000, p[-1] / 1000, len(p)] for p in PROBES]); at = 0
    for t in tris: meta['cuts'].append([at, int(t.size)]); at += t.size
    f = L[na:na + nf]; ind = coloured(f[:, :3], 2048); w = np.round(np.sqrt(np.clip(f[:, 3:] / 1024, 0, 1)) * 255).astype(np.uint8); pr = L[na + nf:, :3].reshape(-1, 6, 3); parts = dict(set=o, tri=np.concatenate(tris).reshape(-1).astype(np.uint32), pressed=((down - pos)[first:] / 32000).astype(np.float32), floor_about=ind, floor_windows=w, probes=pr.astype(np.float32), keys=np.clip(np.fromstring(open(f'{folder}/keys.txt').read(), int, sep=' ') * 255 // 320, 0, 255).astype(np.uint8))
    print('window share on the floor, most', f[:, 3:].max(0).round(), 'about', f[:, :3].mean(0).round(), 'probes', pr.mean((0, 1)).round()); boxed(f'{out}/room.bin', meta, parts); im = Image.new('RGB', (3000, 2000))
    for e in range(16): im.paste(Image.open(f'{folder}/floor-{e}.png').convert('RGB'), (e % 4 * 750, e // 4 * 500))
    im.save(f'{out}/floor.webp', quality=90, method=4)
if __name__ == '__main__':
    if sys.argv[1] == 'points': s = spots(sys.argv[2]); np.savetxt(f'{sys.argv[2]}/points.txt', s[4], '%d'); print('corners', s[5], 'floor', s[6], 'all', len(s[4]), 'triangles', [len(t) for t in s[3]])
    else: pack(*sys.argv[2:4])

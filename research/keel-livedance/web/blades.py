"""Her shoulder blades slide under the skin (keel-athletes' lib/blade). How far that raises a corner is no share of anything: it is worked out afresh in every pose from where the blade is.
A graphics chip that adds up shares of fixed shapes can still draw it, because all the places a blade goes in a dance differ in few ways: here those ways are found, each becomes one more thing that gives, and a page tells how much of each from
the blade's height at a few places (web/blades.js)."""
import numpy as np
SHAPES = 20                                       # of each side; more would be nearer
rise = lambda v, a, b: (lambda t: t * t / 1000 * (3000 - 2 * t) / 1000)(np.clip((v - a) * 1000 / (b - a), 0, 1000))
hump = lambda d, w: (1000 * w * w / (w * w + d * d)) ** 2 / 1000
def beside(x, y, ax, ay, bx, by): dx, dy = bx - ax, by - ay; return ((x - ax) * -dy + (y - ay) * dx) / np.maximum(np.hypot(dx, dy), 1)
def skin(b, e, y):
    """Height, hundredths of a mm, of every blade (rows of nine) at every place."""
    ax, ay, bx, by, cx, cy, dx, dy, up = (b[:, k, None].astype(np.float32) for k in range(9)); e = np.asarray(e, np.float32)[None]; y = np.asarray(y, np.float32)[None]
    inner, under, above = -beside(e, y, ax, ay, bx, by), -beside(e, y, bx, by, cx, cy), -beside(e, y, cx, cy, ax, ay); part = np.maximum(400 - abs(inner - under), 0); out = np.maximum(inner, under) + part * part / 1600
    g = 850 * (1000 - rise(np.maximum(out, above), -280, 90)) / 1000 - 470 * hump(out - 140, 140) / 1000 * (1000 - rise(above, -350, 150)) / 1000 * (1000 - rise(e, 1250, 1600)) / 1000
    return g * .86 - 420 * hump(np.hypot(e - dx, y - dy), 110) / 1000 * up / 1000
def about(b, many=260, seed=5):
    """The blades a dance has, and as many again near them, for the dances people type: moved and turned a little further than those."""
    r = np.random.default_rng(seed); s = b[r.choice(len(b), min(many, len(b)), False)].astype(float); t = b[r.choice(len(b), many)].astype(float); a = r.uniform(-.09, .09, many); mid = t[:, :2].copy(); c, z = np.cos(a), np.sin(a)
    for k in (2, 4, 6): d = t[:, k:k + 2] - mid; t[:, k] = mid[:, 0] + c * d[:, 0] - z * d[:, 1]; t[:, k + 1] = mid[:, 1] + z * d[:, 0] + c * d[:, 1]
    t[:, 0:8:2] += r.uniform(-25, 25, (many, 1)); t[:, 1:8:2] += r.uniform(-40, 40, (many, 1)); t[:, 8] = np.clip(t[:, 8] + r.uniform(-80, 80, many), 0, 1000); return np.concatenate([s, t])
class Ways:
    def __init__(s, told):
        b = told.reshape(-1, 9); s.rest = b[:2].astype(float); s.b = about(b[2:]); e, y = np.meshgrid(np.arange(0, 1700, 40), np.arange(b[:, 3].min() - 700, b[:, 1].max() + 500, 40)); s.e, s.y = e.ravel(), y.ravel()
        zero = skin(s.rest[:1], s.e, s.y); f = skin(s.b, s.e, s.y) - zero; u, d, v = np.linalg.svd(f, full_matrices=False); s.much = u[:, :SHAPES] * d[:SHAPES]; s.much = s.much / np.abs(s.much).max(0) * 1000         # how much of each, up to a thousand
        # Where to ask: one place after another, each where what those before it leave untold is greatest.
        m = np.linalg.lstsq(s.much, f, rcond=None)[0]; left = m.T * d[:SHAPES] ** .5; at = []
        for _ in range(SHAPES * 3):
            i = int(np.argmax((left ** 2).sum(1))); at.append(i); q = left[i] / max(np.linalg.norm(left[i]), 1e-9); left = left - .96 * (left @ q)[:, None] * q
            if len(at) % SHAPES == 0: left = m.T * d[:SHAPES] ** .5; left[at] = 0
        g = f[:, at]; s.at = at; s.by = np.linalg.lstsq(g, s.much, rcond=1e-5)[0].T; s.again = g @ s.by.T
        print(f'shoulder blades: {SHAPES} shapes a side, told from {len(at)} places; {np.percentile(abs(s.again @ m - f), 99) / 100:.3f} mm off for 99 of 100')
    def page(s): return dict(at=[[int(s.e[i]), int(s.y[i])] for i in s.at], by=np.round(s.by, 6).tolist(), rest=[np.round(skin(s.rest[k:k + 1], s.e[s.at], s.y[s.at])[0], 3).tolist() for k in range(2)])
    def gives(s, over, nor):
        """What a piece's corners do in each shape, as the rest of what gives: rows of (corner, place and slope, which shape). over: rows of eight, as lib/blade's OnBlades_ keeps them."""
        o = []
        for side in range(4):
            r = over[over[:, 1] == side]
            for z in range(0, len(r), 4000):
                q = r[z:z + 4000]; e, y, much = q[:, 2], q[:, 3], q[:, 4] / 1048576.; lays = lambda e, y: np.maximum(skin(s.b, e, y), 0) if side > 1 else skin(s.b, e, y); calm = lambda e, y: np.maximum(skin(s.rest[side % 2:side % 2 + 1], e, y), 0) if side > 1 else skin(s.rest[side % 2:side % 2 + 1], e, y)
                # Of every shape there is nothing at rest. What was made without the blades in it, as cloth is, has them put under it for good: the last thing.
                g, g0 = lays(e, y), calm(e, y); one, one0 = lays(e + 20, y) - g, calm(e + 20, y) - g0; two, two0 = lays(e, y + 20) - g, calm(e, y + 20) - g0; f = np.stack([(g - g0) * much, (one - one0) * much, (two - two0) * much], 2)
                still = (g0 - q[:, 5]) * much, (one0 - q[:, 6]) * much, (two0 - q[:, 7]) * much; w = np.linalg.lstsq(s.again, f.reshape(len(s.b), -1), rcond=None)[0].reshape(SHAPES, len(q), 3); n = nor[q[:, 0] // 3] / 16384.
                # In the units of what gives: a place in 1/512 mm and a slope in 1/2^14, for 1024 of a shape.
                for k, (a, b, c, m) in [(side % 2 * SHAPES + k, (*w[k].T, 1.)) for k in range(SHAPES)] + [(SHAPES * 2, (*(x[0] for x in still), 1 / 1024))]: o.append(np.c_[q[:, 0], np.round(n * (a * m * 16384)[:, None]), np.round(np.stack([(side % 2 * 2 - 1) * b, -c, 0 * c], 1) * m * 256 * 1024), np.full(len(q), k)].astype(np.int64))
        return np.concatenate(o) if o else np.zeros((0, 8), np.int64)

#!/usr/bin/env python3
"""Keel people: living. Packs how somebody stands and walks, which programs/alive.cap wrote down as they lived by keel-athletes' rules, small enough for a crowd on a page.

    living.py LIST LIVES OUT        LIST: a number first on each line; LIVES/NUMBER.live from programs/alive.cap. Gives OUT, which web/life.js plays (FORMAT.md)

Nothing is made up here. The pieces are cut where a foot lands, and joined so that no planted foot moves: what differs at a join is given to the foot that is in the air just before it.
What is kept of a moment is how each bone is turned from the one it hangs on. Those hardly ever do what the others don't: MANY sums of them, each person's own, give every moment back to about a millimetre."""
import json, struct, sys
from pathlib import Path
import numpy as np
from told import Text

BONES, FEET = 66, (21, 48)
MANY, CLOSE = 32, 12                                                     # how many sums, and how many of those, the largest, are kept in two bytes and not in one
STAND, GO, SLOW, LEFT, RIGHT, UP = 0, 1, 6, 7, 8, 9                        # the pieces, as programs/living.cap numbers them; 2 to 5 stop a little later than 1, and from 10 on they turn on the spot
GESTURES = 'talks tells shrugs phone folds clasps hip head watch points waves cheers claps photo chin'.split(); FIRST_GESTURE = 40  # what hands do (keel-athletes lib/gestures), in its order
HAND_SUMS, HAND_CLOSE = 16, 6                                             # the same as MANY and CLOSE, for those
LAPS = 7                                                                 # moments that setting off goes on beside the stride, for the page to go from one to the other
WHOLE_ = np.array([32767.] * CLOSE + [127.] * (MANY - CLOSE))
BEATS = 28                                                               # moments kept of one stride
TO_PAGE = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float)             # the page has x backwards, y up and z to their left

# ---- reading ----
class Piece:
    """bones: for each moment and bone three rows of four, mm; root: for each moment where they are and which way they face: x, z, and degrees to the left."""
    def __init__(self, bones, root, ms): self.bones, self.root, self.ms = np.array(bones), np.array(root), ms
    def __len__(self): return len(self.bones)
    def cut(self, a, b): return Piece(self.bones[a:b].copy(), self.root[a:b].copy(), self.ms)
def lives(path):
    t = Text(path); assert t.named(b'KFG1'); got = {}
    while what := t.whole(1):
        if what == 7: tall = t.whole(2); joints = np.array([[t.whole(3) - 8388608 for _ in range(3)] for _ in range(BONES)]) / 32.; continue
        assert what == 6; k = t.whole(1); x, z = t.whole(3) - 1048576, t.whole(3) - 1048576; face = t.whole(2) / 10; ms = t.whole(1); m = t.many([4] * 12, BONES) - 2 ** 31
        got.setdefault(k, []).append((np.concatenate([m[:, :9].reshape(BONES, 3, 3) / 2 ** 20, (m[:, 9:] / 8192.)[:, :, None]], 2), (x, z, face), ms))
    return tall, joints, {k: Piece([a for a, _, _ in l], np.stack([[r[0] for _, r, _ in l], [r[1] for _, r, _ in l], np.degrees(np.unwrap(np.radians([r[2] for _, r, _ in l])))], 1), l[0][2]) for k, l in got.items()}

# ---- places ----
def turned(deg): a = np.radians(deg); return np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
def moved(bones, by):
    """The same, by a turn to the left about nothing and then a shift: (x, z, degrees)."""
    o = turned(by[2]) @ bones; o[..., 0, 3] += by[0]; o[..., 1, 3] += 0; o[..., 2, 3] += by[1]; return o
def after(a, b): p = turned(a[2]) @ [b[0], 0, b[1]]; return np.array([p[0] + a[0], p[2] + a[1], a[2] + b[2]])
def undone(a): p = turned(-a[2]) @ [-a[0], 0, -a[1]]; return np.array([p[0], p[2], -a[2]])
def under(tall): return np.array([[tall * .145, 50, 0], [-tall * .145, 50, 0]])
class Feet:
    def __init__(self, tall): self.at_rest = under(tall)
    def place(self, bones, s):
        """Where a foot is and which way it points, as a shift and a turn from how it is at rest."""
        m = bones[FEET[s]]; f = m[:, :3] @ [0, 0, 1]; p = m[:, :3] @ self.at_rest[s] + m[:, 3]; return np.array([p[0], p[2], np.degrees(np.arctan2(f[0], f[2]))])
    def down(self, c):
        """For each moment and foot whether it stands, short slips and touches left out."""
        p = np.array([[self.place(b, s)[:2] for s in (0, 1)] for b in c.bones]); v = np.linalg.norm(np.diff(p, axis=0, append=p[-1:]), axis=2) * 1000 / c.ms; d = v < 75
        for s in (0, 1):
            for want, most in ((True, 3), (False, 3)):
                i = 0
                while i < len(d):
                    j = i
                    while j < len(d) and d[j, s] == d[i, s]: j += 1
                    if d[i, s] != want and j - i < most and i > 0 and j < len(d): d[i:j, s] = want
                    i = j
        return d
    def lands(self, d, s): return [i for i in range(1, len(d)) if d[i, s] and not d[i - 1, s]]
def easing(n): t = np.linspace(0, 1, n); return t * t * (3 - 2 * t)

def ends_as(c, at, pose, over):
    """From `over` moments before `at` they come to be, at `at`, as in `pose`, and what is after keeps what that took."""
    ramp = np.zeros(len(c)); ramp[at - over:at + 1] = easing(over + 1); ramp[at:] = 1; c.bones = c.bones + ramp[:, None, None, None] * (pose - c.bones[at])
def onto(feet, s, pose, there): """What takes foot s of `pose` onto where it is in `there`."""; return after(feet.place(there, s), undone(feet.place(pose, s)))
def roots(c, first, last):
    """Where they are goes from `first` to `last`, by the way their weight went."""
    r = easing(len(c))[:, None]; c.root = c.root + (first - c.root[0]) * (1 - r) + (last - c.root[-1]) * r

# ---- one person ----
def alive(got, tall, name):
    feet = Feet(tall); still = got[STAND]; stood = still.bones[0]; mid = (feet.place(stood, 0)[:2] + feet.place(stood, 1)[:2]) / 2; home = np.array([*mid, 0.]); walks, pieces = {}, {}
    # A stride, from one landing of the left foot to the next, that goes round and round.
    def stride(k, before, after_=38):
        c = got[k]; l = [i for i in feet.lands(feet.down(c), 0) if after_ < i <= before]
        # Whichever comes back most nearly to where it began, both feet and all.
        def out(a, b): return np.abs(moved(c.bones[a - 8:a + 1], onto(feet, 0, c.bones[a], c.bones[b])) - c.bones[b - 8:b + 1])[..., 3].max()
        a, b = min(zip(l, l[1:]), key=lambda p: out(*p)); by = onto(feet, 0, c.bones[a], c.bones[b]); w = c.cut(a, b + 1); ends_as(w, b - a, moved(c.bones[a], by), 9); w.root[-1] = after(by, c.root[a]); w.root[-1, 2] += 360 * round((c.root[b, 2] - w.root[-1, 2]) / 360); w.lands_right = next(i - a for i in feet.lands(feet.down(c), 1) if i > a); return w
    for k, *when in ((GO, 6400 // 40 + 1), (SLOW, 9999), (LEFT, 9999, 80), (RIGHT, 9999, 80)): walks[k] = stride(k, *when)         # they begin to bend after two seconds
    walk = walks[GO]
    # Setting off, from a stand to where the stride begins.
    c = got[GO]; l = [i for i in feet.lands(feet.down(c), 0) if i * 40 >= 1500][0]; go = c.cut(0, l + LAPS + 1); roots(go, home, go.root[-1].copy()); pieces['go'] = go
    # Coming to a stand, from either foot landing; the last foot to move puts itself where it belongs.
    def to_a_stand(c):
        d = feet.down(c); at, s = max((max(feet.lands(d, s), default=0), s) for s in (0, 1)); up = at
        while not d[up - 1, s]: up -= 1
        by = onto(feet, 1 - s, stood, c.bones[-1]); end = moved(stood, by); ramp = np.zeros(len(c)); ramp[up:at + 1] = easing(at + 1 - up); ramp[at:] = 1; c.bones = c.bones + ramp[:, None, None, None] * (end - c.bones[-1]); return after(by, home)
    best = {}
    for k in range(GO, SLOW):
        c = got[k]; d = feet.down(c); at, s = min((i, s) for s in (0, 1) for i in feet.lands(d, s) if i >= 160 + (k - GO) * 4); from_ = walk.lands_right if s else 0
        off = np.linalg.norm(feet.place(moved(walk.bones[from_], onto(feet, s, walk.bones[from_], c.bones[at])), 1 - s)[:2] - feet.place(c.bones[at], 1 - s)[:2])
        if s not in best or off < best[s][0]: best[s] = off, k, at
    for s, (off, k, at) in best.items(): halt = got[k].cut(at, len(got[k])); last = to_a_stand(halt); last[2] += 360 * round((halt.root[-1, 2] - last[2]) / 360); roots(halt, halt.root[0].copy(), last); pieces['stop_' + 'lr'[s]] = halt
    assert 'stop_l' in pieces and 'stop_r' in pieces, f'{name}: both stops are from the same foot'
    turns = []
    for k in sorted(got):
        if k < UP or k >= FIRST_GESTURE: continue
        c = got[k]; last = to_a_stand(c); last[2] += 360 * round((c.root[-1, 2] - last[2]) / 360); roots(c, home, last)
        if k == UP: pieces['up'] = c
        else: turns.append((round(float(last[2]), 1), c))
    # Standing for a while, over and over: the last of it becomes the first.
    n = len(still); over = 15; ramp = easing(over)[:, None, None, None]; still.bones[n - over:] = still.bones[n - over:] * (1 - ramp) + still.bones[:over] * ramp; still = still.cut(over - 1, n - 1); still = Piece(still.bones[::2], still.root[::2], still.ms * 2); still.root[:] = home; return still, walks, pieces, turns
# ---- bones hung on one another ----
def hangs():
    """What each bone hangs on; -2 for those that are no bones but lie at a joint, half way between the two there."""
    on = [-1, *range(9)] + [0] * 56
    for s in (0, 1):
        o = 10 + 27 * s
        for k, v in ((0, -2), (1, 2), (2, -2), (3, o + 1), (4, -2), (5, o + 3), (6, -2), (7, 0), (8, -2), (9, o + 7), (10, -2), (11, o + 9)): on[o + k] = v
        for f in range(15): on[o + 12 + f] = o + 5 if f % 3 == 0 else o + 11 + f
        on[64 + s] = o + 11
    return on
ON = hangs(); TURNS = [b for b in range(BONES) if ON[b] != -2]; SLIDES = [0, 9, 11, 38]          # those that also shift: they themselves, the head as the neck gives, and the arms with the shoulder blades
def as_turns(m):
    """From bones (moments, bones, 3, 4; each told from its own beginning) to turns, as an axis times how far round, and then the shifts."""
    from scipy.spatial.transform import Rotation as R
    r = np.zeros(m.shape[:2] + (3, 3)); r[:, TURNS] = R.from_matrix(m[:, TURNS, :, :3].reshape(-1, 3, 3)).as_matrix().reshape(len(m), -1, 3, 3); o = []
    for b in TURNS: o.append(R.from_matrix(r[:, b] if b == 0 else np.einsum('fji,fjk->fik', r[:, ON[b]], r[:, b])).as_rotvec())
    for b in SLIDES: o.append(m[:, b, :, 3] if b == 0 else np.einsum('fji,fj->fi', r[:, ON[b]], m[:, b, :, 3] - m[:, ON[b], :, 3]))
    return np.concatenate(o, 1)
def as_bones(q, joints):
    """And back, as web/life.js does it; those at the joints are left out."""
    from scipy.spatial.transform import Rotation as R
    m = np.zeros((len(q), BONES, 3, 4)); slid = {b: q[:, len(TURNS) * 3 + 3 * i:][:, :3] for i, b in enumerate(SLIDES)}
    for i, b in enumerate(TURNS):
        t = R.from_rotvec(q[:, i * 3:i * 3 + 3]).as_matrix()
        if b == 0: m[:, 0, :, :3], m[:, 0, :, 3] = t, slid[0]; continue
        u = m[:, ON[b]]; m[:, b, :, :3] = u[..., :3] @ t; m[:, b, :, 3] = u[..., 3] + np.einsum('fij,fj->fi', u[..., :3], slid[b] if b in slid else np.tile(joints[b] - joints[ON[b]], (len(q), 1)))
    return m
def beats(w):
    """A stride in so many moments, whatever it took, with the right foot landing half way in all of them, so that one can become another."""
    r, h = w.lands_right, BEATS // 2; at = np.concatenate([np.linspace(0, r, h + 1), np.linspace(r, len(w) - 1, BEATS - h + 1)[1:]]); i = np.minimum(at.astype(int), len(w) - 2); f = at - i; o = Piece(w.bones[i] * (1 - f)[:, None, None, None] + w.bones[i + 1] * f[:, None, None, None], w.root[i] * (1 - f)[:, None] + w.root[i + 1] * f[:, None], (len(w) - 1) * w.ms / BEATS); return o

ARMS_ = [i for i, b in enumerate(TURNS) if b >= 10 and (b - 10) % 27 not in range(6, 12) and b < 64]; HANDS = [i * 3 + k for i in ARMS_ for k in range(3)] + [len(TURNS) * 3 + SLIDES.index(b) * 3 + k for b in (11, 38) for k in range(3)]
def gestures(got, joints, near):
    """What the arms do, from the chest outwards, with how far down the head goes for it; as bytes, and what the pieces are. near: how they stand, so that every turn is told the same way round as there."""
    rows, about, first = [], [], 0; down = []
    for k, name in enumerate(GESTURES):
        c = got[FIRST_GESTURE + k]; X = np.concatenate([TO_PAGE @ c.bones[..., :3] @ TO_PAGE.T, (TO_PAGE @ c.bones[..., 3:]) / 1000], 3); X[..., 3] += np.einsum('fbij,bj->fbi', X[..., :3], joints); t = as_turns(X); was = near
        for f in range(len(t)):
            for i in ARMS_:
                v = t[f, i * 3:i * 3 + 3]; a = np.linalg.norm(v)
                if a > 1e-6: v[:] = min((v, v * (1 - 2 * np.pi / a)), key=lambda q: np.linalg.norm(q - was[i * 3:i * 3 + 3]))
            was = t[f]
        part = c.root[:, 1]; held = np.flatnonzero(part == 1); about.append([name, len(t), c.ms, int(held[0]) - 1 if len(held) else 0, int(held[-1]) if len(held) else 0]); rows.append(t[:, HANDS]); down.append(c.root[:, 0] / 10); first += len(t)
    T, down = np.concatenate(rows), np.concatenate(down); mean = T.mean(0); lever = np.array([1.] * len(HANDS)); n = len(ARMS_) // 2
    for s in (0, 1):
        for j in range(3, n): lever[(s * n + j) * 3:][:3] = .08
    U, S, V = np.linalg.svd((T - mean) * lever, full_matrices=False); k = HAND_SUMS; much = U[:, :k] * S[:k]; ways = V[:k] / lever; top = np.abs(much).max(0); much, ways = much / top, ways * top[:, None]; most = np.abs(ways).max(); ways = np.round(ways / most * 32767); q = np.round(much * np.array([32767.] * HAND_CLOSE + [127.] * (k - HAND_CLOSE))).astype(np.int64)
    out = np.degrees(np.abs((q / np.array([32767.] * HAND_CLOSE + [127.] * (k - HAND_CLOSE))) @ ways * most / 32767 + mean - T)[:, [s * n * 3 + j for s in (0, 1) for j in range(9)]]).max()
    b = np.concatenate([[most / 32767], mean]).astype('<f4').tobytes() + ways.astype('<i2').tobytes() + q[:, :HAND_CLOSE].astype('<i2').tobytes() + np.concatenate([q[:, HAND_CLOSE:], np.round(down * 2).clip(-127, 127).astype(np.int64)[:, None]], 1).astype('i1').tobytes(); return b, about, out

def main(list_, folder, out):
    index, blobs, at = [], [], 0
    for line in list_.read_text().split('\n'):
        n = (line.split() or [''])[0]
        if not n.isdigit() or not (folder / f'{n}.live').exists(): continue
        tall, joints, got = lives(folder / f'{n}.live'); joints = joints @ TO_PAGE.T / 1000; still, walks, pieces, turns = alive(got, tall, n)
        parts = [('stand', still)] + [(k, beats(walks[w])) for k, w in (('walk', GO), ('slow', SLOW), ('left', LEFT), ('right', RIGHT))] + list(pieces.items()) + [(f'turn {a}', c) for a, c in turns]
        # As they are from where they themselves are, in the page's directions, metres.
        rows, steps, about = [], [], []
        for name, c in parts:
            for b, r in zip(c.bones, c.root): m = moved(b, undone(r)); m = np.concatenate([TO_PAGE @ m[:, :, :3] @ TO_PAGE.T, (TO_PAGE @ m[:, :, 3:]) / 1000], 2); rows.append(m.ravel())
            r = [after(undone(a), b) for a, b in zip(c.root[:-1], c.root[1:])] + [np.zeros(3)]; steps += [(a[1] / 1000, a[0] / 1000, a[2]) for a in r]; about.append([name, len(c), round(c.ms, 2)])
        X = np.array(rows).reshape(-1, BONES, 3, 4); steps = np.array(steps); X[..., 3] += np.einsum('fbij,bj->fbi', X[..., :3], joints); T = as_turns(X); mean = T.mean(0)
        # A turn matters by how much hangs on it, and most of all where a foot does.
        lever = np.array([.2] * (len(TURNS) * 3) + [1.] * (len(SLIDES) * 3))
        for b, w in ((0, 1.5), (1, .5), (2, .5), (17, 2.), (44, 2.), (19, 1.2), (46, 1.2), (21, .3), (48, .3), (11, .5), (38, .5), (13, .3), (40, .3)): lever[TURNS.index(b) * 3:][:3] = w
        lever[len(TURNS) * 3:][:3] = 3; U, S, V = np.linalg.svd((T - mean) * lever, full_matrices=False); k = MANY; much = U[:, :k] * S[:k]; ways = V[:k] / lever; top = np.abs(much).max(0); much, ways = much / top, ways * top[:, None]
        q = np.round(much * WHOLE_).astype(np.int64); e = (as_bones(mean + (q / WHOLE_) @ ways, joints) - X)[:, TURNS]; reach = np.sqrt((e[..., 3] ** 2).sum(-1)) + np.sqrt((e[..., :3] ** 2).sum((-1, -2))) * .1; soles = [TURNS.index(b) for b in FEET]
        print(n, len(X), 'moments; out by at most, mm: feet %.1f, all %.1f, mostly %.2f' % (reach[:, soles].max() * 1000, reach.max() * 1000, reach.mean() * 1000), [a[0] for a in about if 'turn' in a[0]], 'stride %.3f m' % steps[len(still):len(still) + BEATS, 0].sum(), flush=True)
        b = np.concatenate([joints.ravel(), mean, ways.ravel()]).astype('<f4').tobytes() + (steps * [32000, 32000, 1000]).round().astype('<i2').tobytes() + b''.join(np.diff(a, axis=0, prepend=a[:1] * 0).astype(t).tobytes() for a, t in ((q[:, :CLOSE], '<i2'), (q[:, CLOSE:], 'i1'))); b += b'\0' * (-len(b) % 4); hands, does, off = gestures(got, joints, T[0]); print('   gestures: arms out by at most %.1f degrees,' % off, len(hands), 'bytes'); index.append(dict(of=n, at=at, n=len(X), pieces=about, hands=at + len(b), gestures=does)); b += hands; b += b'\0' * (-len(b) % 4); blobs.append(b); at += len(b)
    head = json.dumps(dict(version=2, many=MANY, close=CLOSE, hand_sums=HAND_SUMS, hand_close=HAND_CLOSE, laps=LAPS, bones=BONES, people=index), separators=(',', ':')).encode(); head += b' ' * (-len(head) % 4); out.write_bytes(b'KLL1' + struct.pack('<I', len(head)) + head + b''.join(blobs)); print(len(index), 'people,', out.stat().st_size, 'bytes')
if __name__ == '__main__': main(*map(Path, sys.argv[1:4]))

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
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from fans import SHOWN, pose_at, read
from horses import fewer, folded

WANT = [160, 3600, 1500, 900, 3000]                    # triangles: eyes, face, the rest of the skin, hair, clothes and shoes
CLOTH, SKIN, HAIR, SHOE, EYE, LOCK, HARD = range(7)


def light(path):
    b = open(path, 'rb').read()
    assert b[:4] == b'KLP1'
    n = struct.unpack_from('<I', b, 4)[0]
    h = json.loads(b[8:8 + n])
    at, corners, tris = 8 + n, h['corners'], h['triangles']
    raw = np.frombuffer(b, np.uint8, max(corners) * h['stride'], at).reshape(-1, h['stride'])
    at += max(corners) * h['stride']
    # every size draws on the same corners. The largest is for the face and the clothes, which have gaps in the next where one lies on another; the next for the rest
    fine, t = (np.frombuffer(b, '<u2', tris[k] * 3, at + sum(tris[k + 1:]) * 6).reshape(-1, 3).astype(np.int64) for k in (0, 1))
    worn = lambda f: np.isin(raw[f[:, 0], 6] & 127, (CLOTH, HARD))
    t = np.concatenate([t[~worn(t)], fine[worn(fine)]])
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


def dotted(p, cloth):
    """Places all over some triangles, half a centimetre apart or so, and which triangle each is on."""
    a, b, c = (p[cloth[:, k]] for k in range(3))
    many = np.ceil(np.sqrt(np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2) / 5).astype(int).clip(1, 40) ** 2
    which = np.repeat(np.arange(len(cloth)), many)
    rng = np.random.default_rng(7)
    u, v = rng.random((2, len(which)))
    over = u + v > 1
    u[over], v[over] = 1 - u[over], 1 - v[over]
    return a[which] + u[:, None] * (b - a)[which] + v[:, None] * (c - a)[which], which


def beneath(p, n, t, cloth, near_by=7):
    """Which corners are covered: there is cloth within 45 mm straight out from them. p, mm; n, the way each faces; cloth, triangles."""
    spots, _ = dotted(p, cloth)
    hidden, tree = np.zeros(len(p), bool), cKDTree(spots)
    who = np.unique(t)
    m = n[who] / np.maximum(np.linalg.norm(n[who], axis=1), 1e-6)[:, None]
    for out in range(-24, 46, 6):                      # from behind too, where the body has come through
        near, _ = tree.query(p[who] + m * out, distance_upper_bound=near_by)
        hidden[who[np.isfinite(near)]] = True
    return hidden


def over(p, n, who, cloth, clear=9.):
    """Hair that hangs to the shoulders lies on the clothes and not in them: moves the corners `who` out to `clear` mm from the cloth they are in."""
    spots, which = dotted(p, cloth)
    away, near = cKDTree(spots).query(p[who], distance_upper_bound=60)
    who, near = who[np.isfinite(away)], near[np.isfinite(away)]
    out = n[cloth[which[near]]].mean(1)
    out /= np.maximum(np.linalg.norm(out, axis=1), 1e-6)[:, None]
    p[who] += out * np.maximum(clear - ((p[who] - spots[near]) * out).sum(1), 0)[:, None]


def slits(p, t):
    """Triangles that sew up slits in clothes. Light people leave out cloth that lies under what the body wears, and lose a strip of it along the edge. A neck, a sleeve and a hem are open and wide, and stay so."""
    _, first, same = np.unique(np.round(p), axis=0, return_index=True, return_inverse=True)
    q = same.ravel()[t]
    q = q[(q[:, 0] != q[:, 1]) & (q[:, 1] != q[:, 2]) & (q[:, 2] != q[:, 0])]
    sides = {(a, b) for f in q.tolist() for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0]))}
    after = {}
    for a, b in sides:
        if (b, a) not in sides:
            after.setdefault(b, []).append(a)              # the way round that a triangle on the other side of the edge would take
    sewn = []
    while after:
        path, at = [], {}
        a = next(iter(after))
        while a in after or a in at:
            if a in at:                                    # back where it has been: a loop is closed
                loop = path[at[a]:]
                del path[at[a]:]
                for x in loop:
                    at.pop(x)
                e = p[first[loop]]
                round_ = np.linalg.norm(e - np.roll(e, 1, axis=0), axis=1).sum()
                wide = np.linalg.norm(np.cross(e - e.mean(0), np.roll(e, -1, axis=0) - e.mean(0)).sum(0)) / 2
                if len(loop) > 2 and round_ < 900 and wide < .035 * round_ ** 2:
                    far = np.argmax(np.linalg.norm(e - e.mean(0), axis=1))
                    loop = loop[far:] + loop[:far]
                    i, j = 0, len(loop) - 1                # up both sides of the slit from one end, by the shorter stitch each time
                    e = p[first[loop]]
                    while j - i > 1:
                        if j - i == 2 or np.linalg.norm(e[i + 1] - e[j]) < np.linalg.norm(e[i] - e[j - 1]):
                            sewn.append((loop[i], loop[i + 1], loop[j]))
                            i += 1
                        else:
                            sewn.append((loop[i], loop[j - 1], loop[j]))
                            j -= 1
                if a not in after:
                    break
            at[a] = len(path)
            path.append(a)
            a, spent = after[a].pop(), a
            if not after[spent]:
                del after[spent]
    return first[np.array(sewn, int).reshape(-1, 3)]


def joint(moves, a, b, near):
    """Where bone a turns on bone b in somebody standing at rest, mm: the one place that both carry alike in every pose. near: where to look along a hinge, on which every place is."""
    one, two = (np.concatenate([(m[k, :9].reshape(3, 3) / 2**20)[None] for m in moves[::3]]) for k in (a, b))
    off = (moves[::3, b, 9:] - moves[::3, a, 9:]) / 8192.
    return np.linalg.lstsq(np.concatenate([(one - two).reshape(-1, 3), np.eye(3) * .05]), np.concatenate([off.ravel(), near * .05]), rcond=None)[0]


def sleeved(p, bone, share, who, moves, size):
    """Sleeves are sewn on arms held out and hang wide beneath them, so that on an arm that goes up they would stand open like a funnel. Draws the corners `who` in towards their own arm."""
    p = p.copy()
    for side in (10, 37):                              # shoulder, upper arm, elbow, forearm, wrist, palm
        top = joint(moves, side, side + 1, np.zeros(3))
        wrist = joint(moves, side + 3, side + 5, np.zeros(3))
        elbow = joint(moves, side + 1, side + 3, (top + wrist) / 2)
        a, b, c = (x * size for x in (top, elbow, wrist))
        c = c + (c - b) * .3                           # a cuff can hang past the wrist
        mine = who[np.where((bone[who] > side) & (bone[who] < side + 6), share[who], 0).sum(1) > .5 * share[who].sum(1)]
        q, best = p[mine], np.full(len(mine), 1e9)
        axis, wide = np.zeros((len(mine), 3)), np.zeros(len(mine))
        for u, v, from_, to in ((a, b, 95., 66.), (b, c, 66., 47.)):
            k = np.clip((q - u) @ (v - u) / ((v - u) @ (v - u)), 0, 1)
            at = u + k[:, None] * (v - u)
            far = np.linalg.norm(q - at, axis=1)
            nearer = far < best
            best[nearer], axis[nearer], wide[nearer] = far[nearer], at[nearer], (from_ + (to - from_) * k)[nearer]
        wide *= size
        p[mine] = axis + (q - axis) * np.where(best > wide, (wide + (best - wide) * .25) / np.maximum(best, 1), 1)[:, None]
    return p


def garments(p, t):
    """Which piece of clothing each triangle belongs to: those that share a place are one."""
    _, same = np.unique(np.round(p), axis=0, return_inverse=True)
    q = same.ravel()[t]
    pairs = np.concatenate([q[:, :2], q[:, 1:]])
    _, piece = connected_components(coo_matrix((np.ones(len(pairs)), pairs.T), shape=(q.max() + 1,) * 2), False)
    return piece[q[:, 0]]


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
        cloth = t[kind[t[:, 0]] == CLOTH]
        sewn = slits(place / 32., cloth[place[cloth][:, :, 1].max(1) / 32 < most - 100])
        t = np.concatenate([t, sewn])
        place = sleeved(place / 32., bone, share, np.unique(t[kind[t[:, 0]] == CLOTH]), moves.astype(float), size) * 32
        # What clothes cover becomes a lining of the same cloth: with so few triangles skin would come through them, and where the cloth itself dips under the skin there would be a hole.
        # A triangle at the edge of a sleeve or a collar stays skin, and so does the face.
        skin, cloth = t[kind[t[:, 0]] == SKIN], t[kind[t[:, 0]] == CLOTH]
        # (Cloth that was left out because it lay under the skin leaves slits up to four centimetres wide.)
        hid = beneath(place / 32., slope, skin, cloth, 22)
        hidden = lambda f: (kind[f[:, 0]] == SKIN) & hid[f].all(1) & (place[f][:, :, 1].max(1) / 32 < most - 190)
        fine, lined, t = fine[~hidden(fine)], t[hidden(t)], t[~hidden(t)]
        spots, which = dotted(place / 32., cloth)
        used, lined = np.unique(lined, return_inverse=True)
        dye = rgb[cloth[which[cKDTree(spots).query(place[used] / 32.)[1]], 1]]
        lined = lined.reshape(-1, 3) + len(place)
        place, slope, bone, share = (np.concatenate([a, a[used]]) for a in (place, slope, bone, share))
        rgb, kind = np.concatenate([rgb, dye]), np.concatenate([kind, np.full(len(used), CLOTH)])
        # a head has the colour of its hair where hair lies on it: so few locks do not hide all of it
        hair, scalp = t[np.isin(kind[t[:, 0]], (HAIR, LOCK))], np.concatenate([f[kind[f[:, 0]] == SKIN] for f in (t, fine)])
        if len(hair):
            under = np.nonzero(beneath(place / 32., slope, scalp[place[scalp][:, :, 1].min(1) / 32 > most - 235], hair, 6))[0]
            spots, which = dotted(place / 32., hair)
            rgb[under] = rgb[hair[which[cKDTree(spots).query(place[under] / 32.)[1]], 0]]
        what, head = parts(fine, 275)                       # an inch further down than where the rest leaves off, so that there is no gap
        some = [fine[what == EYE], fine[(what == SKIN) & head]]
        what, head = parts(t, 250)
        keep = np.ones(len(t), bool)
        long_, mm = np.unique(t[np.isin(what, (HAIR, LOCK))]), place / 32.
        long_ = long_[mm[long_, 1] < most - 235]
        if len(long_):
            over(mm, slope, long_, t[(what == CLOTH) & ~head])
            place = mm * 32
        worn = np.nonzero(what == CLOTH)[0]
        piece = garments(place / 32., t[worn])
        for one in np.unique(piece):
            mine, corners = t[worn[piece == one]], np.unique(t[worn[piece == one]])
            # so is what is worn under something else
            if len(mine) < np.bincount(piece).max() and place[corners][:, 1].max() / 32 < most - 200:        # not a hat's band
                gone = beneath(place / 32., slope, mine, t[worn[piece != one]])
                keep[worn[piece == one]] = ~gone[mine].all(1)
            # A corner on a seam can take its colour from beside its patch of the picture. In a plain garment it is given the garment's own,
            # and the small shadows of the weave and creases, too far apart to be seen as those from here, are held to a third.
            plain = np.median(rgb[corners], axis=0)
            off = np.abs(rgb[corners] - plain).max(1) > 45
            if off.mean() < .2:
                rgb[corners[off]] = plain
                rgb[corners] = plain + (rgb[corners] - plain) / 3
        t, what, head = t[keep], what[keep], head[keep]
        some += [t[(what == SKIN) & ~head], t[np.isin(what, (HAIR, LOCK))], t[~np.isin(what, (EYE, SKIN, HAIR, LOCK))]]
        t = np.concatenate([fewer(place / 32000., look, [.1, .1, .1, .3, .3, .3, .3], f, want, False, 1) for f, want in zip(some + [lined], WANT + [700]) if len(f)])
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
        print(path.split('/')[-1], len(sewn), 'sewn', 'woman' if woman else 'man', len(used), 'corners', len(t), 'triangles', moves.shape, round(size, 3), (q.min(0) / 32).round(), (q.max(0) / 32).round())
    top = json.dumps(index, separators=(',', ':')).encode()
    top += b' ' * (-(len(top) + 1) % 4) + b'\n'
    open(out, 'wb').write(top + blob)
    print(len(top) + len(blob))

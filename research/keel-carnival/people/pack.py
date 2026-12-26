#!/usr/bin/env python3
"""Between people/visitors.sh's programs.   pack.py table FOLDER        what floss_down.cap printed, as Capstan for visitors.cap: a frame to every seven numbers (what is going on, both wrists),
                                            and eighteen joints to every moment of a stride
                                            pack.py page FOLDER PAGE    people.bin, faces.webp and hands.json for the page
The figures come from keel-rail's web/people.py, which makes three sizes of each; here they get two bones more, their hands, so that a wrist can bend. hands.json: for each of the eight and each pose, where
floss on a stick has its middle, which way the stick points, and where the other hand would have a tuft; at which moments of a bite and of a tuft the floss comes away; and how long everybody's stride is."""
import gzip, importlib.util, json, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

KIND = dict(rest=0, bite=1, tuft=2, carried=3)
def meals(folder, who):
    """(what, ms, when it comes away, wrists right and left, food, tuft, has one, hands' frames right and left, stick's way), and the hands' frames of the figure at rest"""
    frames, hang = [], None
    for l in open(folder / f'floss{who}.txt'):
        w = l.split()
        if w and w[0] == 'hang': hang = np.array(w[1:], float).reshape(2, 3, 3) / 16384
        if w and w[0] in KIND and len(w) == 37: v = np.array(w[1:], float); frames.append((w[0], v[0], v[1], v[2:8].reshape(2, 3), v[8:11], v[11:14], v[14], v[15:33].reshape(2, 3, 3) / 16384, v[33:36] / 16384))
    frames.sort(key=lambda f: KIND[f[0]]); return frames, hang

def table(folder):
    print('// Made by people/pack.py from what keel-eating worked out for each of the eight; not to be edited.\nexport List<int> meal_table(int who){\n    List<int> l=new List<int>();')
    for who in range(8): print(f'    if(who=={who}){{' + ''.join(f'l.push({KIND[f[0]]});' + ''.join(f'l.push({int(v)});' for v in f[3].ravel()) for f in meals(folder, who)[0] if f[0] != 'carried') + '}')
    print('    return l;}\nexport List<int> walk_table(int who){\n    List<int> l=new List<int>();')
    for who in range(8): print(f'    if(who=={who}){{' + ''.join(f'l.push({v});' for what in ('walk', 'carry') for l in open(folder / f'floss{who}.txt') if l.startswith(what + ' ') for v in l.split()[2:]) + '}')
    print('    return l;}')

FACE = (256, 330)                # the picture of a face, seen from in front: from 1725 mm up down to 1505, and 85 mm to either side; web/shaders.js reads it by the same figures
def face(rows, eyes):
    """What a few thousand corners are too few to carry: brows, lips, stubble and freckles, drawn from the full figure as colour alone. The last channel says where the picture holds: skin that looks forward, below the hair."""
    mat = rows[:, 0]; c = rows[:, 1:].reshape(-1, 3, 8); p = c[:, :, :3] / 40.; mid = p.mean(1); ball = np.isin(c[:, 0, 7], eyes) & (mat == 32); near = (mid[:, 0] < -25) & (mid[:, 1] > 1500) & (mid[:, 1] < 1730) & (np.abs(mid[:, 2]) < 90)
    skin = near & (mat == 32) & ~ball; level = mid[ball & near, 1].mean(); hair = near & (mat == 21) & (mid[:, 1] < level + 34) & (np.linalg.norm(p - np.roll(p, 1, 1), axis=2).min(1) < 1.2);        # single hairs, and not a lock that hangs over the forehead
    hair[hair] = cKDTree(p[skin].reshape(-1, 3)).query(mid[hair])[0] < 6
    W, H = FACE; deep = np.full((H, W), 1e9); pic = np.zeros((H, W, 4)); a = np.stack([(p[:, :, 2] + 85) * W / 170, (1725 - p[:, :, 1]) * H / 220, p[:, :, 0]], -1); hue = c[:, :, 7]; hue = np.stack([hue >> 16 & 255, hue >> 8 & 255, hue & 255], -1).astype(float)
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); ahead = np.abs(n[:, 0]) / np.maximum(np.linalg.norm(n, axis=1), 1e-9)
    for i in np.flatnonzero(skin | hair):
        t = a[i]; x0, y0 = np.maximum(np.floor(t[:, :2].min(0) - .5).astype(int), 0); x1, y1 = np.minimum(np.ceil(t[:, :2].max(0) - .5).astype(int), (W - 1, H - 1)); u, v = t[1] - t[0], t[2] - t[0]; d = u[0] * v[1] - v[0] * u[1]
        if x1 < x0 or y1 < y0 or abs(d) < 1e-9: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5 - t[0, 0], np.arange(y0, y1 + 1) + .5 - t[0, 1]); j, k = (X * v[1] - v[0] * Y) / d, (u[0] * Y - X * u[1]) / d; z = t[0, 2] + u[2] * j + v[2] * k - 2.5 * hair[i]; part = deep[y0:y1 + 1, x0:x1 + 1]; m = (j >= -.02) & (k >= -.02) & (j + k <= 1.02) & (z < part)
        if m.any(): part[m] = z[m]; pic[y0:y1 + 1, x0:x1 + 1][m] = [*hue[i].mean(0), 255 if hair[i] else 255 * np.clip((ahead[i] - .2) / .3, 0, 1)]
    seen_ = deep < 1e8; at = ndimage.distance_transform_edt(~seen_, return_distances=False, return_indices=True); hold = ndimage.gaussian_filter(np.where(seen_, pic[:, :, 3], 0) / 255, 3.); high = 1725 - (np.arange(H) + .5) * 220 / H; hold *= np.clip((level + 52 - high) / 14, 0, 1)[:, None] * np.clip((high - 1512) / 14, 0, 1)[:, None]
    pic = pic[at[0], at[1]]; pic[:, :, 3] = 255 * hold; return np.clip(pic, 0, 255).astype(np.uint8)

def behind(q, n, bone, rgb, stuff, f):
    """Skin a little way in behind a face and its neck. A face is made of patches that do not quite meet, and a neck ends just above its collar: through those cracks one should see skin, not sky."""
    m = (stuff == 29) & (q[:, 1] > 1475); use = f[m[f].all(1)]; here = np.unique(use); eyes = q[stuff == 32]; cell = 7.; _, first, back = np.unique(np.floor(q[here] / cell).astype(int), axis=0, return_index=True, return_inverse=True); to = np.zeros(len(q), int); to[here] = back.ravel(); g = to[use]; g = g[(g[:, 0] != g[:, 1]) & (g[:, 1] != g[:, 2]) & (g[:, 0] != g[:, 2])]
    count = np.bincount(to[here]); mean = lambda a: np.column_stack([np.bincount(to[here], a[here, k]) / count for k in range(3)]); p, way = mean(q), mean(n); way /= np.maximum(np.linalg.norm(way, axis=1), 1e-6)[:, None]; p = p - way * 4.5; k = here[first]
    g = g[cKDTree(eyes).query(p[g].mean(1))[0] > 13]; parts = [(p, way, bone[k], rgb[k] * .8, g)]
    ring = q[m & (q[:, 1] > 1500) & (q[:, 1] < 1535) & (q[:, 0] > -20)]; mid = np.array([(ring[:, 0].min() + ring[:, 0].max()) / 2, 0, ring[:, 2].mean()]); turn = np.arctan2(ring[:, 2] - mid[2], ring[:, 0] - mid[0]); far = np.hypot(ring[:, 2] - mid[2], ring[:, 0] - mid[0]); N = 28; most = np.median(far); at = np.arange(N) * 2 * np.pi / N
    wide = np.array([np.median(far[np.abs((turn - t + np.pi) % (2 * np.pi) - np.pi) < .3]) if (np.abs((turn - t + np.pi) % (2 * np.pi) - np.pi) < .3).sum() > 3 else most * .93 for t in at]); wide = np.minimum(wide, most * 1.2); wide = (np.roll(wide, 1) + 2 * wide + np.roll(wide, -1)) / 4 - 2.5
    out = np.column_stack([np.cos(at), np.zeros(N), np.sin(at)]); tube = np.concatenate([mid + out * wide[:, None] * s + [0, y, 0] for y, s in ((1440, 1.06), (1490, 1.), (1535, .97))]); j = cKDTree(q[m]).query(tube)[1]; j = np.flatnonzero(m)[j]; tone = np.median(rgb[m & (q[:, 1] > 1490) & (q[:, 1] < 1545) & (q[:, 0] > -20)], 0)
    a = np.arange(N); b = (a + 1) % N; g2 = np.concatenate([np.concatenate([np.column_stack([a + r, a + N + r, b + r]), np.column_stack([b + r, a + N + r, b + N + r])]) for r in (0, N)]); parts.append((tube, np.tile(out, (3, 1)), bone[j], np.tile(tone, (3 * N, 1)), g2))
    for p, way, bones_, tint, g in parts: f = np.concatenate([f, g + len(q)]); q = np.concatenate([q, p]); n = np.concatenate([n, way]); bone = np.concatenate([bone, bones_]); rgb = np.concatenate([rgb, tint]); stuff = np.concatenate([stuff, np.full(len(p), 29)])
    return q, n, bone, rgb, stuff, f

def figure_of(path):
    """One person's three sizes, poses and height, by keel-rail's web/people.py, with what is behind the face; and the picture of the face."""
    spec = importlib.util.spec_from_file_location('people', Path(__file__).resolve().parents[2] / 'keel-rail/web/people.py'); figures = importlib.util.module_from_spec(spec); spec.loader.exec_module(figures)
    figure = path.with_name(path.name.replace('person', 'figure')); figure.write_text(''.join(l for l in open(path) if not l.startswith('rest'))); sizes, poses, tall = figures.person(figure); sizes[0] = behind(*sizes[0])
    return sizes, poses, tall, face(np.array([l.split() for l in open(figure) if l[0].isdigit()], np.int64), figures.EYES)

def page(folder, out):
    index, blobs, at, bones, held, come = dict(people=[], poses=[]), [], 0, [], [], {}
    def put(a):
        nonlocal at
        b = a.tobytes(); b += b'\0' * (-len(b) % 4); blobs.append(b); at += len(b); return at - len(b)
    with Pool(4) as pool: made = pool.map(figure_of, [folder / f'person{who}.txt' for who in range(8)])
    for who in range(8):
        path = folder / f'person{who}.txt'; rest = np.array(next(l for l in open(path) if l.startswith('rest')).split()[1:], float).reshape(5, 3); arm = {4: (rest[0], rest[1], 13), 6: (rest[3], rest[4], 14)}
        sizes, poses, tall, _ = made[who]; frames, hang = meals(folder, who); e = dict(tall=round(tall / 1000, 3), stride=next(int(l.split()[1]) for l in open(folder / f'floss{who}.txt') if l.startswith('stride')) / 1000, sizes=[]); index['poses'] = [n for n, _ in poses]
        for q, n, bone, rgb, stuff, f in sizes:
            bone = bone.copy()
            for b, (elbow, wrist, hand) in arm.items():
                d = (wrist - elbow) / np.linalg.norm(wrist - elbow); far = (q - wrist) @ d; k = np.clip((far + 14) / 34, 0, 1); k = k * k * (3 - 2 * k); m = ((bone[:, 0] == b) | (bone[:, 1] == b)) & (far > -14) & (np.linalg.norm(q - wrist, axis=1) < 260); bone[m] = np.column_stack([np.full(m.sum(), b), np.full(m.sum(), hand), k[m] * 255]).astype(int)
            place = np.column_stack([np.round(q * 16), np.zeros(len(q))]).astype('<i2'); look = np.column_stack([np.round(n * 127), np.zeros(len(q))]).astype('i1')
            e['sizes'].append(dict(v=len(q), n=int(f.size), at=[put(place), put(look), put(np.column_stack([bone, stuff]).astype('u1')), put(np.column_stack([rgb, np.zeros(len(q))]).astype('u1')), put(f.astype('<u2').ravel())]))
        index['people'].append(e); print(who, [(s['v'], s['n'] // 3) for s in e['sizes']], len(poses), 'poses'); mine, count = [], {}
        # The stick and a tuft as the hands have them when nothing else is known: as they have them at rest.
        first = frames[0]; turn_ = lambda now, was: now.T @ np.linalg.inv(was.T); loose = [turn_(first[7][k], hang[k]).T @ v for k, v in ((0, first[4] - first[3][0]), (0, first[8]), (1, first[5] - first[3][1]))]
        for name, v in poses:
            m = v[:156].reshape(13, 3, 4).copy(); m[..., :3] /= 16384; m[..., 3] /= 1000; j = v[156:168].reshape(4, 3) / 1000; wl, wr = j[0], j[3]
            hands = [m[4].copy(), m[6].copy()]; kind, seat = {'floss': ('rest', 0), 'floss_walk': ('carried', 0), 'floss_sit': ('rest', 1), 'floss_bite': ('bite', 0), 'floss_sit_bite': ('bite', 1), 'floss_tuft': ('tuft', 0)}.get(name, (None, 0)); frame = None
            if kind:
                same = [f for f in frames if f[0] == kind]; i = count.get(name, 0); count[name] = i + 1; frame = same[i % len(same)]
                for side, slot, w, r0 in ((0, 1, wr, rest[4]), (1, 0, wl, rest[1])):
                    if side == 1 and kind != 'tuft': continue
                    R = turn_(frame[7][side], hang[side]); hands[slot] = np.column_stack([R, w - R @ (r0 / 1000)])
                food, up, tuft = wr + (frame[4] - frame[3][0]) / 1000, frame[8], wl + (frame[5] - frame[3][1]) / 1000; come[kind] = frame[2]
            else: food, up, tuft = wr + hands[1][:, :3] @ loose[0] / 1000, hands[1][:, :3] @ loose[1], wl + hands[0][:, :3] @ loose[2] / 1000
            bones.append(np.concatenate([m, [hands[0]], [hands[1]]])); mine.append([round(float(x), 3) for x in (*food, *up, *tuft)])
        held.append(mine)
    Image.fromarray(np.concatenate([m[3] for m in made], 1)).save(out / 'faces.webp', quality=88, method=6, exact=True)
    index['bones'] = put(np.array(bones, '<f4')); head = json.dumps(index, separators=(',', ':')).encode(); head += b' ' * (-(len(head) + 1) % 4) + b'\n'; z = gzip.compress(head + b''.join(blobs), 9, mtime=0); (out / 'people.bin').write_bytes(z)
    (out / 'hands.json').write_text(json.dumps(dict(poses=index['poses'], comes=come, every=250, strides=[p['stride'] for p in index['people']], people=held), separators=(',', ':'))); print(at, 'bytes in', len(z))

if __name__ == '__main__':
    if sys.argv[1] == 'page': page(Path(sys.argv[2]), Path(sys.argv[3]))
    else: table(Path(sys.argv[2]))

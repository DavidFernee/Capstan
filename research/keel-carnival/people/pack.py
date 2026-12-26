#!/usr/bin/env python3
"""Between people/visitors.sh's programs.   pack.py table FOLDER        what floss_down.cap printed, as Capstan for visitors.cap: a frame to every seven numbers (what is going on, both wrists)
                                            pack.py page FOLDER PAGE    people.bin and hands.json for the page
The figures come from keel-rail's web/people.py, which makes three sizes of each; here they get two bones more, their hands, so that a wrist can bend. hands.json: for each of the eight and each pose, where
floss on a stick has its middle, which way the stick points, and where the other hand would have a tuft; and at which moments of a bite and of a tuft the floss comes away."""
import gzip, importlib.util, json, sys
from pathlib import Path
import numpy as np

KIND = dict(rest=0, bite=1, tuft=2)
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
    for who in range(8): print(f'    if(who=={who}){{' + ''.join(f'l.push({KIND[f[0]]});' + ''.join(f'l.push({int(v)});' for v in f[3].ravel()) for f in meals(folder, who)[0]) + '}')
    print('    return l;}')

def page(folder, out):
    spec = importlib.util.spec_from_file_location('people', Path(__file__).resolve().parents[2] / 'keel-rail/web/people.py'); figures = importlib.util.module_from_spec(spec); spec.loader.exec_module(figures)
    index, blobs, at, bones, held, come = dict(people=[], poses=[]), [], 0, [], [], {}
    def put(a):
        nonlocal at
        b = a.tobytes(); b += b'\0' * (-len(b) % 4); blobs.append(b); at += len(b); return at - len(b)
    for who in range(8):
        path = folder / f'person{who}.txt'; rest = np.array(next(l for l in open(path) if l.startswith('rest')).split()[1:], float).reshape(5, 3); arm = {4: (rest[0], rest[1], 13), 6: (rest[3], rest[4], 14)}
        figure = folder / f'figure{who}.txt'; figure.write_text(''.join(l for l in open(path) if not l.startswith('rest'))); sizes, poses, tall = figures.person(figure); frames, hang = meals(folder, who); e = dict(tall=round(tall / 1000, 3), sizes=[]); index['poses'] = [n for n, _ in poses]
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
            hands = [m[4].copy(), m[6].copy()]; kind, seat = {'floss': ('rest', 0), 'floss_walk': ('rest', 0), 'floss_sit': ('rest', 1), 'floss_bite': ('bite', 0), 'floss_sit_bite': ('bite', 1), 'floss_tuft': ('tuft', 0)}.get(name, (None, 0)); frame = None
            if kind:
                same = [f for f in frames if f[0] == kind]; i = count.get(name, 0); count[name] = i + 1; frame = same[i % len(same)]
                for side, slot, w, r0 in ((0, 1, wr, rest[4]), (1, 0, wl, rest[1])):
                    if side == 1 and kind != 'tuft': continue
                    R = turn_(frame[7][side], hang[side]); hands[slot] = np.column_stack([R, w - R @ (r0 / 1000)])
                food, up, tuft = wr + (frame[4] - frame[3][0]) / 1000, frame[8], wl + (frame[5] - frame[3][1]) / 1000; come[kind] = frame[2]
            else: food, up, tuft = wr + hands[1][:, :3] @ loose[0] / 1000, hands[1][:, :3] @ loose[1], wl + hands[0][:, :3] @ loose[2] / 1000
            bones.append(np.concatenate([m, [hands[0]], [hands[1]]])); mine.append([round(float(x), 3) for x in (*food, *up, *tuft)])
        held.append(mine)
    index['bones'] = put(np.array(bones, '<f4')); head = json.dumps(index, separators=(',', ':')).encode(); head += b' ' * (-(len(head) + 1) % 4) + b'\n'; z = gzip.compress(head + b''.join(blobs), 9, mtime=0); (out / 'people.bin').write_bytes(z)
    (out / 'hands.json').write_text(json.dumps(dict(poses=index['poses'], comes=come, every=250, people=held), separators=(',', ':'))); print(at, 'bytes in', len(z))

if __name__ == '__main__': table(Path(sys.argv[2])) if sys.argv[1] == 'table' else page(Path(sys.argv[2]), Path(sys.argv[3]))

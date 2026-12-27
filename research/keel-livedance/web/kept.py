"""Reads what Capstan wrote down of the dancer: her kept shape (keel-swan's lib/keep), her looks, her stage and one moment of the dance (programs/bake)."""
import numpy as np, os

class Row:
    def __init__(s, path, more=()):
        s.n = np.concatenate([np.array(open(p).read().split(), dtype=np.int64) for p in (path, *more)]); s.p = 0
    def one(s): v = int(s.n[s.p]); s.p += 1; return v
    def take(s, k): a = s.n[s.p:s.p + k]; assert len(a) == k; s.p += k; return a
    def all(s): return s.take(s.one())
    def done(s): return s.p == len(s.n)

def dancer(folder):
    h = Row(os.path.join(folder, 'kept-dancer.txt'), [os.path.join(folder, 'kept-dancer-2.txt')]); assert h.one() == 20281; face, coarse = h.one(), h.one()
    for _ in range(h.one()):
        h.take(15); h.take(12 * h.one()); h.take(12 * h.one()); h.take(3 * h.one()); h.take(3 * h.one()); h.all(); h.all(); h.all()
    items = []
    for _ in range(h.one()):
        t = dict(parts=h.take(5 * h.one()).reshape(-1, 5))
        for k in ('pos', 'nor', 'grain', 'tri', 'of', 'bone', 'share'): t[k] = h.all()
        for k, w in (('pos', 3), ('nor', 3), ('grain', 3), ('tri', 3), ('bone', 4), ('share', 4)): t[k] = t[k].reshape(-1, w)
        t['gives'] = [h.all().reshape(-1, 7) for _ in range(h.one())]; h.take(2); t['over'] = h.all().reshape(-1, 8); items.append(t)
    d = dict(items=items, eye=h.take(6).reshape(2, 3), per=h.one(), eyes=h.one(), learnt=[])
    for _ in range(h.one()): i = h.one(); who, about, by = h.all(), h.all(), h.all(); d['learnt'].append((i, who, about, by.reshape(5, -1, 6)))
    d['rest'], d['spoke'], d['hoop'] = h.all(), h.all(), h.all(); assert h.one() == 20281 and h.done(); return d

def looks(folder, n):
    h = Row(os.path.join(folder, 'looks.txt')); assert h.one() == n; look = [h.take(8 * h.one()).reshape(-1, 8) for _ in range(n)]; more = []
    for _ in range(n): more.append(dict(airy=h.all().reshape(-1, 4), who=h.all(), part=h.all(), first=h.all(), next=h.all(), about=h.all(), side=h.all(), relax=h.all())); more[-1]['edge'] = h.take(len(more[-1]['who']))
    head = h.take(12).reshape(4, 3); assert h.done(); return look, more, head

def stage(folder):
    h = Row(os.path.join(folder, 'stage.txt')); l = []
    for _ in range(h.one()): m = h.one(); l.append((m, h.all().reshape(-1, 3), h.all().reshape(-1, 3), h.all().reshape(-1, 3), h.take(8 * h.one()).reshape(-1, 8)))
    assert h.done(); return l

def moment(folder):
    h = Row(os.path.join(folder, 'moment.txt')); m = dict(ms=h.one(), moves=h.all().reshape(-1, 12), by=h.all(), does=h.all(), aside=h.one(), up=h.one(), breath=h.one(), x=h.all(), v=h.all(), hips=h.take(3), slow=h.take(3), head=h.take(3))
    for k in ('nets', 'feathers'): m[k] = [h.all().reshape(-1, 3) for _ in range(4)]
    m['on'] = [(h.all().reshape(-1, 3), h.all().reshape(-1, 3)) for _ in range(h.one())]; assert h.done(); return m

def blades(folder): h = Row(os.path.join(folder, 'blades.txt')); b = h.all(); assert h.done(); return b

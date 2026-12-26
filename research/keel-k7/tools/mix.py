#!/usr/bin/env python3
"""Plays a score (capstan/victory_score.cap) from the recordings in sound/. usage: mix.py score.txt out.wav [wake.txt [waves.txt [air.txt]]]
Each sound is built from several recordings, cut at the moment they begin, slowed to the size of the thing, dulled by the air it has crossed, and
answered by the sea and sky. Nothing here is a tone or a hiss made by rule, but for
the water that Victory breaks as she sails, which is worked out from the bubbles in it (capstan/victory_wake.cap) when that is given."""
import subprocess, sys
from pathlib import Path
import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt
RATE = 48000; HERE = Path(__file__).resolve().parents[1] / "sound"; rng = np.random.default_rng(1805)
def clip(name, _have={}):
    if name not in _have:
        f = next(HERE.glob(name + "-*.ogg")); raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f, "-f", "f32le", "-ac", "1", "-ar", str(RATE), "-"], check=True, capture_output=True).stdout
        _have[name] = np.frombuffer(raw, np.float32).astype(float)
    return _have[name]
def filt(x, kind, hz, order=2): return sosfilt(butter(order, np.minimum(np.array(hz) / (RATE / 2), .98), kind, output="sos"), x)
def grain(name, at, long_, rate=1., onset=True):
    """One sound out of a recording, from just before it begins. rate: below 1 is slower and lower, as a bigger thing sounds."""
    x = clip(name); a = int(at * RATE)
    if onset:   # the steepest rise near there
        w = x[max(a - 4000, 0):a + 6000]; e = np.convolve(w * w, np.ones(48) / 48, "same"); a = max(a - 4000, 0) + int(np.argmax(np.log(e[240:] + 1e-7) - np.log(e[:-240] + 1e-7))) + 120
    y = x[a:a + int(long_ * RATE)]; n = int(len(y) / rate)
    if rate < 1: y = np.interp(np.arange(n) * rate, np.arange(len(y)), y)
    else: y = np.interp(np.arange(n) * rate, np.arange(len(y)), filt(y, "low", RATE / 2 / rate * .9, 4) if rate > 1.05 else y)
    y = y.copy(); k = min(48, n); y[:k] *= np.linspace(0, 1, k); k = min(n // 3, RATE // 2); y[n - k:] *= np.linspace(1, 0, k) ** 2; p = np.sqrt(np.mean((y[:RATE // 8] if onset else y) ** 2)) + 1e-9; return y / p * (.25 if onset else .12)
def add(to, y, at=0, g=1.):
    at = int(at)
    if at < 0: y = y[-at:]; at = 0
    if at < len(to): m = min(len(y), len(to) - at); to[at:at + m] += y[:m] * g
def die(y, tau): return y * np.exp(-np.arange(len(y)) / RATE / tau)
def squash(y, k): return np.tanh(y * k) / np.tanh(k)
def air(y, metres): return filt(y, "low", max(15000 * np.exp(-metres / 330.), 500), 1)
CRACKS = [("2-117615-D", t) for t in (.21, .63, 2.0, 3.6, 4.65)] + [("2-117615-E", t) for t in (.44, .96, 1.28, 4.05)] + [("1-160563-B", t) for t in (.44, 1.49, 2.43, 3.15, 3.85, 4.62)]
CLAPS = [("5-156999-A", 1.17), ("3-144891-B", .88), ("4-156993-A", .78)]
SLAMS = [("4-261068-A", t) for t in (.83, 1.09, 1.36, 1.62, 3.42, 3.68, 3.94, 4.31)]
RAPS = [("5-251426-A", t) for t in (.12, .33, .57, .8, 1.03, 1.27, 3.58, 3.8, 4.02)]
CANNON = "nps-cannon"      # a real one, at Fort McHenry
SNAPS = [("2-123712-A", t) for t in (.0, .12, .23, .33, .42)] + [("2-91912-B", t) for t in (.62, .7, .78, .85, .94)]
KNOCKS = [("1-103999-A", t) for t in (.0, .24, .47, .69)]
STONES = [("4-174797-A", .87), ("4-174797-A", 3.57)]; DROPS = [("1-50623-A", 1.23), ("1-50623-A", 3.75), ("3-164594-A", .4), ("3-164593-A", .1)]
def one(l, r): return l[int(r.integers(len(l)))]
def real(rate, seed, keep=2.5):
    """The Fort McHenry gun, blast and roll, slowed to the bore and with its tail shifted so that no two shots roll alike."""
    r = np.random.default_rng(seed + 40); y = np.zeros(int(RATE * 3.4 / min(rate, 1))); add(y, die(grain(CANNON, .16, .42, rate), .12), 0, 1.)
    a = r.uniform(.24, .62); z = grain(CANNON, a, 2.62 - a, rate * r.uniform(.88, 1.12), False); z *= np.minimum(np.arange(len(z)) / RATE / .05, 1); add(y, z, RATE * .03, .27)
    return y[:int(RATE * keep)]
def gun(far, bore, seed):
    r = np.random.default_rng(seed); size = 160. / bore; y = np.zeros(int(RATE * 2.6))
    lead = (1., .42, .24, .5, .2)[seed // 7 % 5] * r.uniform(.85, 1.1)                                        # in a long battery a few are heard, and the rest are the ground they stand on
    add(y, die(grain(*one(CRACKS, r), .5, .55 * size * r.uniform(.86, 1.16)), .055), 0, 1.6)                # the report: sharp, and over
    add(y, die(filt(grain(*one(CRACKS, r), .4, .20 * size * r.uniform(.9, 1.1)), "low", 150), .13), 0, 2.2)   # what is felt in the chest
    add(y, die(grain(*one(CLAPS, r), 1.2, .95 * size * r.uniform(.9, 1.12)), .11), RATE * .004, .5)        # the blast, tearing as it comes out
    add(y, filt(real(size * r.uniform(.8, 1.05), seed), "high", 90), 0, 1.5)                                  # and a real gun's own blast and roll, above what its microphone lost
    d = int(RATE * r.uniform(.0012, .004) * (1 + far / 60)); z = squash(y, .9); add(z, filt(z, "low", 2600).copy(), d, -.35); return air(z, far) * lead     # and again off the water
def oak(far, seed, slow):
    r = np.random.default_rng(seed + 9000); y = np.zeros(int(RATE * 1.6 * slow))
    add(y, die(grain(*one(SLAMS, r), .5, r.uniform(.8, 1.05) / slow), .16 * slow), 0, 1.5); add(y, die(grain(*one(RAPS, r), .2, r.uniform(.55, .8) / slow), .09 * slow), RATE * .002, 1.0)
    t = .004
    for i in range(int(r.integers(7, 13))): add(y, die(grain(*one(SNAPS, r), .11, r.uniform(.65, 1.5) / slow), .035 * slow), RATE * t * slow, r.uniform(.5, 1.2) * np.exp(-t * 4)); t += r.uniform(.006, .02) * (1 + i * .7)
    for i in range(5): add(y, die(grain(*one(KNOCKS, r), .12, r.uniform(1.1, 2.1) / slow), .03 * slow), RATE * r.uniform(.18, .75) * slow, r.uniform(.05, .22))
    return air(squash(y, 1.5), far)
def splash(far, long_, seed):
    r = np.random.default_rng(seed); big = np.clip(long_ / 260., .12, 3.2); rate = np.clip(1.15 / big ** .55, .42, 2.2) * r.uniform(.88, 1.14); y = np.zeros(int(RATE * 2.6))
    add(y, die(grain(*one(STONES if big > .3 else DROPS, r), 1.0 if big > .3 else .3, rate), .16 + .22 * big), 0, 1.)
    if big > .8: add(y, die(grain("4-182613-A", r.uniform(.5, 3.5), 1.2, .8, False), .5), RATE * .05, .5 * min(big, 2))
    return air(y, far)
def oar(far, seed):
    r = np.random.default_rng(seed); y = np.zeros(RATE * 2)
    for i in range(3): add(y, die(grain(*one(DROPS, r), .35, r.uniform(.55, .85)), .12), RATE * r.uniform(0, .07), .5)
    add(y, die(grain("5-208810-A", r.uniform(1, 3.5), .9, .9, False), .3) * np.minimum(np.arange(int(.9 * RATE / .9)) / RATE / .15, 1), RATE * .06, .35)
    for i in range(6): add(y, die(grain(*one(DROPS, r), .12, r.uniform(1., 1.8)), .03), RATE * r.uniform(.75, 1.6), r.uniform(.05, .16))
    return air(y, far)
def thole(far, seed): r = np.random.default_rng(seed); return air(die(grain(*one(KNOCKS, r), .25, r.uniform(.5, .68)), .05), far)
def powder(far, push, slow):
    y = np.zeros(int(RATE * 9 * min(slow, 2)))
    for i in range(4): add(y, die(grain(*CRACKS[i * 3], .5, .16 + .05 * i), .10), RATE * .003 * i, 1.6)                          # the front of it, a wall
    for i, (c, rate, g) in enumerate(((0, .52, 1.2), (1, .40, 1.1), (2, .33, .9))): add(y, die(grain(*CLAPS[c], 3.4, rate / slow ** .5), .42), RATE * .02 * i, g)
    add(y, filt(die(grain("5-156999-D", .0, 4.8, .62, False), 2.0), "low", 420), RATE * .25, .42); add(y, die(grain("3-144891-B", 1.3, 3.6, .7, False), 2.2), RATE * .5, .30)     # then it goes away over the sea
    for i, k in enumerate((.42, .30)): add(y, real(k, 7 + i, 8.), RATE * .03 * i, .9 - .2 * i)                                        # a real gun, slowed until it is as big as this
    return air(squash(y, .8), far * .6)
def room(at, rate):
    """The open air's answer to a gun: the roll that followed the real one, evened in tone so that it colours nothing, and used as an echo."""
    y = grain(CANNON, at, 2.62 - at, rate, False); w = np.fft.rfft(y, 1 << 18); f = np.fft.rfftfreq(1 << 18, 1 / RATE); k = np.geomspace(30, 7200, 40); m = np.abs(w)
    lev = np.array([np.sqrt(np.mean(m[(f > c / 1.3) & (f < c * 1.3)] ** 2)) for c in k]); w /= np.interp(f, k, lev); w[f > 7600] = 0; w *= 1 / np.sqrt(1 + (f / 2500.) ** 2); y = np.fft.irfft(w)[:len(y)]
    t = np.arange(len(y)) / RATE; y *= np.minimum(t / .05, 1) * np.exp(-t / 2.); return y / np.sqrt(np.sum(y * y))
def bed(name, n, seed, dull):
    """A recording made endless: overlapping pieces of it, no two beginning at the same place."""
    r = np.random.default_rng(seed); x = clip(name); y = np.zeros(n + 6 * RATE); m = int(2.6 * RATE); w = np.sin(np.linspace(0, np.pi, m)) ** 2
    for at in range(0, n + 2 * RATE, m // 2): a = int(r.integers(0, len(x) - m)); y[at:at + m] += x[a:a + m] * w
    y = filt(filt(y[:n], "low", dull), "high", 45); return y / np.sqrt(np.mean(y * y))
LEVEL = {"gun": .58, "oak": .50, "splash": .30, "oar": .25, "thole": .28, "powder": .62, "mast": .85, "gush": .15, "boil": .17, "groan": .15, "blow": .15, "rush": .07, "lid": .21, "trucks": .22}      # how loud each is at its loudest twentieth of a second, for a gain of one: as the recordings were
def pieces(path):
    """What capstan/victory_waves.cap worked out: a sound for each line of the score that it can make one for, by the line's number among the sounds."""
    out = {}
    for b in open(path).read().split("piece ")[1:]: head, _, body = b.partition("\n"); out[int(head.split()[0])] = np.array(body.split(), float)
    return out
def open_air(path):
    """What capstan/victory_air.cap worked out: a stretch of quiet sea, in pascals; and for each take what comes back after a crack, left and right, against the crack as it is heard straight from the gun."""
    parts = []; takes = {}
    for l in open(path):
        p = l.split()
        if p[0] in ("echo", "sea"): parts.append((p[0], []))
        elif p[0] == "air": takes[int(p[1])] = (int(p[2]), int(p[3]))
        else: parts[-1][1].append((int(p[0]), int(p[1])))
    echoes = [np.array(b, float) / 1e6 for k, b in parts if k == "echo"]; sea = [np.array(b, float) / 16e6 for k, b in parts if k == "sea"][0]
    return sea, {i: echoes[k] * far for i, (k, far) in takes.items()}
def level(y, kind): k = RATE // 20; c = np.cumsum(np.concatenate([[0.], np.pad(y, (0, k)) ** 2])); return y / (np.sqrt((c[k:] - c[:-k]).max() / k) + 1e-9) * LEVEL[kind]
WATERY = ("splash", "gush", "boil", "rush", "blow")
def crowd(here):
    """Which of the water's sounds are heard: at any moment the loudest few, for more than that is only a hiss. What falls with tonnes behind it is always heard."""
    kept = []; out_ = []
    for m in sorted(here, key=lambda m: -int(m[2])):
        if m[0] not in WATERY or (m[0] == "splash" and len(m) > 6 and int(m[6]) >= 500000): out_.append(m); continue
        near = [k for k in kept if abs(int(k[1]) - int(m[1])) < RATE * 1.3]
        if len(near) < 4 and sum(k[0] == m[0] for k in near) < 2: kept.append(m); out_.append(m)
    return sorted(out_, key=lambda m: int(m[1]))
def wide(y, how, seed):
    """A sound from a stretch of sea and not a point: the same to each ear in what it is, and different in how it comes. The first of it, the blow, stays where it is."""
    r = np.random.default_rng(seed); n = int(.018 * RATE); t = np.arange(n) / RATE; a, b = (r.standard_normal(n) * np.exp(-t / .006) for _ in (0, 1)); w = np.clip(np.arange(len(y)) / (.04 * RATE) - .3, 0, 1) * how
    return [y * np.sqrt(1 - w ** 2) + fftconvolve(y, h / np.sqrt(np.sum(h * h)))[:len(y)] * w for h in (a, b)]
def lead(seed): return (1., .42, .24, .5, .2)[seed // 7 % 5]                                             # as in gun()
def mix(lines, wake=None, made=None, about=None):
    total = max(int(l[1]) for l in lines if l[0] == "end"); out = np.zeros((total, 2)); under = np.zeros((total, 2)); wet = np.zeros((total, 2)); takes = [l for l in lines if l[0] == "take"]
    def put(y, at, g, pan, send=0., low=False, how=0.):
        two = wide(y, how, int(at)) if how else (y, y)
        p = (int(pan) / 1024 + 1) * np.pi / 4
        for c, k in ((0, np.cos(p)), (1, np.sin(p))):
            add((under if low else out)[:, c], two[c], at, g * k * 1.41)
            if about is not None: add(wet[:, c], two[c], at, g)                                                  # everything has the same air round it: what comes back is as strong as it was worked out to be
            elif send: add(wet[:, c], two[c], at, g * k * send)
    order = {id(m): i for i, m in enumerate([m for m in lines if m[0] not in ("take", "end")])}
    for q, l in enumerate(takes):
        a, water, n = int(l[1]), int(l[2]), int(l[4]); mine = wake is not None and a + n <= len(wake); water *= .35 if mine else 1.; end = a + n; keep = out[end:].copy(), wet[end:].copy(), under[end:].copy()
        here = [m for m in lines if m[0] not in ("take", "end") and a <= int(m[1]) < end]
        if made is not None: here = crowd(here)
        for m in here:
            at, g, pan = int(m[1]), int(m[2]) / 1024, int(m[3]); k = [int(v) for v in m[4:]]
            if made is not None and order[id(m)] in made:
                y = made[order[id(m)]]; y = level(filt(y, "high", 28) if m[0] == "powder" else y, m[0]); far = k[0]; send = SEND[m[0]]
                if m[0] == "gun": y = y * lead(k[2])
                if m[0] == "powder": far *= .6
                put(air(y, far), at - (RATE * .36 if m[0] == "mast" else 0), g * GAIN[m[0]], pan * (1.3 if m[0] in ("gun", "oak") else 1.), send, m[0] in WATERY and not (m[0] == "splash" and k[2] >= 500000), {"splash": .4, "gush": .55, "boil": .55, "rush": .6, "blow": .5}.get(m[0], 0.))
            elif m[0] == "gun": put(gun(*k[:3]), at, g * .50, pan * 1.3, .17)
            elif m[0] == "oak": put(oak(*k[:3]), at, g * .55, pan * 1.3, .10)
            elif m[0] == "splash": put(splash(*k[:2], at), at, g * .55, pan, .04)
            elif m[0] == "oar": put(oar(*k), at, g * .60, pan)
            elif m[0] == "thole": put(thole(*k), at, g * .50, pan)
            elif m[0] == "powder": put(powder(*k), at, g * .62, pan, .25)
            elif m[0] in MORE: MORE[m[0]](put, at, g, pan, k)
            elif m[0] in ("lid", "trucks"): pass              # there is no recording of these: they are heard only when they are worked out
            else: raise SystemExit("no such sound: " + m[0])
        if water and about is not None:
            sea = about[0]; under[a:end] += np.take(sea, np.arange(n) + q * 110000, axis=0, mode="wrap") * PASCAL                 # each take a piece of it, and it is one sea to both ears
        elif water:
            swell = 1 + .35 * np.sin(2 * np.pi * np.arange(n) / RATE / 7.3 + q)
            for c in (0, 1): under[a:end, c] += (bed("5-208810-A", n, q * 2 + c, 5200) * .7 + bed("2-133863-A", n, q * 2 + c + 99, 2600) * .7) * swell * water / 100 * .012
        if mine: out[a:end] += wake[a:end] * PASCAL
        # The ear makes way for a great sound: while one lasts, and a little after, the water under it is held down.
        e = np.abs(out[a:end]).max(1); q2 = RATE // 200; e = np.pad(e, (0, -n % q2)).reshape(-1, q2).max(1); held = 0.; way = np.empty(len(e))
        for i, v in enumerate(e): held = max(v, held * .987); way[i] = 1 / (1 + held / .16)
        out[a:end] += under[a:end] * np.interp(np.arange(n) / q2, np.arange(len(way)), way)[:, None]
        for c in (0, 1): out[a:end, c] += fftconvolve(wet[a:end, c], ROOM[c])[:n] * .8 if about is None else fftconvolve(wet[a:end, c], about[1][int(l[5])][:, c])[:n]
        e = np.ones(n); f = RATE // 40; e[:f] = np.linspace(0, 1, f); e[-f:] = np.linspace(1, 0, f); out[a:end] *= e[:, None]; out[end:], wet[end:], under[end:] = keep    # a cut in the picture is a cut in the sound
    b = np.abs(out); return np.sign(out) * np.where(b > .6, .6 + .38 * np.tanh((b - .6) / .38), b)
CREAKS = [("5-191497-A", .1, .7), ("5-191497-A", 1.7, .55), ("5-191497-A", 3.05, 1.0), ("2-91912-B", 2.35, 1.1), ("3-103401-A", 2.0, .5), ("3-103401-A", 3.6, .55)]
def mast(far, seed):
    """Half a metre of pine: it cries out along its grain first, then goes, and the rigging after it."""
    r = np.random.default_rng(seed + 70); y = np.zeros(int(RATE * 3.2)); t = 0.
    while t < .34: add(y, die(grain(*one(SNAPS, r), .11, r.uniform(.5, .9)), .03), RATE * t, .25 + t * 1.6); t += r.uniform(.02, .07) * (1.2 - 2 * t)
    for i in range(3): add(y, die(grain(*one(SLAMS, r), .5, .42 + .13 * i), .2), RATE * (.36 + .012 * i), 1.5)
    add(y, die(grain(*one(CRACKS, r), .5, .42), .05), RATE * .36, 1.5); add(y, die(filt(grain(*one(CRACKS, r), .4, .16), "low", 140), .18), RATE * .36, 1.3)
    t = .38
    for i in range(26): add(y, die(grain(*one(SNAPS, r), .11, r.uniform(.45, 1.3)), .035), RATE * t, r.uniform(.4, 1.1) * np.exp(-(t - .38) * 2.2)); t += r.uniform(.008, .05) * (1 + i * .12)
    return air(squash(y, 1.2), far)
def gush(far, seed, size):
    """The sea falling into a port."""
    r = np.random.default_rng(seed + 300); n = 1.6 + .5 * size; y = die(grain("4-182613-A", r.uniform(0, 5 - n), n, r.uniform(.5, .75) / size ** .3, False), .55 * size ** .5); y *= np.minimum(np.arange(len(y)) / RATE / .10, 1)
    add(y, die(grain(*one(STONES, r), 1.0, r.uniform(.4, .6)), .3), 0, .7); return air(y, far)
def blow(far, seed):
    """Air, driven out of her by the water coming in: a breath, and spray in it."""
    r = np.random.default_rng(seed + 500); y = grain("5-117773-A", r.uniform(0, 2.5), 2.2, r.uniform(.9, 1.3), False) * .5; z = grain("5-208810-A", r.uniform(1, 2.6), 2.2, r.uniform(1.0, 1.5), False); m = min(len(y), len(z)); t = np.arange(m) / RATE
    return air((y[:m] + z[:m]) * np.minimum(t / .16, 1) ** 1.5 * np.exp(-np.maximum(t - .25, 0) / .5), far)
def boil(far, seed):
    r = np.random.default_rng(seed + 700); y = np.zeros(int(RATE * 2.8))
    for i in range(int(r.integers(3, 6))): add(y, die(grain(*one(STONES + DROPS, r), .8, r.uniform(.26, .5)), .25), RATE * r.uniform(0, 1.2), r.uniform(.3, .9))
    add(y, die(grain("4-182613-A", r.uniform(0, 3), 1.8, .55, False), .8) * .5); return air(y, far)
def groan(far, seed):
    """A creak, slowed until it is as deep as beams of that size would give."""
    r = np.random.default_rng(seed + 900); c, a, n = CREAKS[int(r.integers(len(CREAKS)))]; k = r.uniform(.22, .42); y = grain(c, a, n, k, False); t = np.arange(len(y)) / len(y); return air(filt(y, "high", 40) * np.sin(np.pi * t) ** .6, far)
def rush(far, seed):
    r = np.random.default_rng(seed + 1100); y = grain("4-182613-B", r.uniform(0, 3.9), 1.0, .62, False); add(y, filt(grain("5-156999-D", r.uniform(0, 3.4), .8, .5, False), "low", 220), 0, .6); return air(y * np.sin(np.linspace(0, np.pi, len(y))) ** 2, far)
MORE = {"mast": lambda put, at, g, pan, k: put(mast(*k), at - RATE * .36, g * .68, pan, .22), "gush": lambda put, at, g, pan, k: put(gush(*k), at, g * .45, pan, .03), "blow": lambda put, at, g, pan, k: put(blow(*k), at, g * .45, pan, .04),
        "boil": lambda put, at, g, pan, k: put(boil(*k), at, g * .55, pan, .03), "groan": lambda put, at, g, pan, k: put(groan(*k), at, g * .42, pan, .10), "rush": lambda put, at, g, pan, k: put(rush(*k), at, g * .32, pan)}
PASCAL = 3.4         # how loud a pascal is played: 57 dB, a wake close by, at -26 dB of full scale
def worked(path):
    """What capstan/victory_wake.cap worked out: the water she breaks, sample by sample, in pascals."""
    y = np.loadtxt(path, comments="#") / 16e6; return np.stack([filt(y[:, c], "high", 40) for c in (0, 1)], 1)
GAIN = {"gun": .50, "oak": .55, "splash": .55, "oar": .60, "thole": .50, "powder": .62, "mast": .68, "gush": .45, "boil": .55, "groan": .42, "blow": .45, "rush": .32, "lid": .55, "trucks": .55}
SEND = {"gun": .70, "oak": .10, "splash": .04, "oar": 0., "thole": 0., "powder": .25, "mast": .22, "gush": .03, "boil": .03, "groan": .10, "blow": .04, "rush": 0., "lid": .08, "trucks": .04}
ROOM = [room(.26, .93), room(.33, .86)]
if __name__ == "__main__":
    y = mix([l.split() for l in open(sys.argv[1]) if l.strip()], worked(sys.argv[3]) if len(sys.argv) > 3 else None, pieces(sys.argv[4]) if len(sys.argv) > 4 else None, open_air(sys.argv[5]) if len(sys.argv) > 5 else None); pcm = (y * 32767 + rng.uniform(-.5, .5, y.shape)).round().clip(-32767, 32767).astype("<i2").tobytes()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(RATE), "-ac", "2", "-i", "-", sys.argv[2]], input=pcm, check=True)

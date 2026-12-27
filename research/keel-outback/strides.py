#!/usr/bin/env python3
"""Packs what programs/strides.cap told of nine people into ways.cap: how each stands for 24 seconds, and one whole stride at two paces.

The game's skeleton has one length of leg, arm and back for everybody, so each part is drawn to that. A stride is kept in a frame that goes on evenly, as
people in the game do: a foot that is down in it goes back exactly as fast as they go on, and so stays where it is on the ground.
"""
import math
import sys

STILL, STILL_EACH, WHOLE = 96, 250, 32          # moments of standing and ms between them; moments in a stride
LEG, BACK, ARM, SHOULDER = 842, 500, 545, 185   # mm, research/keel-k7/lib/people/motion.cap
ABC = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"


def read(path):
    rows = {k: [] for k in range(6)}
    for line in open(path):
        if line.startswith("tall"):
            continue
        n = [int(x) for x in line.split()]
        yaw = math.radians(n[4] / 10)
        c, s = math.cos(yaw), math.sin(yaw)
        points = [tuple(v / 32 for v in n[i:i + 3]) for i in range(5, len(n) - 3, 3)]
        # Ahead, up and to the left of the line they go along; the rig has them where they are, facing along z.
        hips = points[0]
        rel = [(p[2] - hips[2], p[1], p[0] - hips[0]) for p in points]
        rows[n[0]].append({"ms": n[1], "at": (n[3], n[2]), "p": rel, "yaw": yaw, "turn": (c, s), "head": n[-3:]})
    return rows


def far(a, b):
    return math.dist(a, b)


def lengths(rows):
    every = [r for k in rows.values() for r in k]
    leg = max(far(r["p"][1 + 5 * s], r["p"][2 + 5 * s]) for r in every for s in (0, 1))
    arm = max(far(r["p"][4 + 5 * s], r["p"][5 + 5 * s]) for r in every for s in (0, 1))
    mid = lambda r, i: [(a + b) / 2 for a, b in zip(r["p"][i], r["p"][i + 5])]
    back = sorted(far(mid(r, 1), mid(r, 4)) for r in rows[0])[len(rows[0]) // 2]
    low = min(r["p"][2 + 5 * s][1] for r in every for s in (0, 1))
    flat = sorted(r["p"][2][1] - r["p"][3][1] for r in rows[0])[len(rows[0]) // 2]
    return {"leg": LEG / leg, "arm": ARM / arm, "back": BACK / back, "low": low, "flat": flat}


def posture(r, size, origin):
    """The twenty-three numbers of a Posture. origin: where the even frame is, mm ahead and to the left."""
    p, k = r["p"], size["leg"]
    c, s = r["turn"]
    ahead, left = r["at"][0] - origin[0], r["at"][1] - origin[1]
    world = lambda q: (ahead + q[0], q[1], left + q[2])
    q = [world(v) for v in p]
    mid = lambda a, b: [(x + y) / 2 for x, y in zip(a, b)]
    hips, tops = mid(q[1], q[6]), mid(q[4], q[9])
    hip = (-hips[0] * k, 90 + (hips[1] - size["low"]) * k + 20, hips[2] * k)
    chest = (hip[0] - (tops[0] - hips[0]) * size["back"], hip[1] - 20 + (tops[1] - hips[1]) * size["back"] - 30, hip[2] + (tops[2] - hips[2]) * size["back"])
    line = (q[4][0] - q[9][0], q[4][2] - q[9][2])
    twist = math.atan2(-line[0], line[1])
    hands, feet, toes = [], [], []
    for side in (0, 1):
        m = 1 - 2 * side
        top = (chest[0] + SHOULDER * m * math.sin(twist), chest[1] + 30, chest[2] + SHOULDER * m * math.cos(twist))
        a, b = q[4 + 5 * side], q[5 + 5 * side]
        hands += [top[0] - (b[0] - a[0]) * size["arm"], top[1] + (b[1] - a[1]) * size["arm"], top[2] + (b[2] - a[2]) * size["arm"]]
        f, t = q[2 + 5 * side], q[3 + 5 * side]
        feet += [-f[0] * k, 90 + (f[1] - size["low"]) * k, f[2] * k]
        toes.append((f[1] - t[1] - size["flat"]) * k)
    x, y, z = r["head"]
    look = math.atan2(x, z)
    turn = 4096 / (2 * math.pi)
    return [*hip, *chest, twist * turn, look * turn, 150 * y / max(math.hypot(x, y, z), 1), *hands, *feet, *toes]


def between(a, b, k):
    return [x + (y - x) * k for x, y in zip(a, b)]


def stands(rows, size):
    n = len(rows)
    mean = [sum((r["at"][j] + (r["p"][2][2 * j] + r["p"][7][2 * j]) / 2) for r in rows) / n for j in (0, 1)]
    told = [posture(r, size, mean) for r in rows]
    each = rows[1]["ms"] - rows[0]["ms"]
    at = lambda ms: between(told[int(ms // each)], told[min(int(ms // each) + 1, n - 1)], ms % each / each)
    whole, over = STILL * STILL_EACH, 4000
    out = []
    for i in range(STILL):
        ms = i * STILL_EACH
        # The end goes over into what came before the beginning.
        k = max(0, (ms - (whole - over)) / over)
        k = k * k * (3 - 2 * k)
        out.append(between(at(ms + over), at(ms + over - whole), k) if k else at(ms + over))
    return out


def stride(rows, size):
    """The one of their strides whose end is most like its beginning, from left foot furthest ahead to the same again."""
    reach = [r["p"][2][0] for r in rows]
    tops = [i for i in range(5, len(rows) - 5) if reach[i] == max(reach[i - 5:i + 6]) and reach[i] > 100]
    best = None
    for a, b in zip(tops, tops[1:]):
        wrong = sum(far(u, v) for u, v in zip(rows[a]["p"], rows[b]["p"])) + abs(rows[a]["at"][1] - rows[b]["at"][1])
        if best is None or wrong < best[0]:
            best = (wrong, a, b)
    wrong, a, b = best
    goes = rows[b]["at"][0] - rows[a]["at"][0]
    left = sum(r["at"][1] for r in rows[a:b]) / (b - a)
    even = lambda i: rows[a]["at"][0] + goes * (i - a) / (b - a)
    lag = sum(rows[i]["at"][0] - even(i) for i in range(a, b)) / (b - a)
    told = [posture(rows[i], size, (even(i) + lag, left)) for i in range(a, b + 1)]
    out = []
    for i in range(WHOLE):
        t = i * (b - a) / WHOLE
        j = int(t)
        now = between(told[j], told[j + 1], t - j)
        # What is left over goes out of it evenly.
        out.append([v - (e - s) * i / WHOLE + (e - s) / 2 for v, s, e in zip(now, told[0], told[-1])])
    return out, goes * size["leg"], wrong, (b - a) * (rows[1]["ms"] - rows[0]["ms"])


def letters(rows):
    s = []
    for r in rows:
        for v in r:
            n = max(-2048, min(2047, round(v))) + 2048
            s.append(ABC[n >> 6] + ABC[n & 63])
    return "".join(s)


def main():
    print("// The Big Wet: ways. How each of the nine stands and walks, by Keel's own rules for people on their feet. MADE BY strides.sh; do not edit.")
    print("// For each of them, two letters a number: how far a stride goes at two paces, mm; then 23 numbers a moment, as `moment_` in gaits.cap takes them:")
    print(f"// {STILL} moments of standing, {STILL_EACH} ms apart, and {WHOLE} of a stride at each pace.")
    print("export string told_way(int who){")
    for i, path in enumerate(sys.argv[1:]):
        rows = read(path)
        size = lengths(rows)
        still = stands(rows[0], size)
        slow, d1, w1, t1 = stride(rows[1], size)
        # The briskest of them that is the same stride again and again.
        fast, d2, w2, t2 = next(f for f in (stride(rows[k], size) for k in range(2, 6)) if f[2] < 12)
        print(f"{i}: {d1:.0f} mm in {t1} ms, {d2:.0f} in {t2}; ends differ {w1:.0f} {w2:.0f}; {size}", file=sys.stderr)
        text = letters([[d1, d2]] + still + slow + fast)
        # A line of source is not to be longer than people can open.
        print(f"    if(who=={i}){{List<string> l=new List<string>();")
        for k in range(0, len(text), 4000):
            print(f'        l.push("{text[k:k + 4000]}");')
        print('        return join(l,"");}')
    print('    return "";}')


main()

#!/usr/bin/env python3
"""A hull from a ship's own published lines: reads what was measured off a draught (plans/NAME.txt) and writes the table lib/sail/lines.cap planks.

  python3 research/keel-twin/tallships/loft.py research/keel-twin/tallships/plans/endeavour.txt > research/keel-twin/tallships/endeavour_lines.cap

The readings are sections, the edges of her side and the ends of her planking, in points of the picture of the plan, so that anybody with the
plan can check them. Needs only the standard library. The table: how many stations; draught, mm; eight places each of the stem and the post,
mm along; then, station by station, the heights of the top of her side, the sheer line, the top of the wale and its foot, and her half breadth
at 29 levels, all mm. Between readings run curves that never overshoot them.
"""
import math
import sys

STATIONS = 64
LEVELS = 28


def slopes(xs, ys):
    """Fritsch and Carlson's slopes: no bulges between points."""
    n = len(xs)
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    d = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [d[0]] + [0.0] * (n - 2) + [d[-1]]
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (a + b) / (a / d[i - 1] + b / d[i])
    return m


def through(points):
    points = sorted(points)
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    m = slopes(xs, ys)

    def at(x):
        if x <= xs[0]:
            return ys[0]
        if x >= xs[-1]:
            return ys[-1]
        i = next(k for k in range(len(xs) - 1) if x <= xs[k + 1])
        h = xs[i + 1] - xs[i]
        t = (x - xs[i]) / h
        return (ys[i] * (1 + 2 * t) * (1 - t) ** 2 + m[i] * h * t * (1 - t) ** 2
                + ys[i + 1] * t * t * (3 - 2 * t) + m[i + 1] * h * t * t * (t - 1))
    return at


def spline(a, b, c, d, f):
    return (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3) / 2


def between(row, level):
    """The same curve through eight levels as keel-k7's curve8."""
    k = min(int(level), 6)
    return spline(row[max(k - 1, 0)], row[k], row[k + 1], row[min(k + 2, 7)], level - k)


def main():
    name = sys.argv[1].split('/')[-1].split('.')[0]
    one, edge, sections = {}, {}, []
    for line in open(sys.argv[1], encoding='utf-8'):
        words = line.split('#')[0].split()
        if not words:
            continue
        if words[0] == 'section':
            sections.append((float(words[1]), through([tuple(map(float, w.split(','))) for w in words[3:]])))
        elif len(words) == 2:
            one[words[0]] = float(words[1])
        else:
            edge[words[0]] = through([tuple(map(float, w.split(','))) for w in words[1:]])
    scale, water, deep = one['scale'], one['water'], one['keel'] - one['water']
    # In a square stern the corners stand forward of the middle, which bows out: the ends of the planking are the corners.
    lines = [edge['top'], edge['sheer'], edge['wale_top'], edge['wale_foot']]
    under = [water, water + deep * .35, water + deep * .72, one['keel']]
    # Each level's ends: a line of the side ends where it meets the planking's end.
    ends = []
    for which in ('stem', 'post'):
        out = []
        for k in range(4):
            along = 1155.0 if which == 'stem' else 350.0
            for _ in range(60):
                along = edge[which](lines[k](along))
            out.append(along)
        ends.append(out + [edge[which](d) for d in under])
    stem, post = ends

    def half(along, down):
        a, b = edge['stem'](down), edge['post'](down)
        least = 3.5
        points = {}
        for x, f in sections:
            if b + 1 < x < a - 1:
                points[x] = max(f(down), least)
        points[a] = least
        # Above the tuck the side ends at the corner of the stern, as broad as it is there; below, on the sternpost.
        last = through([(171, 57), (200, 57.5), (238, 54), (246, 48), (253, 42), (262, 30), (275, 17), (290, 8), (305, least)])
        points[b] = last(down)
        # Squares run straighter than breadths where a round bow turns.
        z = math.sqrt(max(through([(x, v * v) for x, v in points.items()])(along), 0))
        return max(z, least) + (one['planking'] if z > least else 0)

    x_of = lambda p: (one['middle'] - p) * scale
    out = [STATIONS + 1, round(deep * scale)]
    out += [round(x_of(p)) for p in stem] + [round(x_of(p)) for p in post]
    for i in range(STATIONS + 1):
        t = i / STATIONS
        height = []
        for k in range(4):
            y = (water - lines[k](stem[k] + (post[k] - stem[k]) * t)) * scale
            height.append(max(y, 60 * (4 - k)))
        out += [round(h) for h in height]
        rows = height + [0, -deep * scale * .35, -deep * scale * .72, -deep * scale]
        for j in range(LEVELS + 1):
            level = j * 7 / LEVELS
            down = water - between(rows, level) / scale
            a, b = between(stem, level), between(post, level)
            out.append(round(half(a + (b - a) * t, down) * scale))
    print(f'// Made by tallships/loft.py from tallships/plans/{name}.txt. Do not edit: change the readings and run it again.')
    print(f'export const string {name.upper()}_LINES="{" ".join(map(str, out))}";')
    # What she displaces, for whoever reads the plan.
    litres = 0.0
    n = 200
    for j in range(60):
        down = water + deep * (j + .5) / 60
        a, b = edge['stem'](down), edge['post'](down)
        litres += sum(2 * half(a + (b - a) * (i + .5) / n, down) for i in range(n)) * (a - b) / n * deep / 60 * scale ** 3 / 1e6
    print(f'{name}: {litres / 1000:.0f} cubic metres below the water, {deep * scale / 1000:.2f} m deep', file=sys.stderr)


main()

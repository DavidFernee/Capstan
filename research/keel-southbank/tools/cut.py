#!/usr/bin/env python3
"""Cuts Southbank out of the City of Melbourne's survey, and writes lib/survey.cap.

    cut.py FOOTPRINTS.geojson FOLDER_OF_PARQUET lib/survey.cap OVERTURE_IDS.txt

FOOTPRINTS is the City of Melbourne's "2023 Building Footprints" (CC BY 4.0), exported as GeoJSON for the box
144.9540 to 144.9712 E, 37.8300 to 37.8180 S:
    https://data.melbourne.vic.gov.au/explore/dataset/2023-building-footprints/
The folder holds Overture's water.parquet, building.parquet and building_part.parquet for the same box. They are only used to tell which
bank a building stands on, and to list which of Overture's buildings ours replace: nothing of theirs is written into lib/survey.cap.

Whole decimetres; x east, z south, from 144.9725 E 37.8197 S, which is the rowing page's own middle. Heights are above the
Australian Height Datum, near enough the river's middle level. Needs numpy, pyarrow, pyproj, shapely.
"""
import json
import sys

import numpy as np
import pyarrow.parquet as pq
import shapely
from pyproj import Transformer
from shapely.geometry import LineString, shape

FOOTPRINTS, MAPS, OUT, IDS = sys.argv[1:5]
LON, LAT = 144.9725, -37.8197
GRID = Transformer.from_crs(4326, 32755, always_xy=True)
E0, N0 = GRID.transform(LON, LAT)
north = GRID.transform(LON, LAT + .01)
TURN = np.arctan2(north[0] - E0, north[1] - N0)

NOT_OURS = {
    '813491': 'Hamer Hall: keel-twin, theatres',
    '810427': 'the Arts Centre and its spire: keel-twin, theatres',
    '803918': 'Esso House, 12 Riverside Quay: pulled down by April 2025',
}


def metres(p):
    e, n = GRID.transform(p[:, 0], p[:, 1])
    e, n = np.asarray(e) - E0, np.asarray(n) - N0
    c, s = np.cos(TURN), np.sin(TURN)
    return np.column_stack([e * c - n * s, -(e * s + n * c)])


def overture(kind):
    t = pq.read_table(f'{MAPS}/{kind}.parquet')
    g = shapely.transform(shapely.from_wkb(t['geometry'].to_numpy(zero_copy_only=False)), metres)
    return list(zip(t.drop(['geometry']).to_pylist(), g))


river = shapely.unary_union([g for q, g in overture('water') if q.get('class') == 'river' and g.geom_type.endswith('Polygon')])


def on_the_south_bank(c):
    across = river.intersection(LineString([(c.x, -400), (c.x, 900)]))
    return c.x < -380 and not across.is_empty and c.y > across.centroid.y


def wanted(outline, top):
    d = outline.distance(river)
    c = outline.centroid
    if c.x < -1750 or c.y > 930 or outline.area < 40:
        return False
    if d > 420:
        return top >= 60
    return top >= 38 or d < 150


def rows(tiers, by, least):
    """base, top, 1 for a pointed roof, how many corners, then the corners: one line for each closed outline."""
    out = []
    for base, top, roof, g in tiers:
        if top - base < least:
            continue
        for p in getattr(g, 'geoms', [g]):
            p = shapely.make_valid(p.simplify(by))
            if p.geom_type != 'Polygon' or p.area < (12 if least < 1 else 60):
                continue
            c = np.round(np.array(p.exterior.coords[:-1]) * 10).astype(int)
            c = c[np.any(c != np.roll(c, 1, 0), axis=1)]
            x, z = c[:, 0], c[:, 1]
            if (x * np.roll(z, -1) - z * np.roll(x, -1)).sum() < 0:
                c = c[::-1]
            pointed = int(roof == 'Pyramid' or (roof == 'Hip' and len(c) <= 9))
            out.append(' '.join(map(str, [round(base * 10), round(top * 10), pointed, len(c), *c.ravel()])))
    return out


found = {}
for f in json.load(open(FOOTPRINTS))['features']:
    q = f['properties']
    if q['footprint_type'] != 'Structure' or not f['geometry'] or q['footprint_max_elevation'] is None or q['structure_id'] in NOT_OURS:
        continue
    g = shapely.transform(shape(f['geometry']), metres)
    found.setdefault(q['structure_id'], []).append((q['footprint_min_elevation'], q['footprint_max_elevation'], q['roof_type'], g))

near, far, outlines, points = [], [], [], 0
for name, tiers in sorted(found.items()):
    outline = shapely.unary_union([t[3] for t in tiers])
    top = max(t[1] for t in tiers)
    if not on_the_south_bank(outline.centroid) or not wanted(outline, top):
        continue
    tiers.sort(key=lambda t: t[0])
    if tiers[0][0] > 12:                                     # it stands on something that is not in our cut: carry it to the ground
        tiers[0] = (1.5, *tiers[0][1:])
    outlines.append(outline)
    fine = rows(tiers, .35, .5)
    near += [f'{name} {r}' for r in fine]
    if top > 40 or outline.distance(river) < 60:
        far += [f'{name} {r}' for r in rows(tiers, 1.8, 3)]


def function(name, lines):
    body = '\n'.join(f'    l.push("{r}");' for r in lines)
    return f'export List<string> {name}() {{\n    List<string> l = new List<string>();\n{body}\n    return l;\n}}\n'


with open(OUT, 'w') as o:
    o.write('''// Keel Southbank: survey. Written by tools/cut.py: change that, not this.
//
// "2023 Building Footprints", City of Melbourne, https://data.melbourne.vic.gov.au/explore/dataset/2023-building-footprints/,
// Creative Commons Attribution 4.0. Changed by us: cut to the south bank, turned into decimetres about 144.9725 E 37.8197 S
// (x east, z south), corners within 0.35 m of a straight line left out (1.8 m in survey_far), and slivers dropped.
//
// A line to an outline: the survey's number for the building, base, top, 1 for a pointed roof, how many corners, and the corners.
''')
    o.write(function('survey_near', near) + function('survey_far', far))

mine = shapely.unary_union(outlines)
ids = []
for q, g in overture('building'):
    if g.area > 0 and g.intersection(mine).area > .4 * g.area:
        ids.append((q['id'], (q['names'] or {}).get('primary') or ''))
with open(IDS, 'w') as o:
    o.write('# Overture buildings (16 December 2026) that keel-southbank draws instead.\n')
    o.writelines(f'{i},{n}\n' for i, n in sorted(ids))
print(len(outlines), 'buildings', len(near), 'near outlines', len(far), 'far outlines', len(ids), 'of Overture\'s replaced')

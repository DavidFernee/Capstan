"""Makes places/whitehaven.place, the map that lib/place.cap reads, from openly licensed satellite data.

    pip install numpy scipy rasterio
    python3 make_place.py WORKING_FOLDER ../places/whitehaven.place

How it is done, and what is measured and what assumed, is in README.md beside this file.
Fetches about 60 MB from two public stores on Amazon S3 and keeps it in WORKING_FOLDER.
"""
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from rasterio.windows import Window
from scipy import ndimage
from scipy.cluster.vq import kmeans2
from scipy.optimize import least_squares
from scipy.spatial import cKDTree

EAST, NORTH, N = 708000, 7762000, 1200  # the map's north-west corner, UTM zone 55 south, and its cells of 10 m
SENTINEL = "/vsicurl/https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/55/K/GT/"
HEIGHTS = ("/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_S21_00_E149_00_DEM/"
           "Copernicus_DSM_COG_10_S21_00_E149_00_DEM.tif")
# The four with a dark, smooth sea are used for depth and color; the others only for which sand is wet, and when.
SMOOTH = ["2024/8/S2B_55KGT_20240817_0_L2A", "2024/7/S2A_55KGT_20240713_0_L2A",
          "2023/8/S2B_55KGT_20230813_1_L2A", "2024/6/S2B_55KGT_20240618_0_L2A"]
OTHERS = ["2023/10/S2B_55KGT_20231022_0_L2A", "2025/8/S2B_55KGT_20250802_0_L2A", "2025/7/S2B_55KGT_20250703_0_L2A",
          "2023/10/S2A_55KGT_20231017_0_L2A", "2024/10/S2A_55KGT_20241011_0_L2A"]
BLUE, GREEN, RED, INFRARED = "B02", "B03", "B04", "B08"

# The water, a band at a time from 400 to 700 nm: the same tables as lib/optics.cap, which says where they are from.
NM = np.arange(400, 701, 10.0)
TAKES = np.array([663, 473, 454, 495, 635, 922, 979, 1060, 1270, 1500, 2040, 3250, 4090, 4340, 4740, 5650, 6190, 6950, 8960, 13510,
                  22240, 26440, 27550, 29160, 31080, 34000, 41000, 43900, 46500, 51600, 62400]) * 1e-5
PLANTS = np.array([687, 828, 913, 973, 1000, 944, 917, 870, 798, 750, 668, 618, 528, 474, 416, 357, 294, 276, 291, 282, 236, 252, 276,
                   317, 334, 356, 441, 595, 502, 329, 215]) * 1e-3
OWN_BACKSCATTER = 0.5 * 0.00288 * (NM / 500) ** -4.32
EDGES = {BLUE: (460, 525), GREEN: (543, 578), RED: (650, 680)}
SAND = np.interp(NM, [400, 490, 560, 665, 700], [0.38, 0.47, 0.52, 0.56, 0.57])  # wet sand: 0.9 of the dry, as measured here


def fetch(folder):
    kept = os.path.join(folder, "bands.npz")
    if os.path.exists(kept):
        return dict(np.load(kept))
    os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")

    def one(job):
        scene, band = job
        with rasterio.open(f"{SENTINEL}{scene}/{band}.tif") as f:
            col, row = ~f.transform * (EAST, NORTH)
            return f"{scene} {band}", f.read(1, window=Window(round(col), round(row), N, N))

    with ThreadPoolExecutor(12) as pool:
        got = dict(pool.map(one, [(s, b) for s in SMOOTH + OTHERS for b in (BLUE, GREEN, RED, INFRARED)]))
    with rasterio.open(HEIGHTS) as f:
        land = np.zeros((N, N), "f4")
        reproject(rasterio.band(f, 1), land, dst_transform=from_origin(EAST, NORTH, 10, 10), dst_crs="EPSG:32755",
                  resampling=Resampling.bilinear)
    got["land"] = land
    np.savez(kept, **got)
    return got


def seen(depth, water, sun=50, eye=5):
    """What the satellite would see of sand under so many metres of water: Lee and others, 1999."""
    plants, stain, particles = water
    takes = TAKES + plants * PLANTS + stain * np.exp(-0.0135 * (NM - 440))
    back = OWN_BACKSCATTER + particles * 532 / NM
    k = takes + back
    u = back / k
    down = 1 / np.cos(np.arcsin(np.sin(np.radians(sun)) / 1.34))
    up = 1 / np.cos(np.radians(eye) / 1.34)
    deep = (0.084 + 0.17 * u) * u
    r = deep * (1 - np.exp(-(down + 1.03 * np.sqrt(1 + 2.4 * u) * up) * k * depth))
    r += SAND / np.pi * np.exp(-(down + 1.04 * np.sqrt(1 + 5.4 * u) * up) * k * depth)
    r = np.pi * 0.5 * r / (1 - 1.5 * r)
    return np.array([np.interp(np.linspace(*EDGES[b], 30), NM, r).mean() for b in (BLUE, GREEN, RED)])


def fading(bands):
    """How fast blue and green fade over the sand, for each metre, with red for a ruler (0.97 a metre, there and back)."""
    out = []
    for s in SMOOTH:
        b, g, r, n = open_water(bands, s)
        bay = np.s_[60:760, 330:760]
        b, g, r, n = b[bay], g[bay], r[bay], n[bay]
        ok = (n < 0.03) & (r > 0.015) & (r < 0.25) & (g > 0.01) & (b > 0.01)
        depth = np.log(0.417 / r[ok]) / 0.97
        steps = np.arange(1, 3.2, 0.2)
        out.append([-np.polyfit(steps, [np.median(np.log(v[ok])[abs(depth - c) < 0.1]) for c in steps], 1)[0] for v in (b, g)])
    return np.array(out)


def open_water(bands, scene):
    """Reflectance, less that of deep water south of the island in the same picture."""
    v = [bands[f"{scene} {b}"].astype(float) / 1e4 for b in (BLUE, GREEN, RED, INFRARED)]
    return [x - np.median(x[1000:1150, 100:300]) for x in v[:3]] + [v[3]]


def fit_water(measured):
    """Stain and particles that best give the fading measured and deep water's green; the plants are the reefs' middle value."""
    steps = np.arange(1, 3.2, 0.2)

    def miss(p):
        water = (0.03, *p)
        deep = seen(60, water)
        light = np.log(np.array([seen(z, water) - deep for z in steps]))
        slope = [-np.polyfit(steps, light[:, i], 1)[0] for i in range(3)]
        return [(slope[0] - measured[0]) / 0.02, (slope[1] - measured[1]) / 0.02, (deep[1] - 0.0213) / 0.005]

    return (0.03, *least_squares(miss, [0.05, 0.01], bounds=([0, 0], [1, 0.2])).x)


def sea_floor(bands, water):
    """Depth at each cell: that at which the model gives the color seen. Red where red still reaches the sand, then green."""
    steps = np.concatenate([np.arange(0, 4, 0.05), np.arange(4, 30, 0.25)])
    table = np.array([seen(z, water) for z in steps]) - seen(60, water)
    every = []
    for s in SMOOTH:
        b, g, r, n = open_water(bands, s)
        glint = np.maximum(n, 0) * 0.6
        g, r = np.maximum(g - glint, 1e-3), np.maximum(r - glint, 1e-3)
        by_red = np.interp(-np.log(r), -np.log(np.maximum(table[:, 2], 1e-3)), steps)
        by_green = np.interp(-np.log(g), -np.log(np.maximum(table[:, 1], 1.5e-3)), steps)
        trust = np.clip((r - 0.015) / 0.04, 0, 1)
        every.append(trust * by_red + (1 - trust) * by_green)
    middle = np.median(every, 0)
    near = (middle > 1) & (middle < 6) & (np.median([bands[f"{s} {INFRARED}"] for s in SMOOTH], 0) < 300)
    tides = [np.median((z - middle)[near]) for z in every]
    level = np.array([z - t for z, t in zip(every, tides)])
    print("tide in each picture, m from their middle:", np.round(tides, 2))
    print("one picture's depth against another's, m:", round(float(np.median(level.std(0)[near])), 2))
    z = ndimage.median_filter(np.median(level, 0), 3)
    return np.where(z > 9, ndimage.gaussian_filter(z, 4), ndimage.gaussian_filter(z, 0.6))


def main(folder, out):
    bands = fetch(folder)
    measured = fading(bands)
    print("blue and green fade, 1/m, picture by picture:\n", measured.round(3))
    water = fit_water(np.median(measured, 0))
    print("plants, stain at 440 nm, particles' backscatter at 532 nm, 1/m:", np.round(water, 4))
    print("deep water, blue green red: model", seen(60, water).round(4))
    depth = sea_floor(bands, water)

    color = np.stack([np.median([bands[f"{s} {b}"] / 1e4 for s in SMOOTH], 0) for b in (RED, GREEN, BLUE)], -1)
    near = np.median([bands[f"{s} {INFRARED}"] / 1e4 for s in SMOOTH], 0)
    red, blue = color[..., 0], color[..., 2]
    growing = (near - red) / (near + red + 1e-3)
    sea = (near < 0.10) & ~((growing > 0.3) & (near > 0.06))
    for wanted, least in ((False, 4), (True, 400)):  # specks of land, and shadows that look like water
        named, n = ndimage.label(sea == wanted)
        small = 1 + np.where(ndimage.sum(sea == wanted, named, range(1, n + 1)) < least)[0]
        sea ^= np.isin(named, small)
    sand = ~sea & (blue > 0.13) & (growing < 0.35)
    wet = ndimage.uniform_filter(np.mean([bands[f"{s} {INFRARED}"] < 1000 for s in SMOOTH + OTHERS], 0), 3)
    inland = ndimage.distance_transform_edt(~sea) * 10
    land = bands["land"]

    # Beaches: ASSUMED to rise 6 in 100, to about 3 m. The height map is too coarse for them and counts the trees behind.
    beach = np.minimum(0.06 * inland + 0.1, 2.6 + 0.004 * inland)
    beach = np.where(sand & (wet > 0.05), np.minimum(beach, 1.6 - 1.6 * wet), beach)
    trees = np.maximum(np.minimum(land, 2.2 + 0.35 * np.maximum(inland - 15, 0)), np.minimum(1.2 + 0.05 * inland, 3))
    high = np.where(sea, np.minimum(-depth, -0.05), np.where(sand, np.maximum(beach, np.where(land > 8, land, 0)), trees))

    dry = np.median(color[sand & (inland > 15) & (blue > 0.4)], 0)
    print("dry sand sends back, red green blue:", dry.round(3))
    bare = sand & (land < 12)
    color[bare] = np.maximum(color[bare].mean(-1) / dry.mean(), 0.8)[:, None] * dry

    # So that the smooth curve lib/place.cap draws through the cells goes through the heights themselves.
    through = np.clip(ndimage.spline_filter(high, order=2), ndimage.minimum_filter(high, 3) - 0.3, ndimage.maximum_filter(high, 3) + 0.3)
    high = 0.25 * high + 0.75 * through

    shades = np.sqrt(np.clip(color[~sea], 0.004, 1))
    some = np.random.default_rng(1).choice(len(shades), 20000)
    palette, _ = kmeans2(shades[some], 255, seed=3, minit="++")
    palette = palette[np.argsort(palette.sum(1))]
    code = np.zeros((N, N), "u1")
    code[~sea] = cKDTree(palette).query(shades)[1] + 1

    colors = np.vstack([[[0, 0, 0]], np.round(palette**2 * 65535)]).astype(int)
    heights = np.clip(np.round((high + 100) / 0.02), 0, 65535).astype(int)
    write(out, colors, heights, code)


def write(out, colors, heights, code):
    """Whole numbers as text, which is all that a Capstan program takes from a file: lib/place.cap reads them."""
    def line(numbers):
        return " ".join(map(str, numbers)) + "\n"
    with open(out, "w") as f:
        f.write(f"# Keel place 2: {N} by {N} cells of 10 m; corner {EAST} east, {NORTH} north, UTM zone 55 south\n")
        f.write("# Then 256 colors, red green blue. Then heights, 1/50 m above -100 m, each less the one to its west.\n")
        f.write("# Then color numbers in runs: color + 256 times how many more cells have it.\n")
        f.write(line([N, 10000]))
        f.write(line(colors.ravel()))
        for row in heights:
            f.write(line(np.diff(row, prepend=0)))
        for row in code:
            starts = np.flatnonzero(np.diff(row.astype(int), prepend=-1))
            f.write(line(row[starts].astype(int) + 256 * (np.diff(starts, append=N) - 1)))


if __name__ == "__main__":
    main(*sys.argv[1:3])

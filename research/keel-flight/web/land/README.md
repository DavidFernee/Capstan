# Land from open data

Cuts a piece of real country for a game: colour from Sentinel-2, heights from the Copernicus DEM, every tree from Meta and WRI's canopy
heights, and roads, water, buildings and power lines from Overture Maps. It works for any place these cover. No key or account is needed.

```sh
pip install numpy rasterio pyproj pyarrow shapely scipy opencv-python-headless mercantile mgrs
python3 land.py scenes -38.04 144.47 2026/12        # which satellite pictures there are, clearest first
python3 land.py fetch avalon.json FOLDER            # download only what the place needs
python3 land.py cut avalon.json FOLDER PAGE         # make the pictures and land.bin; about a minute
```

`avalon.json` describes a place. `lat` and `lon` are the game's middle, `ahead` the true bearing of the game's forward direction, and `level`
the height that counts as nought. Boxes are metres, x behind and z to the left, as least x, least z, most x, most z: `wide` for the horizon,
`far` for the country with heights, `field` for the closest picture, and `level_ground`, if there is one, for an airfield to be made flat. Close pictures, 2 m to a pixel, are cut within
`reach` of `route`. `crowns: false` leaves the trees out of the pictures, for a game played on the ground among its own trees; they are still
listed in `land.bin`. `kimberley.json` is such a place: a plain beside a river gorge, with no buildings.

| Made | What it is |
|---|---|
| `wide.jpg`, `far.jpg` | the colour of the ground, out to the horizon and nearer; the root of the light it gives back, over .45 |
| `field.jpg`, `g_X_Z.jpg` | the same close up, 1 m and 2 m to a pixel; each `g` is a square 2,048 m wide |
| `water.png` | where there is water |
| `land.bin` | gzip: a line of JSON saying where each list starts, then heights, trees, buildings and pylons |

**What is real and what is not.** Colour is seen at 10 m to the pixel. Anything finer in the close pictures is worked out: roads and roofs are
drawn from their outlines, crowns from the tree heights, and grass and soil are invented.
A page that shows the land must carry the credits in [SOURCES.md](../../SOURCES.md). Check each licence again before a public release.

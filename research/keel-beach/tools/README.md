# How the map is made

`make_place.py` reads nine Sentinel-2 pictures and the Copernicus height map, and writes `places/whitehaven.place`.

1. **How fast light fades.** Over the sand of the bay, red is the ruler: water itself takes nearly all of it, 0.97 for each metre of depth, down and back up. The table is what blue and green then do.

   | Picture | Blue, 1/m | Green, 1/m |
   |---|---|---|
   | 17 August 2024 | 0.233 | 0.298 |
   | 13 July 2024 | 0.259 | 0.315 |
   | 13 August 2023 | 0.262 | 0.311 |
   | 18 June 2024 | 0.248 | 0.304 |

2. **What is in the water.** The stain and the particles that best give that fading, and deep water's green, by Lee's model.
3. **Depth.** For each cell, the depth at which the model gives the color seen, by red where red still reaches the sand and by green beyond. Each picture's tide is taken out, and the middle of the four is kept.
4. **Land.** Color is the middle of the four pictures. Height is the Copernicus map, which counts the trees. Beaches are given an assumed slope, because the map is too coarse for them.

The file is whole numbers written as text, 32 on a line, because the compiler refuses programs that pick bytes out of a file from outside. In order: the rows (1200) and the cell's side (10000 mm); 256 colors of three numbers; then for each row, the first height and how each next cell differs from the one before it (0.02 m steps from 100 m below); then for each row, runs of one color, as the color number plus 256 times the cells in the run less one. Color 0 is sea. Every number is checked as it is read.

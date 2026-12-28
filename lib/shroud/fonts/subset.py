"""Cuts the Figtree fonts down to the letters Shroud ships.

    python3 -I lib/shroud/fonts/subset.py Figtree-Medium.ttf Figtree-Bold.ttf

The two arguments are the upstream TrueType files, weights 500 and 700 of Figtree 2.002, from
https://github.com/erikdkennedy/figtree. Needs fontTools. Outlines and advances are unchanged.
Characters the fonts lack are left out, and Shroud draws them as the font's empty box.
"""
import os
import sys

from fontTools import subset
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
# Latin-1, then the quotation marks, dashes, bullet, ellipsis, euro sign, French ligatures and arrows.
LETTERS = [*range(0x20, 0x7F), *range(0xA0, 0x100), 0x152, 0x153, 0x2013, 0x2014, 0x2018, 0x2019, 0x201A,
           0x201C, 0x201D, 0x201E, 0x2022, 0x2026, 0x20AC, 0x2190, 0x2191, 0x2192, 0x2193]
UNUSED = ["GPOS", "GSUB", "GDEF", "kern", "DSIG", "STAT"]

for source, name in zip(sys.argv[1:3], ("Figtree-Medium", "Figtree-Bold"), strict=True):
    font = TTFont(source, recalcTimestamp=False)
    options = subset.Options(hinting=False, layout_features=[], name_IDs=[0, 1, 2, 13, 14], notdef_outline=True)
    options.drop_tables += UNUSED
    cutter = subset.Subsetter(options)
    cutter.populate(unicodes=LETTERS)
    cutter.subset(font)
    font.save(os.path.join(HERE, name + "-Latin.ttf"))

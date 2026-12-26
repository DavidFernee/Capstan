"""Cuts the displays' fonts down to the letters they draw (hud_char in lib/shroud/hud.cap).   subset.py FOLDER, with the files named below in it, from
github.com/google/fonts (ofl/barlowcondensed, ofl/b612, ofl/overpass). Needs fontTools."""
import os, sys
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
HERE = os.path.dirname(os.path.abspath(__file__))
LETTERS = ''.join(map(chr, range(32, 127))) + '\u2019\u2018\u201c\u201d\u2013\u2026\u00b7\u00b0\u00d7\u00e9\u2212\ufffd'
FONTS = [('BarlowCondensed-Medium.ttf', 'BarlowCondensed-Medium', {}), ('BarlowCondensed-SemiBold.ttf', 'BarlowCondensed-SemiBold', {}), ('B612-Regular.ttf', 'B612-Regular', {}), ('B612-Bold.ttf', 'B612-Bold', {}),
         ('Overpass[wght].ttf', 'Overpass-SemiBold', {'wght': 600}), ('Overpass[wght].ttf', 'Overpass-ExtraBold', {'wght': 800})]
for source, name, at in FONTS:
    font = TTFont(os.path.join(sys.argv[1], source))
    if at: font = instancer.instantiateVariableFont(font, at)
    how = subset.Options(hinting=False, layout_features=[], name_IDs=[0, 1, 2, 13, 14], notdef_outline=True); how.drop_tables += ['GPOS', 'GSUB', 'GDEF', 'kern', 'DSIG', 'STAT']
    cut = subset.Subsetter(how); cut.populate(text=LETTERS); cut.subset(font); font.save(os.path.join(HERE, name + '-Latin.ttf'))

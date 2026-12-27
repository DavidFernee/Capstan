"""Cuts the typefaces pages are shown in down to the Latin, Greek and Cyrillic letters.   subset.py FOLDER, with the files
named below in it, from github.com/google/fonts (ofl/figtree, ofl/newsreader, ofl/jetbrainsmono). Needs fontTools."""
import os, sys
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
HERE = os.path.dirname(os.path.abspath(__file__))
LETTERS = [*range(0x20, 0x7F), *range(0xA0, 0x180), 0x192, *range(0x2C6, 0x2DE), *range(0x384, 0x3CF), *range(0x400, 0x460), *range(0x2010, 0x2028), *range(0x2030, 0x2040), 0x2044, 0x20AC,
           0x2116, 0x2122, *range(0x2190, 0x219A), *range(0x2200, 0x2270), *range(0x2500, 0x2580), 0x25A0, 0x25CF, 0x2713, 0x2717, 0xFFFD]
FONTS = [('Figtree[wght].ttf', 'Page-Sans', {'wght': 400}), ('Figtree[wght].ttf', 'Page-Bold', {'wght': 700}), ('Newsreader[opsz,wght].ttf', 'Page-Serif', {'wght': 420, 'opsz': 16}),
         ('Newsreader[opsz,wght].ttf', 'Page-SerifBold', {'wght': 700, 'opsz': 16}), ('Newsreader-Italic[opsz,wght].ttf', 'Page-Italic', {'wght': 420, 'opsz': 16}), ('JetBrainsMono[wght].ttf', 'Page-Mono', {'wght': 400})]
for source, name, at in FONTS:
    font = instancer.instantiateVariableFont(TTFont(os.path.join(sys.argv[1], source)), at)
    how = subset.Options(hinting=False, layout_features=[], name_IDs=[0, 1, 2, 13, 14], notdef_outline=True); how.drop_tables += ['GPOS', 'GSUB', 'GDEF', 'kern', 'DSIG', 'STAT']
    cut = subset.Subsetter(how); cut.populate(unicodes=LETTERS); cut.subset(font); font.save(os.path.join(HERE, name + '.ttf'))

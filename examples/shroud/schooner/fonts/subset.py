"""Cuts the mockups' fonts down to the letters they draw.   subset.py FOLDER, with the files named below in it, from
github.com/google/fonts (ofl/figtree, ofl/newsreader, ofl/spectral, ofl/barlowsemicondensed, ofl/jetbrainsmono). Needs fontTools."""
import os, sys
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
HERE = os.path.dirname(os.path.abspath(__file__))
# English, then what the other languages of western Europe add.
LETTERS = ''.join(map(chr, [*range(32, 127), *range(0xC0, 0x100)])) + '\u0152\u0153\u201e\u201a\u00ab\u00bb\u00a1\u00bf\u20ac' + '\u2019\u2018\u201c\u201d\u2013\u2026\u00b7\u00b0\u00d7\ufffd'
FONTS = [('Figtree[wght].ttf', 'Figtree-Medium', {'wght': 500}), ('Figtree[wght].ttf', 'Figtree-Bold', {'wght': 700}),
         ('Newsreader[opsz,wght].ttf', 'Newsreader-Text', {'wght': 450, 'opsz': 20}), ('Newsreader[opsz,wght].ttf', 'Newsreader-Display', {'wght': 500, 'opsz': 72}),
         ('Spectral-Italic.ttf', 'Spectral-Italic', {}), ('BarlowSemiCondensed-Medium.ttf', 'BarlowSemiCondensed-Medium', {}),
         ('BarlowSemiCondensed-SemiBold.ttf', 'BarlowSemiCondensed-SemiBold', {}), ('JetBrainsMono[wght].ttf', 'JetBrainsMono-Regular', {'wght': 450})]
for source, name, at in FONTS:
    font = TTFont(os.path.join(sys.argv[1], source))
    if at: font = instancer.instantiateVariableFont(font, at)
    how = subset.Options(hinting=False, layout_features=[], name_IDs=[0, 1, 2, 13, 14], notdef_outline=True); how.drop_tables += ['GPOS', 'GSUB', 'GDEF', 'kern', 'DSIG', 'STAT']
    cut = subset.Subsetter(how); cut.populate(text=LETTERS); cut.subset(font); font.save(os.path.join(HERE, name + '-Latin.ttf'))

# Lettering: Capstan's own typefaces

David asked for this on 28 December 2026: "Let's start designing our own (secure fonts). We'll
have 30-50 we ship with it". This page covers what exists. Nothing in Capstan uses these fonts yet;
Shroud keeps the fonts it has until David chooses.

## What "secure" means here

The word was not spelled out, so it is read in two ways, and both are built.

1. **The file cannot carry an attack.** A Capstan font file has no offsets, no tables that must
   agree, no glyphs made of other glyphs and no programs. See [FONT-FILE.md](FONT-FILE.md).
2. **The letters cannot be passed off as each other.** Capital I has bars, small l has a tail, 1
   has a flag and a foot, and 0 has a stroke through it. `rn` is never pulled together into `m`.
   A test measures 21 pairs in every font and fails if two of them are more than 80% the same.

What a font cannot do: tell a Latin a from a Cyrillic а, which are the same shape in every
ordinary typeface. That is a check on the text, not on the letters, and belongs to Shroud's rules
for names and addresses ([SHROUD-UNICODE-TEXT-POLICY.md](../research/SHROUD-UNICODE-TEXT-POLICY.md)).
O and Q differ only by the tail of the Q, as they do in other typefaces.

## What there is

| Typeface | Styles | For |
|---|---|---|
| Fairlead | Regular, Medium, Bold | text, menus, buttons |
| Fairlead Code | Regular, Bold | code; every letter 600 thousandths of an em wide |

Each has the 343 characters in [COVER.txt](COVER.txt): the Latin alphabet with the accents of
Western, Central and Northern European languages and Turkish. Greek, Cyrillic, Vietnamese and
every other script are not drawn yet. There are no italics yet.

Every letter was drawn for Capstan, as strokes in `lib/lettering`. None was traced or taken from
another font. The name Fairlead was searched for on 28 December 2026 and no typeface was found
with it; that is a web search, not a trademark search.

## The code

| File | What it does |
|---|---|
| `lib/lettering/pen.cap` | turns strokes into outlines, in whole numbers |
| `lib/lettering/sans.cap`, `signs.cap` | the drawings: letters, figures, punctuation, accents |
| `lib/lettering/kern.cap` | works out which pairs of letters to move closer |
| `lib/lettering/typefaces.cap` | the weights and widths that are shipped |
| `lib/lettering/safefont.cap` | the font file, its reader, and drawing with it |
| `lib/lettering/truetype.cap` | the same fonts as `.ttf`, for other programs |

To make the files:

```
bin/capstan build lib/shroud/*.cap lib/lettering/*.cap tools/lettering/lettering.cap -o build/lettering
python3 -I tools/lettering/make.py OUT_DIR
```

`tests/lettering/check.py build/capstanc CC [CFLAGS...]` runs the checks.

## Not done

- Shroud does not read this file yet. It can open the `.ttf` files unchanged, without the letter
  pairs, which it does not support.
- The reader is tested, not proved.
- No hinting: on a screen with few dots the letters are only as sharp as Shroud's smoothing.

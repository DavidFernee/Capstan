# The Capstan font file

A `.capfont` file is one typeface in one style. The reader is `safe_font_read` in
`lib/lettering/safefont.cap`; `tests/lettering/check.py` holds a second one, written from this
page.

## Why not .ttf

A TrueType or OpenType file is a set of tables that point into each other, with glyphs that can be
built from other glyphs and, in many fonts, small programs. Attacks have used each of these:

| Attack | What it used |
|---|---|
| [CVE-2025-27363](https://ubuntu.com/security/CVE-2025-27363), FreeType, "may have been exploited in the wild" | glyphs made of parts, in variable fonts |
| [CVE-2023-41990](https://securityaffairs.com/156557/intelligence/operation-triangulation-undocumented-hardware-feature.html), Apple, in the Operation Triangulation attack on iPhones | a font instruction, part of the programs a font may carry |

Capstan's memory safety already stops such a file from corrupting memory. This format goes
further: a file has no way to write down the thing that was attacked.

| Not in the file | So it cannot |
|---|---|
| offsets | send the reader anywhere |
| glyphs made of glyphs | nest, loop or multiply |
| programs | run |
| tables that repeat a fact | disagree with themselves |
| optional or ignored parts | hide anything: a leftover byte is a refusal |

## Layout

Every number is unsigned with its high byte first. Units are thousandths of an em, y up.

| Bytes | Meaning | Allowed |
|---|---|---|
| 8 | `CAPFONT1` | exactly this |
| 1 | length of the name | 1 to 40 |
| n | the name | A to Z, a to z, 0 to 9 and single spaces, none first or last |
| 2, 2, 2 | ascent, descent, gap between lines | 1 to 2000; 0 to 2000; 0 to 2000 |
| 2 | number of letters | 1 to 4096 |

For each letter:

| Bytes | Meaning | Allowed |
|---|---|---|
| 3 | character | higher than the one before; not a hidden character (below) |
| 2 | width | 1 to 3000 |
| 1 | number of contours | 1 to 64; 0 for a space, and only for a space |

For each contour, 2 bytes with the number of points (3 to 512; 1024 in one letter; 262,144 in the
font), then 4 bytes for each point: 6 bits that are 0, 1 bit that is 1 if the edge passes through
the point and 0 if it is the control point of a curve, 12 bits for x plus 1024, and 13 bits for y
plus 4096. A contour starts on its edge, never has two control points in a row, closes by itself,
and is not flat. Letters are filled by the nonzero rule.

Last, 2 bytes with the number of letter pairs (up to 8192), and for each pair, in rising order: the
place in the list of the first letter (2 bytes), of the second (2 bytes), and how much closer they
stand (1 byte, 1 to 200). The file ends there and is at most 2 MiB.

## Rules that protect people

- A character that is not a space must draw something with some area.
- U+FFFD, the mark for a missing or hidden character, must be there.
- **Hidden characters may not be given a picture**: controls, the soft hyphen, zero-width
  characters, characters that reorder text, fillers, variation selectors, tags, surrogates,
  private use and noncharacters. The list is `safe_hidden`.

## All or nothing

A file that breaks any rule gives no font. The reader never repairs, skips or guesses, so two
readers cannot come to different views of the same file. The test compares both readers on 55,979
damaged fonts, including every change of a single byte in a small font.

## Limits

- 4,096 letters is too few for Chinese or Japanese in one file. Raising it is a new version.
- There is no signature. Which fonts a program trusts is for the program or the package.
- The format says nothing about shaping, which Arabic, Hindi and other scripts need.

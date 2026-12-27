- **Halyard opens PNG pictures.** `lib/halyard/png_read.cap` reads every colour type and depth, interlaced or
  not, with its own unpacker (`lib/halyard/inflate.cap`), written from the published formats. It gives pixels
  and nothing else: names, places, text, profiles and anything after the end are left behind. What may be
  unpacked is worked out from the picture's size first, so a small file cannot become a large one.
- **No file can make the PNG decoder fail.** For every operation in it that could stop a program, and every
  loop, `tools/hol_halyard_check.py` writes down why it cannot, and `lib/hol/halyard.cap` proves it in the HOL
  kernel: 635 statements. `docs/media/SECURITY-PROOF.md` says exactly what is claimed, what is trusted and
  what is left out.

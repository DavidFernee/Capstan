- **Halyard opens PNG pictures.** `lib/halyard/png_read.cap` reads every colour type and depth, interlaced or
  not, with its own unpacker (`lib/halyard/inflate.cap`), written from the published formats. It gives pixels
  and nothing else: names, places, text, profiles and anything after the end are left behind. What may be
  unpacked is worked out from the picture's size first, so a small file cannot become a large one.
- `docs/media/SECURITY-PROOF.md` says what Halyard's security proof will claim and what it leaves out.

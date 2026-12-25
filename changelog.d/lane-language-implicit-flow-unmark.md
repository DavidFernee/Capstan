- `unmark()` (decision 10 of 13 December 2026, IMPLICIT-FLOW-V0.1 R7): an audited decoder, by
  the pinned SHA-256 of its text (`decoder_pins` in `compiler/seachest_pin.cap`), may turn a
  `Tainted int` or `Tainted bool` it decoded into an unlabelled number; never text, bytes, a list
  or an optional, and never in any other file. Every site is an AUDIT warning, the laundering
  analysis keeps treating the number as input, and `scripts/decoder-pins.py` holds the site count
  to `tests/unmark_ceiling.txt` (0). Compound assignment no longer drops a label (`k += b`).
  Adversarial reject tests cover unmarking outside a decoder, forged decoder paths, closures,
  shadowing, text, lists, optionals and label laundering through generics, fields, maps, lists,
  optionals and operators; `tests/decoder_adversarial/` attacks from inside a scratch-pinned decoder.

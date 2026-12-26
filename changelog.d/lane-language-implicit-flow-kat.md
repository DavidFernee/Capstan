- Seachest's known-answer tests take their vectors as program text (IMPLICIT-FLOW-V0.1 step 3b-2,
  decision 19): the harnesses generate a file of requests (`tests/seachest/katfile.py`,
  `kat_lines()`) that is built with each test program, instead of writing them to standard input,
  so Seachest's interfaces, which take ordinary bytes, are unchanged. The jitter, timer and timing
  captures validate their parameters instead of decoding them byte by byte. `tests/seachest/`
  leaves the transitional list except the interactive ACVP runner, which moves with Seachest's
  labelled interfaces in step 3b-3.

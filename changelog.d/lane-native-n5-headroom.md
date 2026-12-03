- capstanc writes its output after the compilation has returned, so the program's syntax
  tree and checker are unreachable while the output text is joined, and the range
  analysis's probe passes no longer join output they discard. The native compiler now
  compiles itself in a 49 MiB heap, down from 55 MiB, restoring N5's margin under 64 MiB.

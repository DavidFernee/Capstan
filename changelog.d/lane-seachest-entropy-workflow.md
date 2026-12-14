- The weekly `seachest-entropy` workflow now assesses the CPU-jitter noise source Seachest
  ships: the 64 MiB walk (8,388,608 words), sampled through the module's own code
  (`tests/seachest/jitter/capture.cap`, `sc_jitter_open` and `sc_jitter_take`), so each process
  calibrates and discards its first sample as production does. Until now it assessed candidate
  walks of at most 16 MiB at fixed step counts, so no SP 800-90B run had covered the shipped
  source. `tests/seachest/jitter/collect.py` builds the capture itself (natively on Linux, with
  the C backend and bin/capstan's compiler flags on macOS) and records every process's calibration in `machine.txt`; the capture
  prints its calibration after the samples. The restart test runs verbose, and
  `tests/seachest/jitter/restart_xmax.py` says which row or column holds X_max. The matrix is
  three runs each on Linux and macOS; the header gives the cost, the chance-failure rate (at
  most about 1% per assessment) and why re-running an assess job proves nothing, and no longer
  says the source was reverted (#810), since it was re-landed in #817.

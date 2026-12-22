- The nightly CCAM v0.1 correspondence replay (`lib/hol/replay_ccam_tests.cap`) reads the checkpoint
  through its exported accessors, as the end-to-end slice replay does; it had stopped compiling when
  `Checkpoint` became opaque.

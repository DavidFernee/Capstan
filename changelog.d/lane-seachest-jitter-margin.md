- Seachest's CPU-jitter source accepts a walk length only when it spreads the samples in two
  consecutive calibration blocks, not one. A process's first fraction of a second can time
  more variably than what follows: on a simulated 100 ns clock about 1 fresh start in 30
  calibrated to 1,024 steps on one block and then failed its repetition count test, which
  made `tests/seachest/jitter/check.py` flaky.

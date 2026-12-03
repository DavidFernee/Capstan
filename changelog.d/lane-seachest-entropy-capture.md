- New workflow `seachest-entropy` (run by hand, and weekly): it captures 1,000,000 sequential and
  1,000 x 1,000 restart samples from candidate CPU-jitter walks on GitHub's Linux and macOS
  runners (`tests/seachest/timer/capture.cap`, `collect.py`), then assesses them with NIST's
  SP800-90B_EntropyAssessment at the commit ENTROPY.md records (non-IID track and restart
  tests).

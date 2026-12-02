- Seachest timer probe (`tests/seachest/timer/`): every CI run now records the clock's
  resolution and quantum on that machine, and how concentrated the jitter walk's samples are
  at 64 to 16,384 steps. These figures are the data for calibrating the CPU-jitter noise
  source to the timer (#804). The probe makes no entropy claim.

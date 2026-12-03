- Seachest timer probe (`tests/seachest/timer/`): CI records each machine's clock (quantum,
  read cost, kernel clock source, hypervisor flag) and, for the jitter walk at 64 to 16,384
  steps, min-entropy estimates and runs of identical samples for two sample definitions.
  These are the data for calibrating the CPU-jitter noise source to the timer (#804). The
  probe makes no entropy claim.

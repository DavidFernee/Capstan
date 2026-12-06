- Seachest: the jitter entropy source walks 64 MiB of memory, up from 16 MiB, on every
  platform with no smaller fallback. On Apple silicon the 16 MiB walk gave 4.1 to 4.3 bits per
  sample in a probe, and 64 MiB 5.2 to 6.0. A fresh SP 800-90B assessment of the 64 MiB walk
  is still to be done.

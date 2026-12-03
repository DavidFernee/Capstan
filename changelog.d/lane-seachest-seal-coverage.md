- Seachest's integrity seal covers more of a native executable: the ELF header and program
  headers, everything emitted from Seachest's block to the end of data (the runtime's literals
  and the collector's root list, safepoint table and descriptors), the one-byte strings, the
  file names, and the fixed words that hold build-time pointers (a new fixed word,
  ND_SEACHEST_PRE, records the file-name range). Changing any of them fails the integrity test.

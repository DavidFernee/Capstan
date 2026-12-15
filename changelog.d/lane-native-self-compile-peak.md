- The native compiler compiles itself within a much smaller heap (N5: about 43 MiB where it
  needed 59 MiB of its 64 MiB budget). Near the heap limit (more than an eighth of it bumped),
  the native collector's sweep merges every run of two or more dead blocks into one block,
  so that the holes between long-lived blocks serve requests larger than any one dead block;
  far from the limit, dead blocks keep their sizes for exact reuse as before. The C generator
  keeps no text from its range-analysis passes, whose output it discards, and after checking
  the compiler shares equal types among the syntax tree's nodes. Generated C and native
  executables are unchanged.

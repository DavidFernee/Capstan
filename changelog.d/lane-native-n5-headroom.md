- The generated C names the source file in a `#line` directive only when the file changes
  (a `#line` with a number alone keeps the last file named). Naming it at every statement
  made the output, and a self-compilation's heap, grow with the length of the source paths:
  the output for the compiler is about 27% smaller at CI's path length. capstanc also writes
  its output after the compilation has returned, so the syntax tree and checker are
  unreachable while the output is joined, and the range analysis's probe passes no longer
  join output they discard. The native compiler now self-compiles in 53 to 55 MiB at path
  roots of 20 to 50 characters; before, it needed 59 to 72 MiB, depending on the machine
  and path, against N5's 64 MiB limit.

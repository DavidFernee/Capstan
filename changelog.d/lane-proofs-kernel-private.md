- HOL kernel: the kernel's internal helpers (`k_mk_thm` and 55 others) are `private` to
  `lib/hol/kernel.cap`. Before, a file importing the kernel could call `k_mk_thm` and obtain
  `|- F` with no hypotheses. Tests try the unchecked constructors from outside and check that
  only `hol_` and `raw_` functions leave the kernel. The kernel also passes `--strict` again.

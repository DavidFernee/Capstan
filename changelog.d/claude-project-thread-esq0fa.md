- **Lean proof of the CCAM to x86-64 compiler.** The Lean package now proves that a compiler from
  CCAM v0.1 to x86-64 is correct for every valid program, with every trap and the step and depth
  limits, and that its code never faults. The compiler is a Lean function that follows
  `verification/ccam_native_x64.cap`; a new test checks that both give the same assembly.
  `docs/architecture/LEAN-COMPILER-PROOF.md` states what is and is not covered.

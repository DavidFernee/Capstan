- **Lean proof of the CCAM to x86-64 compiler.** The Lean package now proves that a compiler from
  CCAM v0.1 to x86-64 is correct for every valid program, with every trap and the step and depth
  limits, and that its code never faults. The code generator's own Capstan source
  (`verification/ccam_native_x64.cap`) is read into Lean and proved to write that compiler's assembly,
  whenever it returns; a new test compares whole files. A second theorem goes from the source of the
  direct backend (`verification/ccam_direct_elf.cap`), which needs no assembler or linker, to the running
  process: whenever it answers `ok`, a process started from the bytes it gives ends with the result, trap and
  step count that the program means.
  `docs/architecture/LEAN-COMPILER-PROOF.md` states what is and is not covered.
- **Lean proof that the CCAM evaluator follows the model.** The evaluator's own Capstan source
  (`verification/ccam_core.cap`, `verification/ccam_calls.cap`) is read into Lean as syntax trees, and
  every step and every whole run of a valid v0.1 program is proved to end as the Lean model says. The
  validator is proved to accept only valid programs, and an accepted program to start in the model's
  first state. The validator is also proved to answer every program, valid or not, without ever
  stopping on a runtime check. For a program without calls, the older model in `Machine.lean` is proved to be the same
  machine. New tests fail if the source and the trees differ, or if Lean and Capstan disagree on what the source
  does. `docs/architecture/LEAN-EVALUATOR-PROOF.md` states what is covered and what stays trusted.
- **Lean meaning of scalar Capstan.** Rules for whole numbers, `bool`, variables, calls, branches and loops,
  with a proof that a program has one meaning, and that every CCAM program laid out as the lowering lays it out
  does what the source means, down to a process started from the direct backend's file. That the lowering's own
  source gives that layout is not proved yet. `docs/architecture/LEAN-LOWERING-PROOF.md` states the limits.
- **Lean model of inheritance.** The rules of the inheritance design are modelled in Lean, and two
  statements are proved: only a guarding child, code in its file and a parent's running method can refer
  to the parent object inside it, and no value of one class is ever taken for another. For each of five rules a
  program shows what goes wrong without it. `docs/architecture/LEAN-INHERITANCE-PROOF.md` states the limits.
- **The machine code record is checked on every pull request.** `tools/artifact_evidence.py` now runs in
  `tests/run.sh`: it builds the recorded program again and compares it with the record, the proved model
  and the theorem's constants. The record had gone stale, and is pinned again, with its theorem proved
  again, on current code. `--write` pins it after a change to `compiler/native.cap` or `lib/native/rt.cap`.
- **The route to a proof of the whole compiler** is set out in
  `docs/architecture/COMPILER-CORRECTNESS-ROUTE.md`: the claim, what is proved, and the steps left.

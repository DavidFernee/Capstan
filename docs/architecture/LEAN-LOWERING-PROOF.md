# Lean: what a scalar Capstan program means, and that its translation does it

This is the first half of step 4 of [the route](COMPILER-CORRECTNESS-ROUTE.md). It is Lean only; the
proof of record stays HOL (RFC section 22, D1).

## What is proved

Files are in `verification/lean/CapstanVerification/Scalar/`.

* **The meaning** (`Meaning.lean`). Rules that say what a scalar program does: whole numbers, `bool`,
  local variables, calls and recursion, `if`, `while`, `for`, `break`, `continue`, `return`, and the
  short-circuit operators. They name no register, no instruction and no limit. `Call.det` proves that a
  function called with the same values never means two things.
* **Which instructions belong to which source** (`Layout.lean`). `ProgramAt fns P` says that the CCAM
  v0.1 program `P` is the translation of the functions `fns`, instruction by instruction, in the form
  that `verification/ccam_lowering.cap` gives.
* **The translation does what the source means** (`Works.lean`). `program_works`: if `ProgramAt fns P`,
  then every run of `P` that ends has stopped at the step limit or the call depth limit, or at a check
  that fails in the source with the same code, or with the value that the source gives.
* **Down to the process** (`Process.lean`). `source_to_process` joins this with
  `direct_backend_correct`: a process started from a file that the direct backend made for `P` ends by
  itself, never by a fault, and shows one of those three things.

`countdown_gives_zero` applies the theorem to a small program with a loop, given in full, so that
`ProgramAt` is known to hold of something. Its instructions were compared once by hand with what
`ccam_lowering.cap` gives for the same source, and are the same.

## What is not proved

* **The lowering itself.** That `ccam_lowering.cap` gives a program for which `ProgramAt` holds is the
  second half of step 4. Until then this is a theorem about a relation, not about the code that runs.
* **The checker.** The meaning starts at a tree in which names are resolved. Two rules cover what the
  checker refuses: reading a variable that has no value, and reaching the end of a function that promises
  a value. Both give a failed check in the source and in the machine.
* **Programs that do not end.** The rules give such a program no result. The theorem then says that
  every run stops at a limit, and nothing more.
* **When a limit is reached.** The source has no limits, so the theorem allows a stop at a limit
  anywhere.
* **The rest of the language**: text, output, structs, lists and maps are not in CCAM v0.1.
* **The match with HOL.** `lib/hol/cap_sem.cap` gives a meaning to a smaller subset. The two have not
  been compared by proof.

## How to check it

```
cd verification/lean
lake build CapstanVerification --wfail
lake env lean AxiomAudit.lean
```

The theorems rest on `propext`, `Classical.choice` and `Quot.sound` only.

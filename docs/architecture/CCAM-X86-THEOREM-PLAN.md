# The CCAM-to-x86-64 theorem: a plan

Status: **proposal for the owner. Nothing here is proved, and no proof work has been done on it.**
Written by the proofs sub-agent of the review session (9 December 2026) after reading
`compiler/native.cap` on `lane/native/codegen-speed` (commit `21bf7b55`, "S1, held"),
[E2E-SLICE.md](E2E-SLICE.md), RFC §22 (D2, D3, D5), the headers of `lib/hol/x64m.cap` and the
[HOL-KERNEL.md](HOL-KERNEL.md) rows of the slice's libraries. The proofs of theorems 4 to 6 were
not re-read line by line: what "survives" below is judged from their statements and must be
confirmed by whoever does the work.

## Where things stand

- Theorems 4 to 6 run from a `cap_sem` tree to the code of a model compiler (`CE`, `CSX`, `FNC`)
  that mirrors `native.cap` construct by construct. Theorem 4 is a tree induction, theorem 5 an
  induction on `EXEC`'s fuel. Step 7 compares the model's bytes with `native.cap`'s on six programs.
- S1 changes two shapes in `native.cap`: a right operand that is a literal or a local is loaded
  straight into `rcx` (no `push rax` … `mov rcx, rax; pop rax`), and an `if` or `while` condition
  branches on the comparison's flags (no `setcc; movzx; test; je`). Both are inside `CE` and `CSX`,
  so theorems 4 and 5, the step-7 models, the #871 record and the frame-bound fixture are all
  stated about bytes S1 no longer emits. Its commit says so and touches none of them.
- [CCAM-CORRESPONDENCE.md](CCAM-CORRESPONDENCE.md) now proves the other half: for a `cap_sem`
  function, CCAM v0.1 running the list `SEL s 0 nv` halts with the returned value, or stops with
  `integer_overflow`, after exactly `STEPS n s st` steps (`fsim_fn`). The inductions on the tree and
  on the fuel are in that proof.
- **`native.cap` does not consume CCAM.** It compiles the checked AST. (The emitter of
  [CCAM-NATIVE-BACKEND.md](CCAM-NATIVE-BACKEND.md) does consume CCAM, but it is another program,
  with a slot and an initialised flag per register.) A CCAM-to-x86-64 theorem therefore needs a
  model compiler *from CCAM code*, and a decision about which emitter it describes.

## What the theorem should state

Define in HOL (D2) a function `NC` from a CCAM v0.1 function to a list of `x64m` instructions,
and a relation `REL asg s x` between a CCAM state `s` and a machine state `x`, where `asg` says, at
each CCAM pc, where each live register is:

| location | meaning | used for |
|---|---|---|
| slot `d` | `mem (rbp + d)` holds it | the `nv` variable registers (`SLOT x`, as today) |
| `rax`, `rcx` | the register holds it | the value just computed; a right operand |
| pushed, depth `i` | the `i`-th word above `rsp` | a left operand kept across a non-trivial right operand |
| immediate `w` | not in the machine; the value is `w` | a `const_i` not yet used (S1's direct literal) |
| alias of slot `d` | not copied; equals the slot | a `move` from a variable not yet used (S1's direct local) |
| flags, condition `cc` | the bool is `cc` of the last `cmp` | `lt_i`, `eq_i`, `lt_i; not_b` feeding a `branch` (S1's fused branch) |

The theorem (`nsim`), for every CCAM function that satisfies a well-formedness predicate `WF`:

> if `REL` holds at entry and CCAM, after `n` steps without reaching the step limit, has halted
> with `Halt(Int64 v)`, then some run of the machine on `NC`'s code reaches `ret` with `rax = v`;
> if it has stopped with `integer_overflow`, some run reaches the panic call.

It is proved by induction on `n` from one lemma per *group* of CCAM instructions (a group is what
one x86 template implements: `add_i` with its operands' locations; `lt_i` or `eq_i`, an optional
`not_b`, and the `branch` that consumes the bool; `move` to a variable; `jump`; `ret`). A group
whose x86 code is empty (a deferred `const_i` or `move`, a comparison kept in the flags) changes
only `asg`. This is a stuttering simulation: CCAM steps are counted, x86 steps are not.

**Why this is proved once.** The lemma for a group is about locations, not about which source
construct produced the group. S1 is one choice of `asg` (immediate and alias for direct right
operands, flags for conditions); the old shape is another (everything through `rax` and pushes);
a later change that keeps temporaries in more registers is a third. Each needs only that `NC`'s
choice satisfies `WF`, not a new simulation proof. There is no tree induction and no fuel
induction in it: for code that came from `cap_sem`, those are in `ssim_fn`.

`WF` should say what makes deferral sound: a deferred register is read once, by the group that
materialises it, before the slot it aliases is written; nothing between a `cmp` and its `jcc`
writes the flags; pushes and pops are balanced within a statement; no call lies between the two
operands of a pair. For `SEL`'s output these follow from its shape (every temporary is written
once and read once, in stack order); that is a small tree induction on `SEL`, separate from `nsim`.

The end-to-end statement for the subset is then `fsim_fn` composed with `nsim`, and `cap_sem`
remains scaffolding as D3 says. `nsim` alone is the theorem stated from CCAM.

## What it needs from the code generator

1. **A decision on the emitter.** Either `native.cap` stays an AST compiler and step 7 compares its
   bytes with the encoding of `NC (SEL tree)` (as today with `FNC`), or it is replaced by the
   emitter generated from `NC` (D2's end state). In both cases every choice S1 makes must be a
   function of the CCAM code: "direct" must mean "the right operand's code is one `const_i` or one
   `move` from a variable register", which is what `nx_direct` accepts inside the subset (folded
   constants and globals are outside it), and "fused" must mean "a bool register written by
   `lt_i`/`eq_i` (and `not_b`) whose only reader is the next `branch`".
2. **`<=`.** CCAM lowers `a <= b` to `lt_i d, b, a; not_b d', d`; S1 emits `cmp rax, rcx` and
   `jg`. `NC` must recognise the pair as one group with condition LE. Nothing changes in the values.
3. **One map from variables to slots.** Today variable `x` is CCAM register `x` and slot
   `SLOT x`, in order of first declaration, as `new_slot` allocates. `ccam_lowering.cap` gives a
   local the next fresh register among the temporaries instead. Before "variables' registers"
   (item 2 of CCAM-CORRESPONDENCE.md's list) is done, decide which numbering the frame follows.
4. **The end of the body.** `native.cap` ends a body with `mov rax, 0` and the epilogue; the CCAM
   lowering ends it with `trap`, and `fsim_fn` says so. Either the theorem assumes the body returns
   on every path (if the checker requires that of an `int` function), or the two are reconciled.
5. **The step limit.** x86-64 has none. `nsim` should assume the limit is not reached
   (`snz + STEPS n s st <= mx`, as `fsim_fn` does), or the native profile should drop the limit.
   `flim` describes the other case on the CCAM side only.
6. **Traps with no x86 counterpart** (uninitialised or wrongly typed register, pc out of range):
   `WF` excludes them for validated CCAM, or `fsim_fn` does for code from `SEL` (it ends in one of
   three outcomes, none of these).
7. **The stack bound.** S1 pushes less. The bound the prologue's limit check is proved against
   must be the maximum push depth of `asg`, not the tree's `DEPTH`.
8. **The pinned records.** `tests/native/e2e_tv.py`, `verification/artifacts/a871/EVIDENCE.json`,
   the theorem in `lib/hol/x64enc_eval_tests.cap` and the frame-bound fixture are stated about the
   old bytes. The pull request that lands S1 regenerates them from the new model, and says that
   this re-pinning is its point.

## Which of today's lemmas survive

| Today | After |
|---|---|
| `x64.cap`: OF of `add`, `sub`, `imul` | unchanged |
| `x64cmp.cap`: `SETL_C`, `SETLE_C`, `SETE_C` (theorem 1) | the flag facts are what the fused branch needs; add the same for `jcc` and for the inverse conditions. `x64m.cap` has E, NE, L, LE; it lacks GE and G |
| `x64m.cap`: the machine, the step rule of each instruction, push/pop, the checked-operation block | unchanged; `I_MOVI` and `I_LOAD` already take any register, so the direct loads into `rcx` need encodings, not new semantics |
| `compile_e.cap`, `compile_s.cap`: `CE`, `CSX` | replaced by `NC`. The list lemmas (placement, `APPEND`, lengths) carry over and are the same as `CPL`'s |
| `ce_correct.cap`: `CORR` by tree induction | the induction goes. The frame relation `FR`, the separation condition `SEP` and the per-instruction run lemmas become parts of `REL` and of the group lemmas |
| `cs_correct.cap`: `SC n` by fuel induction, with `while` | replaced by `ssim_fn` on the CCAM side and the step-indexed `nsim`. The lemmas for a store to a slot and for `jmp` carry over; `test; je` is no longer emitted for the subset's conditions |
| `fuel.cap` | not used by the new route |
| `fn_frame.cap`, `fn_correct.cap`: prologue, limit check, epilogue, `fn_ok`, `fn_ovf` | carry over almost whole: the prologue establishes `REL` for the entry frame (`CINIT`), the body is `nsim`, the epilogue is as it is |
| `stack_budget.cap` | the statement stays; the bound is redefined (item 7) |
| `e2e_model.cap`, `e2e_tv.py`, `tools/e2e_tree.cap` | the machinery stays; the model becomes `NC (SEL tree)` |
| `cap_calls.cap`, `ce_calls.cap`, `call_frame.cap` (calls) | not read for this note; they are built on `CE` and need the same decision |

## The cheaper alternative, and why not

Theorems 4 and 5 could be re-proved for S1's shape directly: one more case in `CE` (a direct
right operand) and a fused form of the condition in `CSX`. That is less work now. It is redone at
every later change of shape, it stays stated from `cap_sem` and not from CCAM (D3), and it leaves
the CCAM correspondence unused.

## Order of work, if the proposal is taken

1. Fix items 1 to 5 above with the owner; they change the statement.
2. `NC`, `asg`, `REL` and `WF` as definitions, with `NC (SEL tree)` evaluated on the six corpus
   programs and compared with S1's bytes by the existing step-7 driver. No proof yet; this shows
   the model is the right one before anything is proved about it.
3. The group lemmas, then `nsim` by induction on the number of CCAM steps.
4. `WF` for `SEL`'s output; the function theorem from `fn_frame.cap`'s prologue and epilogue.
5. The composition with `fsim_fn`; then the manifest and the replay budget (D5).

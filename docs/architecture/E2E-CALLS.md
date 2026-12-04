# End-to-end slice, stage 2: calls and divergence (design)

**Status:** design, 1 December 2026, native-path lead session (claim G2(a), G2(d) and G5 on #25).
Stage 1 is [E2E-SLICE.md](E2E-SLICE.md) (theorems 1 to 7, merged; replay within CI resources,
RFC D5, merged as #727). This page fixes what stage 2 proves and how, before the proofs are
written, so that the statements can be reviewed first.

## What stage 2 adds

1. **Calls.** A program is a list of functions `f0 .. fk`, each with parameters and a body in the
   current subset. Expressions gain `CALL f [e1 .. em]`: arguments evaluated left to right, then
   the callee runs in a fresh store holding its parameters (Capstan has no globals in this
   subset), and the call's value is what the callee returns (0 if its body ends). Recursion,
   mutual recursion included, is allowed.
2. **Divergence (G2(a)).** Theorem 6 says nothing when fuel runs out. Stage 2 states the
   function theorem so that a program that runs forever in the semantics runs forever on the
   machine, unless it reaches the permitted stack-overflow stop. Nested functions may reach and
   execute `ret`; the terminal normal outcome is the outermost return to `I_HALT`.
3. **The call-depth limit.** Native code checks the stack limit in every prologue. The semantics
   gains no depth limit of its own; instead the theorem allows the machine to stop at the
   stack-overflow stop at any call, as the RFC's profile allows for `call_depth_exceeded`. This is
   the one place where the machine may do less than the semantics, and it is stated, not hidden.
4. **`OKS` from the checker (G2(d)).** A program the checker accepts, in the subset, is well formed
   (`OKS`): proved per program by the same translation-validation route as theorem 7 first, then
   in general.

## The semantics

Fuel stays, because it keeps every definition total and every proof an induction on a number:

```
EVALC n P e st : (status, (value, steps))      status 0 value, 2 stopped, 3 out of fuel
EXECC n P s st : (status, (store, value))      as EXEC, with P the function table
```

`EVALC` and `EXECC` are defined together by recursion on `n`. A call uses one unit of fuel and
runs the callee's body with what is left. `EXEC` of stage 1 is `EXECC n P s st` for a program
with no calls, proved as a lemma, so theorems 4 to 6 carry over rather than being re-proved.

Divergence is defined from fuel alone: `DIVERGES P s st` holds when `EXECC n P s st` is out of
fuel for every `n`. Fuel monotonicity (`lib/hol/fuel.cap`, proved in stage 1) extends to `EXECC`:
more fuel never changes a result that did not run out.

### Progress

- Step 1, definitions: done (`lib/hol/cap_calls.cap`). `EV`, `EVC`, `STEPC`, `EXECC`, `CALLR`, and the
  constructors `CALL`, `ACONS` and `ANIL`. `EV` reads leaves exactly as `EVAL` does, so that the
  agreement theorem below holds for every tree without calls, not only well-formed ones.
- Step 1, agreement for expressions: **proved** (`ev_agree`):
  `|- !e P g st i acc. NC e ==> EV e P g st i acc = (COND (FST (EVAL e st)) 0 2, (SND (EVAL e st), acc))`,
  by tree induction. `EV` takes an operator's result as `EVAL` gives it (flag to status, value as is).
- Step 1, agreement for statements: **proved** (`exec_agree`):
  `|- !n P s st. NC s ==> EXECC n P s st = EXEC n s st`, by induction on the fuel from a congruence
  (`step_cong`: `STEPC P g s st = STEP g2 s st` when `NC s` and `g`, `g2` agree on trees without calls)
  and `nc_kids` (both children of a tree without calls have none). **Step 1 is complete**: on programs
  without calls the semantics with calls is stage 1's, so theorems 4 to 6 carry over unchanged.
- Step 2, expressions: **proved** (`ev_mono`): if `g2` agrees with `g` wherever `g` has fuel enough,
  then `EV e P g2 ... = EV e P g ...` wherever the latter has fuel enough. By tree induction, each call,
  list cell and operator split on whether a sub-result ran out of fuel (then so did the whole).
- Step 2, statements: **proved**. `stepc_mono` handles one `STEPC` by the statement's tag, using
  `ev_mono` for its expression. Then by induction on the fuel:
  `|- !n m P s st. ~(FST (EXECC n P s st) = 3) ==> EXECC (n + m) P s st = EXECC n P s st` (`exec_mono`).
  `DIVERGES P s st` is defined as running out of fuel for every amount of fuel. **Step 2 is complete.**
- Step 3, the instructions: **done** (`lib/hol/x64m.cap`), option 1 below, as no one objected on #741.
  `I_RET` pops a word and continues at its `w2n`; `I_CALL t` pushes `n2w` of the index after it and
  jumps to `t`; `I_ADDI r w` is `add r, imm32` (the caller's `add rsp, 8n`); `I_HALT` steps to itself
  and stands for the runtime's caller (the outermost function's return address points at it; the
  compiler never emits it). Code addresses in the model are instruction indices; the byte-level
  link is translation validation's (`e2e_model.cap` will encode `I_CALL` and `I_ADDI` when the model
  compiler first emits them, so that the encoding is tested when it is added). The step rule of each
  is proved (`x64m_tests.cap`). No theorem of stage 1 used `ret` stepping to itself: theorems 5 and 6
  state that the run reaches a state whose instruction is `ret`, which still holds, so they stand
  unchanged; the CI run of this branch re-checks them against the new `STEPM`.
- Step 3, call and return: **proved** (`x64m.cap`). `call_step`: after `I_CALL t`, the pc is `t`,
  `rsp` is 8 lower and the new top of the stack holds `n2w (SUC pc)`. `ret_step`: with `n2w k` at
  the top of the stack and `k < 2^64`, `ret` continues at `k` with `rsp` 8 higher. `call_return`:
  a callee that reaches its `ret` with `rsp` and the return slot as the call left them continues the
  caller at the instruction after the call, with `rsp` as it was before the call.
- Step 3, the return slot: **proved** (`lib/hol/call_frame.cap`, `ret_slot`):
  `|- 8 * SUC j < EXP 2 64 ==> ~(rr = PA j rr)`. The return address a call leaves at the callee's
  entry `rsp` is none of the push addresses below it, so theorem 6's "memory outside the frame is
  unchanged" keeps it, and `call_return` applies when the callee reaches its `ret`.
- Step 3, a whole call: **proved** (`call_frame.cap`, `call_run`). After `I_CALL k`, any run `m` of
  the callee that reaches `ret` with `rsp` as on entry and memory unchanged outside its `L` push
  addresses (`8 L < 2^64`), which is what theorem 6 gives, brings `RUNM (SUC (SUC m))` to the
  instruction after the call, with `rsp` as before the call and every other register and all of
  memory as the callee left them. Composing it with theorem 6 is then a matter of instantiating.
- Next: step 3, the frames: the callee's prologue after a `call`, parameters at
  `[rbp + 16 + 8(n-1-i)]`, and the epilogue's `ret` returning to the caller with `rsp` restored.

### Step 3: what `ret` means in the model

`native.cap` evaluates and pushes each argument in order, then `call`s; parameter `i` of `n` is read at
`[rbp + 16 + 8(n-1-i)]` (above the frame, in the caller's pushes), and the caller drops them with
`add rsp, 8n`. In stage 1, `I_RET` steps to itself: reaching `ret` ends the run, and theorems 4 to 6
use that (a run that has reached `ret` stays there for any larger step count). With calls, `ret` must
pop the return address and continue the caller. Two ways:

1. **Change `I_RET` to pop and jump, with a sentinel return address for the outermost function**
   (an index holding a halting instruction, so a whole program's run still ends). Theorems 4 and 5
   never execute `ret`; theorem 6's statement is about reaching `ret` and needs restating as "reaches
   the `ret` at the epilogue's end", with stability coming from the halting instruction after the
   outermost return. Cost: re-checking theorem 6 and the `ff_run` frame proofs against the new step.
2. **Keep `I_RET` and add `I_RETP` (pop and jump)**, both encoded as `c3`. Stage 1 stands untouched;
   stage 2's compiler emits `I_RETP`. Cost: two model instructions with one encoding, so translation
   validation and the in-logic encoder (G3) must treat them as the same bytes, and the model's
   `ret` has two meanings that a reviewer must keep apart.

**Recommendation: option 1.** One instruction, one meaning, matching the hardware; the re-checking
is mechanical (theorem 6's runs already stop at the `ret`, and `RUNM`'s step count up to it does not
change). Option 2 is cheaper now but leaves a permanent ambiguity in the trusted statement of what
the machine does. Review welcome before step 3 starts.

## The machine side

- The machine model (`x64m`) gains `call rel32`, the callee's prologue and the caller's argument
  pushes, as `native.cap` emits them (SysV is not used inside a Capstan program; arguments are on
  the stack, as today). `RUNM k` already counts steps.
- **Simulation with a measure.** Theorem 6 is a forward simulation per fuel `n`. Stage 2 states, for
  every `n`: if `EXECC n` ends (status 0, 1 or 2), the machine reaches the matching outcome; and if
  it is out of fuel, the machine runs at least `n` steps without reaching `I_HALT`, a panic or the
  stack-overflow stop, or reaches the stack-overflow stop. A nested `ret` is not a terminal
  outcome: it returns to its caller. Taking this for every `n` gives divergence
  preservation: a program that diverges in the semantics runs for ever on the machine (or stops
  at the depth limit). Because `STEPM` is a function, the target is deterministic, and the forward
  simulation gives refinement in both directions (G2(c)).

## Step 4: the compiler model with calls

What `native.cap` emits, and so what the model compiler must emit:

- **Variables.** A function with `m` parameters reads parameter `x < m` in place, at
  `[rbp + 16 + 8(m-1-x)]` (`arg_disp`), and local `x >= m` at slot `x - m`, `[rbp - (16 + 8(x-m))]`
  (`new_slot`). The model gets `VD m x = COND (x < m) (n2w (16 + 8 (m-1-x))) (SLOT (x - m))`, so
  `VD 0 x = SLOT x`: stage 1 is the case `m = 0`.
- **A call** `CALL f [e1 .. en]` at depth `d`: for each argument, its code then `push rax`
  (the argument is at depth `d + i` while the next is computed); then `call (ENT f)`; then
  `add rsp, 8n` when `n > 0` (`tdrop`). The value is in `rax`. `ENT : num -> num` is where each
  function's code starts, a parameter of the theorems: they assume `AT code (ENT f) (FNC .. (P f) ..)`
  for every `f` the program calls, as theorem 6 assumes its own code is in place.
- **The compilers** `CEC m ENT` and `CSXC m ENT` are new constants. Rather than restating stage 1, the
  agreement lemma `NC e ==> CEC 0 ENT e k = CE e k` (and the same for statements) is proved by tree
  induction, as `ev_agree` was, so the stage-1 compilers stay as they are.

The theorems, stated per fuel `n` as theorem 6 is, with `FNOK n` meaning "every function, entered
at its `ENT` with arguments on the stack and enough stack, ends as `EXECC n` says or reaches the
stack-overflow stop":

- **4'.** `FNOK n` ==> the code of an expression with calls, run from a state matching the store,
  ends with `rax` the value when `EV` (at fuel `n`) gives a value, at a panic when it traps, at the
  stack-overflow stop, or (when `EV` is out of fuel) runs at least as many steps as calls made.
- **5'.** The same for statements, as theorem 5 with `EXECC`.
- **6'.** `FNOK n` for every `n`, by induction on `n`: the body of each function is a statement
  whose calls use fuel `n - 1`, so 5' at `n - 1` gives 6' at `n`. Divergence follows: if
  `DIVERGES P s st`, then for every `n` the machine runs at least `n` steps without `I_HALT`,
  panic or the stack-overflow stop, unless it reaches the stack-overflow stop. Nested returns
  can occur during those steps.

Built on step 3's `call_run` for the return, and `fn_frame.cap` for the callee's frame above the
caller's pushes (the frame lemmas take the entry `rsp`, so a frame above another is the same lemma
at a lower `rsp`).

### Step 4 progress

- The compiler with calls: **defined** (`lib/hol/compile_c.cap`): `VD`, `ISLEAF`, `NARGS` and `CEC`,
  as above (an empty argument list, `ANIL`, emits no code; `add rsp` only when there are arguments).
- Agreement with stage 1: **proved**, `|- !e E k. NC e ==> CEC e 0 E k = CE e k` (`cec_agree`), by
  tree induction from `VD 0 x = SLOT x` (`vd_zero`).
- The call equations: **proved** (`cec_call`, `cec_acons`, and `NARGS`/`ISLEAF` on `ACONS` and `ANIL`),
  the layout that theorem 4' walks.
- Statements and functions with calls: **defined and agreeing with stage 1** (`lib/hol/compile_sc.cap`).
  `CSXC t b pm E k` is `CSX` with `CEC` for expressions and `VD pm` for stores. `FNCC` is `FNC` with
  `CSXC` for the body; the prologue and epilogue are unchanged, since the caller pushes the arguments
  and the callee reads them in place. Proved: `NC t ==> CSXC t b 0 E k = CSX t b k` (`csxc_agree`)
  and `NC tq ==> FNCC desc data lim so nv 0 E tq k = FNC desc data lim so nv tq k` (`fncc_agree`).
- Next: theorem 4' for `CEC`, then 5' for `CSXC` and 6' for `FNCC`.

#### Theorem 4', as it will be stated

`CORRC n P E pm e` extends theorem 4's `CORR e` with fuel `n`, the program `P` and its entries `E`:

- **Hypotheses:** `CORR`'s hypotheses (code `CEC e pm E k` at `k`, the pc at `k`, `FR`, `SEP`,
  the pushes fit), plus `FNOK n P E`: every function `f`, entered at `E f` by a call with its
  arguments pushed, behaves as `EXECC n P (P f)` says on the store of its arguments, or reaches the
  stack-overflow stop.
- **Conclusion,** by the status of `EV e P (EXECC n P) st 0 acc` (the semantics at the same fuel):
  - `0`: the pc is `k + LENGTH (CEC e pm E k)`, `rax` holds the value, and `rsp` and `rbp` are as
    before.
  - `2`: the instruction at the pc is the panic.
  - `3` (out of fuel): no claim at this `n`. Divergence comes from 6' at every `n`, not from 4'.
  - Or, at any call: the pc is at the stack-overflow stop.
- **Memory:** unlike stage 1, a call's frame writes below the caller's pushes. So the memory clause
  is "unchanged at every address that is not a push address `PA j rsp` with `j` below the stack's
  depth bound". The bound is the one the prologue's limit check (`rsp` against `[data + lim]`)
  guarantees. Stating that bound as a hypothesis on the entry `rsp`, rather than as a fixed `DEPTH`,
  is the one real change from theorem 4.

The proof is one tree induction, as for theorem 4. The `CALL` case runs the argument list (each
`ACONS` is theorem 4' for the head, a push, then the tail at depth + 1), then `I_CALL`, then
`FNOK` for the callee, and `call_run` brings it back after the call. `NC` subtrees reuse theorem 4
through `cec_agree`.

#### Theorem 4', the three things stage 1 did not need

Working the statement through against `fn_correct.cap` and `native.cap` settles three points.

1. **Where the functions are.** `PROGAT code P E NP NV DS data lim so` says every function's code is
   in place: `!f. AT code (E f) (FNCC (DS f) data lim so (NV f) (NP f) E (P f) (E f))`, with `NP f`
   parameters, `NV f` slots and descriptor `DS f`. The data block, the limit offset and the
   stack-overflow stop are shared by the whole program, as `native.cap` emits them.
2. **How much stack a call may write.** In stage 1 an expression writes only its own `DEPTH e`
   pushes. With calls, recursion makes the depth a run-time quantity, and the only bound is the
   prologue's check: a frame starts only if `R - 16` is not below the limit word `L`. A frame then
   writes at most `FR f = NV f + D f + 6` words below its entry `rsp` (slots, the body's pushes,
   saved `rbp`, descriptor and margin, as theorem 6's memory clause has them). With `F` a bound on
   every `FR f`, the budget is:

   `STKB R D F L` = `8 * D < 2^64`, `8 * D <= w2n R`, `F <= D`, and `w2n R + 8 * F <= w2n L + 8 * D`
   (stated without subtraction so that the arithmetic decision procedure decides its consequences;
   in the logic the frame bound is named `FM`, since `F` is falsity).

   So any frame that passes the check at a push address `PA c R` has `c + F <= D`, and every
   address the whole call tree writes is some `PA j R` with `j < D`. The memory clause of 4', 5'
   and 6' is "unchanged outside `PA j R`, `j < D`". A call made at push depth `c` passes the budget
   `D - SUC c` to the callee (the return address is the `SUC`), and `pa_add` turns the callee's
   clause into the caller's. **Proved** (`lib/hol/stack_budget.cap`): `stkb_call`,
   `|- STKB R (SUC c + D) FM L ==> FM <= D ==> STKB (PA c R) D FM L`, on `w2n_sub`,
   `|- bb + d = w2n rr ==> w2n (word_sub rr (n2w bb)) = d`. `F` and `D` are parameters of the theorems. `native.cap` leaves at least 256 KiB below the
   limit and refuses any frame above 8,192 words (64 KiB, CWE-121), so `F = 8192` is sound for
   every program it compiles; before this bound, a frame larger than the margin could pass the
   check and run past the guard page.
3. **A callee's store.** In the semantics a call runs its body on a fresh store: arguments in
   `0 .. m-1`, zero elsewhere. On the machine the parameters are the caller's pushes, but the
   slots are not cleared (only reference slots are), so a local starts with whatever was on the
   stack. The two agree only because no local is read before it is assigned, which the checker
   guarantees: every variable is initialised where it is declared (SPEC). The proof therefore
   takes a predicate `DA t pm`, "every variable `>= pm` that `t` reads is assigned first on every
   path", as a hypothesis on each function body, and proves once that
   `DA t pm ==> (!x. x < pm ==> st1 x = st2 x) ==> EXECC n P t st1` and `EXECC n P t st2` agree on
   their status and value. The front-end proof (item 3 of the plan) discharges `DA` for every
   program the checker accepts. **Expressions proved** (`lib/hol/da.cap`, `da_ev`): with `DAX e md AA`
   (e reads only variables in `AA`; `md` is 0 for an expression, 1 for an argument list), two stores
   agreeing on `AA` give the same `EV` result (in an argument list, the same status and arguments).
   **Statements proved** (`da_exec`): with `DS t md AA` (the variables assigned after `t`), a
   statement that `DS` accepts gives, on stores agreeing on `AA`, the same status and value and,
   when it ends normally, stores agreeing on what it assigned (`RESEQ`), at every fuel. Clearing the slots instead would also work, but it would add a
   store per local to every call to make up for a guarantee the checker already gives.

**Defined** (`lib/hol/fn_ok.cap`): `PROGAT code P E NP NV DS data lim so` (point 1), `ARGST mem R np st`
(the callee's store holds argument `x` at `R + 8 (np - x)` and zero above `np`), and
`FNOK n P E code NP FM L so` as below (for every budget `D`, since a callee gets a smaller share of
its caller's), and theorem 4' itself as the predicate `CORRC e`, with `ARITY e NP` (every call passes
`NP f` arguments), `SHP e 0` (`e` is an expression, with argument lists only as a call's
arguments, as `DAX`'s position has it: for a list, `EV`'s value is not the one left in `rax`, so
the statement would be false there), `FRC st s pm nt` (the frame holds the store at `rbp + VD pm x`) and `SEPC s D pm nt`
(no variable's address is a push address within the budget). Proved so far: `progat_at` (PROGAT puts
each function's code at its entry). `lib/hol/ce_calls.cap` proves it case by case: so far the leaves, `|- !cl. CORRC (LEAF cl)` (a literal, or a variable read at `rbp + VD pm x`, which `FRC` gives). Next: the operators, then the call case with its argument lists.

`FNOK n P E code layout F` is then: for every `f` and every entry state `s` (pc at `E f`, rsp `R`,
the arguments at `[R + 8 + 8 (NP f - 1 - i)]`, `STKB R D F L` for the limit word `L`), some run
reaches the stack-overflow stop, or reaches `ret` with `rsp = R`, `rbp` kept, memory unchanged
outside `PA j R` for `j < D`, and `rax`, the panic or nothing claimed as `EXECC n P (P f)` gives
status `1`/`0`, `2` or `3` on the arguments' store.

## Order of work

1. `EVALC`/`EXECC` with calls, and the lemma that they agree with stage 1 on call-free programs.
2. Fuel monotonicity for `EXECC`; `DIVERGES`.
3. The machine model's `call` and the callee frame; the frame lemmas of `fn_frame.cap` for a frame
   above another frame.
4. Expression correctness with calls (theorem 4'), statements (5'), functions with divergence (6').
5. Translation validation (theorem 7') on a corpus with calls and recursion, including a program
   that diverges (checked to run past a step bound) and one that reaches the depth limit.
6. Library-by-library replay of the new theorems within the D5 budget, and their entries in the
   key-theorem manifest (#736).

`for`, `break`, `continue`, `bool` values and `div`/`rem` (with the zero-divisor and `MIN / -1`
checks) follow as stage 3; they change no proof structure, only the cases.

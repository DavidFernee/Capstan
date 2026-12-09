# `cap_sem` related to CCAM v0.1 by proof

**Status:** four parts proved, 9 December 2026: integer expressions, comparisons, statements and
the function. This is step 3 of the
sequence in [RFC §22.4](NATIVE-COMPILER-ARCHITECTURE-RFC.md#224-sequence) (decision D3): the
end-to-end slice's source semantics, `cap_sem`, is to be re-based on CCAM v0.1 or related to it
by proof. This page takes the second route, says exactly what is proved, and lists what is left.
It is not a claim about the production compiler, the production lowering
(`verification/ccam_lowering.cap`) or the reference evaluator's code.

## The pieces

| File | What it holds |
|---|---|
| `lib/hol/ccam.cap` | A HOL model of the single-frame scalar fragment of CCAM v0.1 |
| `lib/hol/ccam_lower.cap` | The lowering of `cap_sem` integer expressions, and the simulation theorem |
| `lib/hol/ccam_cmp.cap` | The lowering of comparisons, and its simulation theorem `csim` |
| `lib/hol/ccam_stmt.cap` | The lowering of statements, the step count `STEPS`, and the simulation theorem `ssim` |
| `lib/hol/ccam_fn.cap` | The entry frame and the function theorem `fsim` |
| `lib/hol/ccam_limit.cap` | The step limit when it is reached: `run_limit` for the machine, `slim` for statements |
| `lib/hol/replay_ccam_tests.cap` | The independent replay of the model and of integer expressions, library by library (`tests/run.sh --full`) |
| `lib/hol/replay_ccam_stmt_tests.cap` | The same for comparisons, statements and the function (`tests/run.sh --full`) |

## The model of CCAM v0.1 (`lib/hol/ccam.cap`)

Written from [CCAM.md](CCAM.md) §§2–7 and read against the reference evaluator's
`ccam_machine_step` (`verification/ccam_core.cap`), whose order of checks it follows.

- **A frame** is its instructions `code : num -> instruction` with their count `ni`, its register
  type vector `tys` (1 int, 2 bool) with its length `nr`, and the step limit `mx`.
- **A state** `CMK ini ivf bvf pc sn stat hw hb`: register `q` is initialised when `ini q`, and
  holds the integer `ivf q` or the boolean `bvf q` according to its declared type (the
  evaluator's `CCAMRegister`). An Int64 is a 64-bit word read through `sval`, as in `cap_sem`.
  `stat` is the outcome: 0 running, 1 `Halt(Int64)`, 2 `Halt(Bool)`, 3 `HaltVoid`,
  4 `integer_overflow`, 6 `uninitialised_register`, 7 `invalid_register`,
  8 `register_type_mismatch`, 9 `step_limit_exceeded`, 10 `explicit_trap`, and the evaluator's two
  defensive stops (11, 12).
- **Instructions**, with the evaluator's opcodes: `const_i`, `const_b`, `move`, `add_i`, `sub_i`,
  `mul_i`, `eq_i`, `lt_i`, `not_b`, `jump`, `branch`, `ret`, `ret_void`, `trap`.
- **`CSTEP`** runs one instruction as CCAM.md §5 and the evaluator do: a stopped machine stays as
  it is; at the step limit it traps without counting a step; otherwise the step is counted, the
  operands are read left to right (index, then initialised, then type), arithmetic traps before
  the destination is checked, and a trap leaves `pc` at the trapping instruction. `CRUN n` runs
  `n` steps.

Proved: the step rule of every instruction; a stopped machine stays stopped under `CSTEP` and
`CRUN`; `CRUN (a + b) = CRUN b` after `CRUN a`; and what the state is after each instruction whose
checks pass: `const_i`, `move` of an int and `add_i`/`sub_i`/`mul_i` with and without overflow
(the rules the theorem below uses), and `lt_i`, `eq_i`, `not_b`, `jump`, `branch`, `ret` of an int
or a bool, `ret_void` and `trap` (used by the comparison, statement and function theorems below, except `ret` of a bool and
`ret_void`, which nothing uses yet).

**Not modelled**, so nothing here is a claim about it: `div_i` and `rem_i` (HOL has no signed
division yet; their opcodes stop the model with status 13, "outside this model"), `call` and every
frame but the entry one, the JSON format and structural validation, trap reasons as strings
(a number stands for the reason), and the evaluator's output instruction. The model is not
connected to the evaluator's code by a theorem: they agree by reading, and the evaluator is
compared with native code by the existing differential tests.

## The lowering (`lib/hol/ccam_lower.cap`)

It follows `ccam_lower_expression` in `verification/ccam_lowering.cap`: every sub-expression gets
a fresh register; a literal is `const_i`; a variable read is a `move` into a fresh register; and
`e1 op e2` is the code of `e1`, the code of `e2`, then `add_i`, `sub_i` or `mul_i` into a fresh
register. An expression therefore uses as many registers as it has instructions. Variable `x` of
`cap_sem` is register `x`.

- `LN e`: the number of instructions (and registers) of `e`.
- `LR e r`: the register holding `e`'s value when its registers start at `r`.
- `LAT e code k r`: `e`'s code is in `code` from index `k`, using registers from `r`.
- `IEX e`: `e` is an integer expression (literals, variables, `+`, `-`, `*`).
- `VLT e nv`: `e`'s variables are below `nv`.

## The theorem (`sim`)

For every tree `e`, all `code`, `ni`, `tys`, `nr`, `mx`, every store `st`, `nv`, `k`, `r` and
state `s`: **if**

1. `IEX e` and `VLT e nv`, and `LAT e code k r`;
2. `nv <= r`, `r + LN e <= nr` and `k + LN e <= ni` (the registers and the code exist);
3. every register below `r + LN e` is declared int;
4. every register `x < nv` is initialised and holds `st x`;
5. the machine is running with `pc = k`, and `CSTEPS s + LN e <= mx`;

**then**, for `S = CRUN (LN e) code ni tys nr mx s`:

- if `EVAL e st` gives a value: `S` is running, `pc = k + LN e`, the step counter has advanced by
  exactly `LN e`, register `LR e r` is initialised and holds exactly `SND (EVAL e st)`, every
  register below `r` is as it was (so hypothesis 4 still holds), and no boolean has changed;
- if `EVAL e st` stops (a checked `+`, `-` or `*` overflowed): `S` has stopped with
  `integer_overflow`.

It has no hypotheses and uses no axiom beyond the kernel's three. It is proved by tree induction
in the kernel (`tests/run.sh`, library `ccam_lower`, which asserts the statement word for word)
and re-derived by the independent checker (`replay_ccam_tests.cap`, run by `tests/run.sh --full`:
480 certificates, 2.9 million steps, none rejected, 5 minutes, 3 GB peak, measured at commit
`d70efa11`; the rules for `lt_i` to `trap` were added after that measurement and are replayed by
the same test from the next full run).

What the statement does **not** say:

- It is about `LAT`, a placement relation, not yet about a function that returns the instruction
  list; and nothing ties `LAT` to the bytes or the output of `verification/ccam_lowering.cap`.
- Hypothesis 3 asks that every register below `r + LN e` is an int (`simg`, below, asks it only
  of the variables and the expression's own registers); frames with boolean variables are
  outside both. Hypothesis 4 asks that the variables are initialised: `cap_sem` has no
  uninitialised variables, and definite assignment is the checker's job.
- It gives the trap's code, not its `pc`.
- The theorem is not in the key-theorem manifest ([KEY-THEOREMS.md](KEY-THEOREMS.md)) and has no
  Lean restatement yet (step 4).

`sim` is proved through a more general form, `simg`, whose third hypothesis asks for int
registers only where the expression needs them: the variables (below `nv`) and the expression's
own registers (`r` to `r + LN e`). Comparisons and statements use `simg`, because their frames
have bool registers between the int ones. `sim`'s statement is unchanged.

## Comparisons (`lib/hol/ccam_cmp.cap`, theorem `csim`)

A comparison is `e1 < e2`, `e1 <= e2` or `e1 == e2` with `e1` and `e2` integer expressions
(`BEX`); these are all the comparison forms `cap_sem` has. As `ccam_lower_expression` does, the
code is `e1`'s, then `e2`'s above `e1`'s registers, then `lt_i d, l, r` for `<`, `eq_i d, l, r`
for `==`, and `lt_i d, r, l ; not_b d + 1, d` for `<=`. `BN e` is the number of instructions and
registers, `BR e r` the result register, and `BAT e code tys k r` says the code is in place and
the registers are declared as the lowering declares them (the operands' int, the results bool).

`csim`: under `sim`'s hypotheses, read for `BEX`, `BAT` and `BN` and with int registers asked
only of the variables: if `EVAL e st` gives a value, then after exactly `BN e` steps the machine
is running at `k + BN e`, register `BR e r` is initialised, is declared bool, lies below
`r + BN e`, and holds T exactly when `SND (EVAL e st)` is not 0 (`cap_sem`'s test of a
condition), and every register below `r` is as it was; if `EVAL e st` stops, the machine has
stopped with `integer_overflow`. No hypotheses, no new induction.

Limits: `cap_sem`'s `==` compares the two words and CCAM's `eq_i` the two signed values; the
proof uses that `sval` is injective. `!=`, `>`, `>=`, `&&`, `||`, bool variables and bool
literals are not in `cap_sem`, so nothing is said of them.

## Statements (`lib/hol/ccam_stmt.cap`, theorem `ssim`)

As `ccam_lower_statement` does: `x = e;` is `e`'s code then `move x, r`; `s1 s2` is one code
after the other; `if (c) s1 else s2` is `c`'s code, `branch b, then, else`, `s1`, `jump join`,
`s2`; `while (c) s` is `c`'s code, `branch b, body, exit`, `s`, `jump top`; `return e;` is `e`'s
code then `ret r`; a skip is no code. Registers are handed out in order through the whole
statement and never reused in the text (a loop writes the same ones again each time round).
`SN s` and `SRN s` count instructions and registers, and `SAT s code tys k r` says the code is in
place with its registers declared.

**Declarations and definite assignment.** `cap_sem` has no declarations, so a variable is taken
to be declared by the first assignment to it, in order: with the variables below `dv` declared,
`x = e;` either assigns a declared variable (`x < dv`) or declares the next one (`x = dv`), as
Capstan's `int x = e;` declares and initialises at once. `DV s dv` is the number of variables
declared after `s`; what a branch or a loop body declares is out of scope after it (`DV` of an
`if` or a `while` is `dv`). `SOK s nv dv` says the statement is built from the constructors,
assigns only as above, with `x < nv`, and that what it assigns and returns are integer
expressions and its conditions comparisons, **over declared variables only**. So an expression
never names an undeclared variable, which is definite assignment by scope. Proved besides:
`dv <= DV s dv` (`dv_mono`).

**Fuel and steps.** `STEPS n s st` is the number of instructions the machine runs for
`EXEC n s st`. It is defined by recursion on the fuel alongside `EXEC`, case by case as the code
runs (an assignment is `LN e + 1` steps, or `LN e` when `e` stops; a loop that goes round is the
condition, the branch, the body, the jump back and the rest of the loop with the fuel that is
left). It is a definition, not a bound: it depends on the store, and it grows with the fuel only
as `EXEC` uses the fuel.

`ssim`: for every fuel `n`, statement `s`, `code`, `ni`, `tys`, `nr`, `mx`, store `st`, `nv`, `dv`,
`k`, `r` and state `sz`: **if** `SOK s nv dv` and `s` is not the inner node of an `if`;
`SAT s code tys k r`; `dv <= nv <= r`, `r + SRN s <= nr` and `k + SN s <= ni`; every register
below `nv` is declared int; every register below `dv` is initialised and holds `st`; the machine
is running with `pc = k`; and `CSTEPS sz + STEPS n s st <= mx`; **then**, for `S` the state after
exactly `STEPS n s st` steps:

- if `EXEC n s st` ends normally (status 0): `S` is running, `pc = k + SN s`, the step counter
  has advanced by exactly `STEPS n s st`, `DV s dv <= nv`, and every register below `DV s dv` is
  initialised and holds the new store;
- if it returns (1): `S` has halted with `Halt(Int64 v)`, `v` exactly the returned value, the
  step counter has advanced by exactly `STEPS n s st`, and the registers below `dv` hold the store
  at the return;
- if it stops on a failed check (2): `S` has stopped with `integer_overflow`.

The registers from `dv` to `nv` may be uninitialised before the statement: nothing is assumed of
them.

It has no hypotheses and uses no axiom beyond the kernel's three; it is proved by induction on
`n`, by cases on the statement, with the loop using the hypothesis twice (the body, then the loop
again).

What the statement does **not** say:

- **Out of fuel.** If `EXEC n s st` has status 3 the theorem says nothing at all about the
  machine. In particular it does not say that a source program that never ends makes the machine
  stop with `step_limit_exceeded`.
- **The step limit.** The theorem assumes the limit leaves `STEPS n s st` steps. When it does
  not, `slim` (below) says what the machine does.
- **Variables.** Every variable is an int held in the register of its number, below every
  temporary: `nv` registers are set aside for variables, where the production lowering gives a
  declaration the next fresh register where it stands, among the temporaries. Variables are
  declared in order of their numbers, and a number is reused by a later scope. Bool variables are
  outside it.
- **Other statements.** `+=`, `-=`, `for`, `break`, `continue`, calls and a `return` without a
  value are not in `cap_sem`.
- On a trap it gives the code, not the `pc` or the step count.
- It is about `SAT`, a placement relation (see the last section).

## The function (`lib/hol/ccam_fn.cap`, theorem `fsim`)

`CINIT np st sn` is a frame on entry: the registers below `np` (the parameters, CCAM.md §3)
initialised and holding `st`, every other register uninitialised, `pc = 0`, the step counter at
`sn`, running. The entry function of a program is `np = 0`, `sn = 0`. As
`ccam_lower_checked_program` does for a function that returns an int, the body's code is at
instruction 0 and a `trap` follows it. The parameters are the first `np` variables, the body
declares the rest (up to `nv`), and its temporaries start at register `nv`.

`fsim`: if `SOK s nv np`, `s` is not the inner node of an `if`, `SAT s code tys 0 nv`, `np <= nv`,
`nv + SRN s <= nr`, `SN s < ni`, `code (SN s)` is `trap`, the registers below `nv` are declared
int, and `sn + STEPS n s st <= mx`, then from `CINIT np st sn`:

- if `EXEC n s st` returns: after `STEPS n s st` steps the machine has halted with
  `Halt(Int64 v)`, `v` the returned value;
- if it stops on a failed check: after `STEPS n s st` steps it has stopped with
  `integer_overflow`;
- if it ends without returning, and `sn + STEPS n s st < mx`: after one more step it has stopped
  with `explicit_trap`.

With `np = 0` this is the entry function with local variables: every register starts
uninitialised and the body declares what it uses.

Limits: those of `ssim`; the trap's reason is not modelled; a void function (`ret_void` at the
end) is not covered; `call` is not modelled, so this is one frame.

## The step limit when it is reached (`lib/hol/ccam_limit.cap`)

About the machine alone, for any code: an instruction does not change the step counter
(`exec_steps`); a step counts at most one (`step_le`), and exactly one if it leaves the machine
running (`step_run`); a run of `j` steps is the same under two limits that both leave `j` steps
(`run_limit_free`); a machine still running after `j` steps has counted exactly `j`
(`run_count`). And `run_limit`: if the limit is `i` steps away (`mx = CSTEPS s + i`) and `mxz` is
any limit at least as far, then after more than `i` steps under `mx` the machine has stopped with
`step_limit_exceeded` if the `mxz`-machine is still running after `i` steps, and is otherwise
exactly where the `mxz`-machine stopped.

`slim`: under `ssim`'s hypotheses, but with `CSTEPS sz <= mx < CSTEPS sz + STEPS n s st` in place
of its limit hypothesis, after `STEPS n s st` steps:

- if `EXEC n s st` ends normally or returns: the machine has stopped with `step_limit_exceeded`;
- if it stops on a failed check: the machine has stopped with `step_limit_exceeded` or with
  `integer_overflow`.

`flim` is the same for a function from its entry frame `CINIT np st sn`, under `fsim`'s
hypotheses with `sn <= mx` in place of its limit hypothesis: if `EXEC n s st` returns and
`mx < sn + STEPS n s st`, the machine has stopped with `step_limit_exceeded`; if a check fails,
with that or with `integer_overflow`; and if the body ends without returning and
`mx <= sn + STEPS n s st` (so the trap after the body cannot run), one step later it has stopped
with `step_limit_exceeded`.

What these do **not** say:

- Which of the two it is when a check fails (the trap may come before or after the limit; `ssim`
  does not count the steps to a trap).
- **Non-termination is not connected to `step_limit_exceeded`.** `ssim`, `fsim`, `slim` and
  `flim` all start from an outcome of `EXEC n s st` other than "out of fuel". For a source
  program that never ends, `EXEC n s st` is out of fuel for every `n`, and nothing here says what
  the machine does: in particular not that it stops with `step_limit_exceeded`. What would
  connect them is a *partial-run* lemma: if `EXEC n s st` is out of fuel, the machine started as
  in `ssim` is still running after some number of steps that grows without bound with `n` (a
  lower bound `STEPSLOW n s st`, defined like `STEPS` but counting what has run when the fuel
  gives out, with `STEPSLOW n s st >= n` whenever `EXEC n s st` is out of fuel in a loop). With
  that, `run_limit` gives `step_limit_exceeded` for any limit once `n` is large enough. Neither
  the definition nor the lemma exists yet; `ssim`'s induction does not give it, because at
  outcome 3 it records nothing about the state.
- `ccam_limit` is not yet in the independent replay.

## Can the hypotheses hold together? (`lib/hol/ccam_inst.cap`)

A theorem whose hypotheses could never hold together would say nothing. These instances discharge
**every** hypothesis for a concrete expression, concrete code, register types and limits, from
the state with every register uninitialised, and work the conclusion out to a statement about the
machine's final state alone. Each has no hypotheses and is asserted word for word by its test.

| Instance | Program and code | What is proved of the final state |
|---|---|---|
| `sim_1_plus_2` | `1 + 2`: `const_i r0, 1`; `const_i r1, 2`; `add_i r2, r0, r1` | after 3 steps: running, `pc = 3`, 3 steps counted, register 2 initialised and holding the word 3 |
| `sim_overflow` | `min + min`, `min` the word 2^63 (signed value -2^63), the same instructions | after 3 steps: stopped with `integer_overflow` |
| `csim_1_lt_2` | `1 < 2`: `const_i r0, 1`; `const_i r1, 2`; `lt_i r2, r0, r1`, register 2 a bool | after 3 steps: running, `pc = 3`, 3 steps counted, register 2 initialised and holding T |

| `ssim_loop` (`lib/hol/ccam_prog.cap`) | `x = 0; while (x < 2) { x = x + 1; } if (x == 2) { x = 1; } else { x = 0; }`, fuel 6, 20 instructions, the variable in register 0 (declared by the first assignment), two bool registers | after 31 steps: running, `pc = 20` (the end of the code), 31 steps counted, register 0 initialised and holding the word 1. The loop goes round twice |
| `fsim_ret` (`lib/hol/ccam_prog.cap`) | the entry function `x = 1; return x + 2;`, fuel 3, six instructions and the fall-through `trap` | from the frame with every register uninitialised, after 6 steps: halted with `Halt(Int64 3)` |

For the two programs the code and the register types are not written by hand: they are read off
`SAT`'s own unfolding for the program, made into functions, and `SAT` is then proved of them like
every other hypothesis; `EXEC` and `STEPS` are evaluated in the kernel. What the instances do
**not** show: nothing about an instance where `EXEC` runs out of fuel or the limit is nearer
(`slim` has no instance), and they are single programs, not a corpus.

They rest on numeral lemmas proved here: `4 <= 2^63` (`four_le`), the signed value of the words
0 to 3 (`sval_small`) and of 2^63 (`sval_min`).

## The lowering as a function (`lib/hol/ccam_lfun.cap`)

`LAT`, `BAT` and `SAT` are relations: they say where a piece of code sits, and the theorems above
hold of any code that satisfies them. `ccam_lfun.cap` defines the lowering itself, as a function
from an expression to its instruction list, the shape `ccam_lower_expression` has:

- `LEL e r`: the instructions of `e`, its registers starting at `r`. A literal is the one-element
  list `const_i r, v`; a variable is `move r, x`; and `e1 op e2` is
  `LEL e1 r ++ LEL e2 (r + LN e1) ++ [op]`.
- `CPL code k l`: the list `l` is in `code` from index `k` (`code k` is its first element, and
  so on), by recursion on the list.

Proved, with no hypotheses:

- `cpl_append`: `CPL code k (l1 ++ l2) = CPL code k l1 /\ CPL code (k + LENGTH l1) l2`.
- `lel_length`: `LENGTH (LEL e r) = LN e`. The function emits exactly the number of instructions
  the theorems count.
- `lat_of`: `CPL code k (LEL e r) = LAT e code k r`. The placement relation is exactly "the
  function's output is in the code at `k`".
- `simg_fn`, `sim_fn`: `simg` and `sim` with `CPL code k (LEL e r)` where they had
  `LAT e code k r`. These are theorems about the output of a defined lowering.

### Comparisons (`lib/hol/ccam_lcmp.cap`)

`BAT` says two things: where the comparison's code is, and how its registers are declared. Both
are now outputs of functions, as `ccam_lower_expression` returns instructions and gives each
fresh register its type:

- `BEL e r`: the instructions of the comparison `e`: `LEL e1 r ++ LEL e2 (r + LN e1)` and then
  `lt_i`, `eq_i`, or `lt_i ; not_b` for `<=`.
- `BTL e`: the types of its registers in order: `LN e1 + LN e2` ints, then one bool (two for
  `<=`). `ONES n` is the list of `n` ones (int is type 1).
- `TPL tys r l`: the list `l` is in the type vector `tys` from register `r` (as `CPL` for code).

Proved, with no hypotheses:

- `ones_placed`: `TPL tys r (ONES n) = (!q. r <= q /\ q < r + n ==> tys q = 1)`.
- `bel_length`, `btl_length`: `LENGTH (BEL e r) = BN e` and `LENGTH (BTL e) = BN e`.
- `bat_of`: `BEX e ==> ((CPL code k (BEL e r) /\ TPL tys r (BTL e)) = BAT e code tys k r)`.
- `csim_fn`: `csim` with `CPL code k (BEL e r)` and `TPL tys r (BTL e)` where it had `BAT`.

### Statements (`lib/hol/ccam_lstmt.cap`)

- `SEL s k r`: the instructions of the statement `s` when its first instruction is at index `k`
  and its registers start at `r`. The index is an argument because `branch` and `jump` targets
  are absolute: `if` is `BEL c r ++ [branch] ++ SEL s1 .. ++ [jump join] ++ SEL s2 ..`, `while`
  is `BEL c r ++ [branch] ++ SEL s .. ++ [jump k]`, an assignment is `LEL e r ++ [move]`, a
  `return` is `LEL e r ++ [ret]`, a sequence is `SEL s1 k r ++ SEL s2 (k + SN s1) (r + SRN s1)`,
  and a skip is the empty list.
- `STL s`: the types of its registers in order.

Proved, with no hypotheses:

- `sel_length`, `stl_length`: `LENGTH (SEL s k r) = SN s` and `LENGTH (STL s) = SRN s`.
- `sat_of`: `SOK s nv dv ==> ((CPL code k (SEL s k r) /\ TPL tys r (STL s)) = SAT s code tys k r)`,
  by induction on the statement.
- `ssim_fn`, `fsim_fn`: `ssim` and `fsim` with `CPL code k (SEL s k r)` and `TPL tys r (STL s)`
  where they had `SAT` (in `fsim_fn`, `k` is 0 and `r` is `nv`). Their other hypotheses and their
  conclusions are word for word those of `ssim` and `fsim`.

So the simulation theorems now speak about the output of a defined lowering: any `code` that
contains the list `SEL s k r` at `k`, and any type vector that contains `STL s` at `r`.

### What the functions do not say

- `LEL`, `BEL`, `BTL`, `SEL` and `STL` are HOL functions written to follow
  `ccam_lower_expression` and `ccam_lower_statement`. That the Capstan functions in
  `verification/ccam_lowering.cap` compute the same lists is still a tie made by reading;
  comparing the two on a corpus (translation validation) is not done.
- Variables still live in `nv` registers set aside below the temporaries (variable `x` is
  register `x`); `ccam_lowering.cap` gives a declaration the next fresh register. The functions
  did not change that, so `SEL` is not yet the list the Capstan lowering emits for a program with
  locals, only the same shape with the variables' registers renamed.
- The functions return the body's instructions and the types of the temporaries. The whole
  `function` record (parameter count, the types of the `nv` variable registers, the final `trap`)
  is still described by `fsim_fn`'s other hypotheses, not built.
- For an integer expression alone (`sim_fn`), the register types are still the hypothesis on `tys`.
- The step-limit theorems (`slim`, `flim`) and the closed instances (`ssim_loop`, `fsim_ret`) are
  still stated with `SAT`; `sat_of` turns either into the function form, but that has not been
  done or checked.

## How these are checked

Each library is kernel-checked by `tests/run.sh` (shard `hol`, libraries `ccam_cmp`, `ccam_stmt`,
`ccam_fn`), whose test files assert every definition and theorem word for word and that the
theorems have no hypotheses. On a 4-core aarch64 Linux VM, each run alone: `ccam_cmp` 34 s,
`ccam_inst` 40 s, `ccam_stmt` and `ccam_fn` 85 s, `ccam_limit` 89 s, `ccam_prog` 140 s,
`ccam_lfun` 32 s, `ccam_lcmp` 36 s and `ccam_lstmt` 86 s of CPU, about 230 MB each (each
re-proves what it imports). `ccam_limit`, `ccam_inst`, `ccam_prog` and the three lowering-function
libraries are not in the independent replay.
The independent checker re-derives them library by library, the statement proof in three sealed
parts (`replay_ccam_stmt_tests.cap`, run by `tests/run.sh --full`, budget 5 GB and 15 minutes).
What has been measured, on the same VM, whose calls are limited to 180 seconds:

- at commit `e7ff8064` (before declarations in order): the whole replay, 550 certificates,
  4.4 million steps, none rejected, 2.6 minutes, 3.3 GB peak;
- at the present statements, with the kernel of pull request #1021 (path compression in
  `k_find`, not part of this branch): the whole replay, 554 certificates, 4.9 million steps,
  none rejected, 2.2 minutes, 3.1 GB peak;
- at the present statements, with this branch's kernel: the same certificates and step counts,
  none rejected, through the second of the statement proof's three parts (542 certificates), when
  the 180-second limit ended the run. **The last part and the function have not been replayed
  with this branch's own kernel.**

None of these theorems is in the key-theorem manifest
([KEY-THEOREMS.md](KEY-THEOREMS.md)) or has a Lean restatement yet (step 4).

## What is left of step 3, in order

1. **The key-theorem manifest**: it lists the release theorems of the proof of record (the
   slice's theorems 1 to 6); whether `csim`, `ssim` and `fsim` join it is decided with the
   CCAM-to-x86-64 theorem (item 5).
2. **Variables' registers**: a declaration in whatever register the lowering gives it (the next
   fresh one, among the temporaries) rather than in one of `nv` set aside. This goes with the
   lowering as a function (item 4).
3. **The step limit, the rest**: the partial-run lemma that connects non-termination (out of fuel
   for every `n`) to `step_limit_exceeded` (see the step-limit section); and `ccam_limit` in the
   independent replay.
4. **The lowering as a function, the rest**: the functions exist (`LEL`, `BEL`, `BTL`, `SEL`,
   `STL`) and `LAT`, `BAT` and `SAT` are derived from them; left are the variables' registers
   (item 2), the whole `function` record, and comparing the functions' output with
   `ccam_lowering.cap`'s on a corpus (translation validation, as step 7 of the slice does for
   `native.cap`).
5. **Composition with theorems 4 to 6**, which are stated from `cap_sem` to x86-64: either a
   CCAM-to-x86-64 theorem that replaces them (D3's end state), or the statement that the two
   routes from `cap_sem` agree.
   Not started: the native code's shape is about to change, so
   [CCAM-X86-THEOREM-PLAN.md](CCAM-X86-THEOREM-PLAN.md) proposes what the CCAM-to-x86-64 theorem
   should state and what it needs first. It is a proposal for the owner, with no proof behind it.

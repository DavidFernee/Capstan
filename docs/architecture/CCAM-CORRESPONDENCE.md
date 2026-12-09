# `cap_sem` related to CCAM v0.1 by proof

**Status:** first part proved, 9 December 2026: integer expressions. This is step 3 of the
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
| `lib/hol/replay_ccam_tests.cap` | The independent replay of both, library by library (`tests/run.sh --full`) |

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
or a bool, `ret_void` and `trap` (ready for the parts that are not proved yet).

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
- Hypothesis 3 asks that every register below `r + LN e` is an int, so frames with boolean
  variables are outside it. Hypothesis 4 asks that the variables are initialised: `cap_sem` has no
  uninitialised variables, and definite assignment is the checker's job.
- It gives the trap's code, not its `pc`.
- The theorem is not in the key-theorem manifest ([KEY-THEOREMS.md](KEY-THEOREMS.md)) and has no
  Lean restatement yet (step 4).

## What is left of step 3, in order

1. **Comparisons** (`<`, `<=`, `==` of two integer expressions, giving a CCAM bool): a corollary
   of `sim` and the model's `lt_i`, `eq_i` and `not_b` rules (no new induction). With it
   every well-typed expression of the subset is covered, since its variables are all ints. Needs
   the relation between a `cap_sem` condition (`B2W b`, tested against 0) and a CCAM bool.
2. **Statements**: assignment (`move` into the variable's register), sequencing, `if` and `while`
   (`branch`, `jump`), `return` (`ret`), by induction on `EXEC`'s fuel as theorem 5 does, with the
   step limit taking the place of fuel on the machine side. About the size of
   `lib/hol/cs_correct.cap`.
3. **The function**: the entry frame's initial state (all registers uninitialised, parameters
   none), and `Halt(value)` against `EXEC`'s returned value, as theorem 6 does for x86-64.
4. **The lowering as a function** returning an instruction list, with `LAT` derived from it, so
   that the statement can be compared with `ccam_lowering.cap`'s output on a corpus (translation
   validation, as step 7 of the slice does for `native.cap`).
5. **Composition with theorems 4 to 6**, which are stated from `cap_sem` to x86-64: either a
   CCAM-to-x86-64 theorem that replaces them (D3's end state), or the statement that the two
   routes from `cap_sem` agree.

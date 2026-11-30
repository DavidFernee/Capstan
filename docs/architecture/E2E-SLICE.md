# The end-to-end slice: native code for the `cap_sem` subset

Status: theorems 1 to 6 proved. The code generation is read from `compiler/native.cap` (function names below).
[RFC Amendment 2](NATIVE-COMPILER-ARCHITECTURE-RFC.md#22-amendment-2-the-proof-route-one-semantics-three-verification-roles)
(30 November 2026) sets where the slice goes next: step 7's byte comparison runs in CI as the interim link to `native.cap`,
which is later replaced by an emitter produced from the proved definitions (D2); before calls are added, the slice is
re-based on CCAM v0.1 or related to it by proof (D3); and replay must fit CI resources first (D5).
Agreed order (30 November 2026): x86 flags (#712), linear arithmetic (#713), the subset's semantics
(#714), then this slice.

The goal is one theorem: for a program in the subset of `lib/hol/cap_sem.cap`, the x86-64 code that
`compiler/native.cap` emits does what `EXEC` says. When `EXEC` returns a value, the code reaches the
function's `ret` with that value in `rax`. When `EXEC` stops on a failed check, the code reaches the
overflow panic. When the body ends normally, the code returns 0.

## What native code is, construct by construct

All of the following is read from `compiler/native.cap`. Byte values are hexadecimal; `d32` is a 32-bit
displacement, and `rel32` a 32-bit jump offset.

| Construct | Emitted by | Instructions | Bytes |
|---|---|---|---|
| literal `n` | `nx_expr` (`N_INT`), `mov_ri` | `mov rax, imm32` (sign-extended) when `n` fits 32 bits, else `mov rax, imm64` | `48 C7 C0 imm32` / `48 B8 imm64` |
| variable | `nx_expr` (`N_VAR`), `load` | `mov rax, [rbp + d]` | `48 8B 85 d32` |
| `a op b`, operands | `two` | code for `a`; `push rax`; code for `b`; `mov rcx, rax`; `pop rax` | `…` `50` `…` `48 89 C1` `58` |
| `a + b` | `int_op` | `add rax, rcx`; `jno ok`; panic; `ok:` | `48 01 C8` `0F 81 rel32` |
| `a - b` | `int_op` | `sub rax, rcx`; `jno ok`; panic; `ok:` | `48 29 C8` `0F 81 rel32` |
| `a * b` | `int_op`, `imul_rr` | `imul rax, rcx`; `jno ok`; panic; `ok:` | `48 0F AF C1` `0F 81 rel32` |
| `a < b`, `a <= b`, `a == b` | `nx_binary`, `setcc_rax` | `cmp rax, rcx`; `setl`/`setle`/`sete al`; `movzx rax, al` | `48 39 C8` `0F 9C`/`9E`/`94 C0` `48 0F B6 C0` |
| `int x = e;` | `nx_simple`, `new_slot`, `store` | code for `e`; `mov [rbp + d], rax` with a new slot `d = -8 - 8k` | `48 89 85 d32` |
| `x = e;` | `nx_assign` | code for `e`; `mov [rbp + d], rax` | `48 89 85 d32` |
| `if (c) {s1} else {s2}` | `nx_stmt` (`N_IF`) | code for `c`; `test rax, rax`; `je else`; `s1`; `jmp end`; `else:` `s2`; `end:` | `48 85 C0` `0F 84 rel32` … `E9 rel32` |
| `while (c) {s}` | `nx_stmt` (`N_WHILE`) | `top:` code for `c`; `test rax, rax`; `je end`; `s`; `jmp top`; `end:` | `48 85 C0` `0F 84 rel32` … `E9 rel32` |
| `return e;` | `nx_stmt` (`N_RETURN`), `epilogue` | code for `e`; `mov rsp, rbp`; `pop rbp`; `ret` | `48 89 EC` `5D` `C3` |
| end of body | `nx_function` | `mov rax, 0`; epilogue | `48 C7 C0 00000000` … |
| panic | `check_cc`, `panic_with` | `jno ok` skips: `mov rax, msg; push rax; mov rax, cwe; push rax; mov rax, loc; push rax; call rt_panic` | |
| prologue | `frame_enter` | `push rbp`; `mov rbp, rsp`; `push imm32` (frame descriptor at `[rbp - 8]`); stack-limit check through `r11` with `jb stack_overflow`; `sub rsp, imm32` (the slots); a jump to the slot-zeroing block or a 5-byte no-op | |

Two facts matter for the proof:

- `check_cc` emits the inverse condition. For `+` it is `jno ok` over the panic, so the panic is
  reached exactly when OF is set.
- Expression code changes only `rax`, `rcx`, `rsp`, the flags, and the words it pushes. Everything it
  pushes, it pops, so `rsp` and the frame are the same before and after.

## The machine state

These are the parts of x86-64 the slice needs, and nothing else:

- **Registers:** `rax`, `rcx`, `rsp`, `rbp` and `r11`, as `num -> word64`, extending the register
  file of `lib/hol/x64.cap`.
- **Flags:** OF, SF, ZF and CF. OF for `add`, `sub` and `imul` is already defined and proved in
  `x64.cap`. SF and ZF come from the result. CF is needed only for the stack-limit `jb`.
- **Stack memory:** 64-bit words at 8-aligned addresses (`num -> word64`), enough for the frame, the
  pushed temporaries and the return address.
- **`rip` and the code:** decoded instructions in a list, with jump targets as list indices. Byte
  decoding of exactly the forms in the table is proved separately, so that the list can be connected
  to the bytes.
- **Terminal states:** reaching `call rt_panic` ("stopped by a failed check"),
  `jb stack_overflow` ("stopped: stack"), and `ret` from the function ("returned").

## The relation between the two states

A store `st : num -> word64` corresponds to a frame when, for every variable `x` of the program,
`mem (rbp - 8 - 8 * slot x) = st x`. Here `slot x` is the 1-based order in which the program first
declares `x` (as in `new_slot`), and `rsp` is at or below the last slot. Values are compared as words.
`sval` gives their meaning, so this is equality, not an encoding.

## The theorems, in order

1. **Signed comparison by flags.** After `cmp rax, rcx`, `setl` gives `B2W (int_lt (sval a) (sval b))`:
   SF ≠ OF holds exactly when the true difference is negative. Likewise `setle` (ZF or SF ≠ OF) and
   `sete` (ZF). This builds on `sval.cap`'s subtraction theorems.
2. **The machine model:** a step function on the state above, and fuel-indexed runs.
3. **A model compiler in HOL**, `COMPILE_E` and `COMPILE_S`, producing the instruction lists of the
   table from `cap_sem` trees.
4. **Expressions.** Running `COMPILE_E e` from a related state ends at the following instruction
   with `rax` holding the value of `EVAL e st`, the frame unchanged and `rsp` restored. When
   `EVAL e st` stops, it ends at the panic instead. By tree induction, with the results of
   `x64.cap` for each checked operation.
   *Proved* in `lib/hol/ce_correct.cap` as `|- !tr. CORR tr`. The frame relation is `FR st s nv`
   (slot `x` at `rbp + SLOT x`); "`rsp` restored" comes with memory unchanged outside the expression's
   own pushes, and with the side condition that the slots are clear of those pushes (`SEP`).
5. **Statements.** The same for `COMPILE_S s` and `EXEC n s st`, by induction on the fuel, with
   `while` as the case that uses it. This needs fuel monotonicity for `EXEC`: more fuel never changes
   a result that did not run out.
   *Proved* in `lib/hol/cs_correct.cap` as `|- !n. SC n`, for statements built from the constructors
   (`OKS`, in `lib/hol/compile_s.cap`), by induction on the fuel. The induction carries `while`
   itself, so fuel monotonicity (`lib/hol/fuel.cap`, also proved) is not needed here; it is for theorem 6.
   `return` ends at the epilogue's first instruction with the value in `rax`; theorem 6 runs it.
6. **The function.** The prologue establishes the relation, a return or the end of the body reaches
   the epilogue, and the epilogue's `ret` leaves `rax` as stated.
   *Proved* in `lib/hol/fn_correct.cap` (`fn_ok`, `fn_ovf`), for int-only functions (no reference slot,
   so the slot-zeroing jump is the 5-byte no-op). The stack-limit condition is stated exactly as the
   machine compares it: `R - 16` against the limit word read after the two pushes. `ret` is the end
   of the run: the theorem gives `rsp = R`, so the return address is next, and the caller is not modelled.
7. **The link to `native.cap`.** For a corpus of programs in the subset, a test compares the bytes
   `native.cap` emits with the encoding of `COMPILE_S`'s output. That is translation validation by
   test. Under RFC §22 D2, `native.cap`'s emitter is not proved as written: it is replaced by
   Capstan code produced from the proved definitions by a proof-producing translator, which needs
   a semantics only of the translation subset. The byte comparison is the link until then.
   *Checked* by `tests/native/e2e_tv.py`, run by `tests/run.sh`, on the six programs in
   `tests/native/e2e/` (arithmetic with a 64-bit literal, branches, the three comparisons, nested
   loops, returns from inside a loop and a branch, scopes that reuse a name). `tools/e2e_tree.cap`
   turns each function `f` into its `cap_sem` tree, numbering slots as `native.cap` allocates them;
   `lib/hol/e2e_model.cap` proves `|- FNC desc data lim so nv tree 0 = [...]` in the kernel, each
   sub-tree's code once with its position a variable, and encodes the list as `native.cap` would.
   The bytes must be equal except where the model leaves a value open: the frame descriptor, the data
   base and limit offset, the `jb` to the stack-overflow stop, and the panic sequence's three words and
   call offset. Every jump inside the function is compared. The driver also checks that each model
   fails against another program's bytes.

What this does not cover yet: function calls, other types, the garbage collector's view of frames,
`for`, `break` and `continue`, and the shape of the panic path beyond reaching it.

## An infrastructure task this raises

With proof logging on (`K_LOG`), building `cap_sem.cap` needs more than the 7 GB available, so its
theorems are not yet replayed by the independent checker. Each proof step keeps its full record, and
the theories keep every theorem they build. Before the slice grows, logging memory has to come down.
Options: share identical subterms in the records, as the serialiser already does; let a theory drop
the records of intermediate theorems once their consumers exist; or replay in parts, one library at a
time, using already-checked theorems as axioms of the replay at the library boundaries.

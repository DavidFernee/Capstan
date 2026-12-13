# Native optimiser: design

**Status:** proposed, 13 December 2026, for review by David. Nothing here is implemented. It
answers David's request of 13 December ("Let's speed up the native implementation. I'd ultimately
like us to do C-level compiler optimisation") within the optimisation track he decided on
11 December ([NATIVE-OPTIMISATION-TRACK.md](NATIVE-OPTIMISATION-TRACK.md)). It is revised after
David's decision of 13 December: the native backend goes through CCAM first (recorded in #1094).
The SSA builder therefore takes validated CCAM v0.2-M as its only input, and O1 starts after RFC
§21.3 step 3 (section 2).

Governing rule: vulnerabilities must stay inexpressible. An optimiser may make a program faster;
it may never make a check, a root, a barrier or a limit disappear without a proof that it was not
needed.

## 1. How the optimiser fits the RFC

[The native compiler RFC](NATIVE-COMPILER-ARCHITECTURE-RFC.md) allows a typed SSA/CFG form only as
a derived optimisation representation (§3.4), requires per-result translation validation of every
pass that is not formally verified, with no permissive fallback (§6.2), and keeps the native
backend off the default path until the verified emitter replaces the hand-written one (§22 D2, D8).

The proposed shape:

- **Input: validated CCAM v0.2-M, and nothing else.** As §3.4 requires, the SSA form is built only
  from a CCAM v0.2-M program that has passed the CCAM validator. It is never built from the syntax
  tree or the checker's types. The optimised SSA is translated back to CCAM, and the CCAM validator
  runs again on the result before native lowering. The SSA form is not a semantic authority: CCAM
  is.
- **Two native modes.** `capstanc native` (the default) keeps the code shape of the native backend
  that lowers validated CCAM, as RFC §21.3 step 3 leaves it, unchanged by this design. The end-to-end
  slice (`tests/native/e2e_tv.py`, theorem 7 of [E2E-SLICE.md](E2E-SLICE.md)), the #871 record and
  `lib/hol/x64enc_eval_tests.cap` check the default mode's bytes, and `make native` reproduces
  them; `-O` changes none of them. `capstanc native -O` selects the optimiser explicitly. Nothing
  selects it implicitly: not an environment variable, not the build of the native compiler, not
  `capstan run`.
- **Every pass is validated on every compile.** Each pass has a validator, written independently
  of the pass, that checks the pass's output against its input for that compilation. A validation
  failure is a compile error (`optimiser validation failed: <pass> in <function>`, exit status 1).
  The build is rejected; it does not fall back to unoptimised code, because a silent fallback would
  hide a wrong optimiser. The SSA verifier (section 3.2) runs after construction and after every
  pass.
- **A pass is added to `-O` only with its validator.** A pass without one stays in a test-only
  build. This is stricter than the RFC requires of a profile that claims only Experimental
  (`docs/assurance/NATIVE-BACKEND-ASSURANCE.md` §1), deliberately: the native profile is meant to
  rise, and validators written later than their passes tend not to be written.
- **Claims.** `-O` output claims Experimental and nothing higher. Translation validation is
  evidence for the program compiled, not a proof about the optimiser (RFC §6.2, §22.7). A pass
  enters the verified path only when it, or its validator, is defined in HOL and proved, and the
  production code is translated from that definition (D2); a validator proved sound is the cheaper
  route (§22.7, "a sound independently checked translation validator").

## 2. Decision, and questions left open

**Decided (David, 13 December 2026, recorded in #1094): CCAM first.** The native backend moves onto
validated CCAM v0.2-M (RFC Amendment 1, now approved; §21.3 steps 1 to 3) before any optimisation.
This settles the conflict with RFC §3.4, which allows the derived IR to be "constructed only from a
fully validated CCAM program". The consequences for this design:

- The SSA builder's only input is a validated CCAM v0.2-M program (section 3.3). No path builds the
  SSA form from the checked syntax tree, in any mode.
- O1 starts after §21.3 step 3: the compiler itself lowers to v0.2-M (step 2), and `native.cap`
  lowers from validated v0.2-M (step 3). Until then no optimiser work is merged, and the stages in
  section 4 wait.
- The gates in section 4 are stated against the CCAM-based native backend: its default output, the
  CCAM evaluator's outcomes and the C backend's.

The questions below stay open, for David, before `-O` is first merged.

**Q2. Does an explicitly selected `-O` square with the 9 December decision (option A)?** Option A,
as the review session records it: native code-generation speed-ups update the compiler proofs to
the new code shape once, and stay unmerged until the proofs catch up (the held branch
`lane/native/codegen-speed`, 21bf7b55, "S1"). A separate `-O` mode squares with the letter of that
decision if it applies to the default code shape: `-O` leaves the default bytes, `e2e_tv.py`, the
#871 record and the encoder theorems untouched. It conflicts with its spirit if option A meant that
no unproved native code shape is merged at all: `-O` would put unproved (though per-compile
validated) code shapes on `main`. Related: should S1's two transformations (direct right operands,
fused compare-and-branch) move under `-O` as part of O8, or stay held for the default path?

**Q3. May the native compiler itself be built with `-O`?** The fixpoint gate needs the `-O`
compiler to compile itself (a test). Whether the shipped native compiler (`make native`) is built
with `-O` is a separate choice; this design assumes not, until the default changes under D8.

**Q4 (for the CCAM and proof lanes). Which resource relation must optimisation keep?** CCAM counts
steps (`max_steps`), and v0.2-M bounds the heap by an envelope (§7 of the profile). Optimised CCAM
takes fewer steps and may allocate less. The proposal is the rule v0.2-M already uses for the heap:
an optimisation may lower a resource charge on every path and never raise one, so it can remove a
`step_limit_exceeded` or `heap_exhausted` outcome but never introduce one. RFC §22.7 asks for
logical charges and physical cost to be kept apart; this rule needs the CCAM owner's agreement
before the first pass lands.

## 3. The SSA form

One module per concern, each small enough to review on its own: `compiler/nssa.cap` (data
structures and the textual dump), `compiler/nssa_verify.cap` (verifier), `compiler/nssa_build.cap`
(construction), `compiler/nssa_lower.cap` (lowering to machine code through `native.cap`'s existing
encoder, runtime routines, descriptors and safepoint records). The verifier depends only on
`nssa.cap`.

### 3.1 Schema (closed)

- **Program:** the CCAM program's functions, descriptors, literal table and capability kinds, as
  validated.
- **Function:** a name, typed parameters, a result type, a list of blocks with block 0 as the entry,
  a frame bound, and the CCAM program's source-span mapping (RFC §4).
- **Types:** exactly CCAM v0.2-M's register types (`int`, `bool`, `ref D`, `ref D?`, `bytes L`,
  `bytes L?`, `int?`, `bool?`, `cap K`; profile §2), plus `world` (the effect token, below). A
  byte string's security label `L` is part of its type and is never erased or changed except by
  CCAM's `relabel`, under the same rule the CCAM validator enforces. Unboxing `int?` and `bool?`
  is a backend representation choice (O5), not a type.
- **Values** are numbered, defined exactly once: by a block parameter or by an instruction.
- **Block parameters instead of phi nodes.** RFC §3.4 leaves the choice open; block parameters make
  the verifier's branch rule a plain arity-and-type check. The choice is a proposal for review.
- **Instructions** (closed set; each has a typing rule and an effect class). Each SSA instruction
  is one CCAM v0.2-M instruction with its destination register replaced by a value, except the
  unchecked forms (section 5.1) and `copy`. The names below group them by effect class:
  - *pure:* `const`, `copy`, `not`, `cmp.{eq,ne,lt,le,gt,ge}`, `and`, `or`, `xor`, `shl.k` and
    `add.k`/`sub.k`/`mul.k` (the source's `wrapping_add`, `wrapping_sub`, `wrapping_mul` and
    `wrapping_shl`, and nothing else), and the
    unchecked forms `add.p`/`sub.p`/`mul.p`/`div.p`/`rem.p`/`neg.p`/`index.p`, which carry a
    *proof reference* (section 5.1).
  - *may trap:* `add.c`, `sub.c`, `mul.c`, `neg.c`, `div.c`, `rem.c`, `shl.c` (overflow and shift
    count), `index.c`, `slice.c`, `unwrap.c`, `assert`, and `check.k` for every other run-time check
        CCAM defines (grants and policies, capacities, lengths). Each carries CCAM's trap code and its
    source location, so that native code reproduces the message, CWE and status of v0.2-M §10, as
    §11 item 6 of the profile requires.
  - *memory:* `load.f` (field or element), `store.f` (scalar), `store.r` (a reference into a heap
    block; the write barrier is part of this instruction and is emitted with it, never separately),
    `alloc` (may collect).
  - *calls:* `call f`, `call.rt r` (runtime routine), `call.i` (closure); each is a safepoint.
  - *terminators:* `br b(args)`, `cbr v, b1(args), b2(args)`, `ret v`, `trap` (the panic sequence),
    and `switch` for `match` on enum tags.
- **The effect token.** Every instruction that may trap, reads or writes memory, allocates, calls,
  or performs I/O takes the current `world` value and defines the next. One `world` is live at each
  point, so the token fixes the order of all effects and all traps. A trap is an effect: two
  instructions that may trap are never reordered, and none moves across an output, a store or a
  call. Pure instructions are ordered only by their data. This is the RFC §3.4 requirement to
  "represent traps, trap ordering, observable effects, memory dependencies" explicitly, in its
  simplest form; finer memory dependencies (separate tokens per object kind) wait until a measured
  benchmark needs them.
- **Provenance:** every instruction keeps its CCAM instruction's function and index and, through
  them, its source span, so trap messages and `--map` output keep their source locations.

### 3.2 Verifier

The verifier rejects, with a message naming the function, block and value:

1. an unknown opcode, a wrong operand count, or an operand of the wrong type;
2. a value defined twice, or used where it is not defined;
3. a use not dominated by its definition (dominators by Cooper, Harvey and Kennedy, "A Simple, Fast
   Dominance Algorithm", 2001); a block parameter dominates its block;
4. a block without exactly one terminator, at its end; a branch whose arguments do not match the
   target's parameters in number and type; an entry block with predecessors or parameters other
   than the function's; an unreachable block (they are removed, not kept);
5. a `world` used twice, two `world` values live at once, or an effectful instruction that does not
   take the current one;
6. an unchecked form (`add.p` and the rest) without a proof reference, or with one the independent
   checker does not accept (from O3; until then every unchecked form is rejected);
7. a `ref` value live across a safepoint that the safepoint's root record does not list (the
   verifier recomputes liveness itself; it does not trust the builder's record), and a `ref` derived
   from another (an interior address) live across a safepoint;
8. a frame that exceeds `NX_MAX_FRAME_WORDS`, or a function above the size limits (values, blocks,
   instructions), so that a hostile program cannot make the optimiser run without bound;
9. a `bytes secret` value, or a value derived from one, used as a branch condition, an index, a
   shift count or a divisor, or passed to anything other than the operations the CCAM validator
   permits on that label (profile §4);
10. a value whose type differs from the CCAM register it came from.

The CCAM validator runs on the input before construction and on the CCAM translated back after the
passes; the SSA verifier does not replace it.

Each rule has a negative test: a hand-built function that breaks that rule, and only that rule,
must be rejected with that rule's message (`tests/native/nssa_verify_tests.cap`).

### 3.3 Construction

The input is one validated CCAM v0.2-M function: a register machine whose `jump`, `branch`,
`branch_none`, `match_tag`, `return` and `trap` instructions name instruction indices in the same
function. The builder:

1. splits the instruction sequence into basic blocks at instruction 0, at every jump or branch
   target and after every control instruction, and drops the blocks the CCAM validator found
   unreachable;
2. treats each CCAM register as a variable and builds SSA by Braun, Buchwald, Hack, Leißa, Mallon
   and Zwinkau, "Simple and Efficient Construction of Static Single Assignment Form" (CC 2013):
   variables are looked up through sealed predecessor blocks, with no dominance frontiers, and
   trivial block parameters are removed. A validated CCAM CFG need not be reducible, so the paper's
   SCC-based removal of redundant parameters is included, which makes the result minimal on any
   CFG. Cytron, Ferrante, Rosen, Wegman and Zadeck (TOPLAS 1991) is the reference alternative;
3. keeps CCAM's dynamic check for reading an uninitialised register: where a read has no reaching
   definition on some path, the builder emits an explicit trap on that path instead of an undefined
   value, so the trap CCAM specifies is preserved;
4. threads `world` through the effectful instructions in CCAM's instruction order. CCAM already
   fixes evaluation order and short-circuiting, so the builder introduces no order of its own.

### 3.4 Destruction: back to CCAM, then native lowering

The SSA form is destroyed twice over, for two uses, and both start from validated CCAM:

- **Back to CCAM (RFC §3.4).** After the target-independent passes (section 4: O3, O6, O7, O9 to
  O11, and inlining), SSA values are assigned CCAM registers and block parameters become register
  moves. The result is a CCAM v0.2-M program that the CCAM validator must accept, and that the
  native backend lowers like any other validated program. A program the validator refuses is a
  compile error.
- **Native lowering form (RFC §3.5).** The machine-dependent stages (O2 register allocation, O4
  calling convention, O8 instruction selection) rebuild SSA from that validated CCAM with the same
  builder and lower it to machine code.

In both, block parameters become parallel copies at the ends of predecessors, after splitting critical
edges, and the copies are sequentialised with a temporary for cycles (Boissinot, Darte, Rastello,
Dupont de Dinechin and Guillon, "Revisiting Out-of-SSA Translation", CGO 2009). In O1 the native
lowering form gives every value a frame slot, recorded in the frame descriptor if it is a
reference, and emits each instruction with the routines the CCAM-based `native.cap` uses for the
same CCAM instruction (the same checks, the same panic sequences, `store_heap` for every heap store,
the same safepoint records). O2 replaces "a slot per value" with register allocation.

## 4. Stages, from O1 to C-level

No stage starts before RFC §21.3 step 3 (section 2). Every stage keeps the gates of the ones before
it. "Fixpoint" means the native compiler built with `-O` compiles itself to identical bytes;
"agreement" means `-O` native output equals the C backend's and the default native mode's (output,
exit status, trap message) on every test that `tests/run.sh` runs natively; "round trip" means the
CCAM translated back is accepted by the CCAM validator, and the CCAM evaluator gives it the same
outcome as the input program on the CCAM conformance corpus.
Benchmarks are `bench/`, measured by cachegrind instruction counts against `gcc -O2` and
`clang -O2`, and recorded as new rows in `bench/native-limits.tsv` (#1088) for the `-O` mode.

| Stage | Work | Algorithm | Validator and gate | Moves |
|---|---|---|---|---|
| O1 | SSA form built from validated CCAM v0.2-M, verifier, translation back to CCAM, native lowering form; no optimisation | Braun et al. 2013; Boissinot et al. 2009 | Verifier on every function of every compile; its negative tests (malformed SSA rejected); round trip; fixpoint; agreement | nothing (may be slower) |
| O2 | Linear-scan register allocation on SSA | Poletto and Sarkar 1999; Wimmer and Franz, "Linear Scan Register Allocation on SSA Form", CGO 2010 | Allocation validator per compile: at each point every live value is in exactly one location, no two live values share one, every live `ref` at a safepoint is in a slot the root record lists (start from `verification/ccam_aggregate_register_allocation_validator.cap`); fixpoint; agreement | `fib`, `calls`, `arrays` |
| O3 | Range-prover results used natively | `compiler/ranges.cap`'s facts carried into the CCAM program as hints and attached to SSA instructions as proof references; a hint never changes CCAM's semantics | An independent checker re-derives each referenced fact on the SSA form (SSA makes `ranges.cap`'s "fixed variable" condition a property of the value), so a wrong hint costs a check, never removes one wrongly; the `ranges` section of `tests/run.sh` and `tests/unit/ranges_props.py` run natively with the same proved counts and the same results under `--keep-checks` | `arrays`, `arrays_push`, `calls` |
| O4 | Calling convention in registers; inlining of small functions and runtime helpers (`len`, element access, `box`) | bottom-up inlining with a size budget | Stack-limit tests (deep recursion, CWE-674; frame bound, CWE-121, with inlined frames summed); collector root tests under `CAPSTAN_GC_STRESS`; the inliner's output re-verified and differentially validated per compile | `calls`, `fib`, `strings` |
| O5 | Packed `List<bool>`; unboxed `int?` and `bool?` across calls | layout change | `CAPSTAN_GC_GEN_VERIFY` over the test suite; `tests/gc/barrier_sites.py` | `alloc`, `arrays` |
| O6 | Scalar clean-up: SCCP, copy propagation, dead-code and unreachable-block elimination | Wegman and Zadeck, "Constant Propagation with Conditional Branches", TOPLAS 1991 | Value-graph translation validation per compile (Necula, PLDI 2000; Tristan, Govereau and Morrisett, PLDI 2011), with deliberately wrong passes as negative controls | all, slightly |
| O7 | GVN and CSE with the effect token | Briggs, Cooper and Simpson, "Value Numbering", SP&E 1997 (dominator-tree hashing); Click, PLDI 1995 | As O6. Two identical checked operations on the same values may share a result (the second cannot trap if the first did not); nothing may cross a different `world` | `strings`, `arrays` |
| O8 | Better instruction selection: addressing modes, `lea`, fused compare-and-branch, immediate operands, peephole | maximal munch over SSA expression trees | Per-pattern semantics checked against the HOL x86-64 model where it covers the instructions; the independent decoder check of the encoder (CAP-ASM-001); fixpoint; agreement | all |
| O9 | LICM and strength reduction | loop nests from dominators; Cooper, Simpson and Vick, "Operator Strength Reduction", TOPLAS 2001 | As O6. A trapping instruction is hoisted only once its check is proved (O3); a reduced multiplication keeps its overflow check unless the induction range is proved | `arrays`, `arrays_push`, `strings` |
| O10 | SSA range analysis for bounds checks beyond `ranges.cap` | Bodík, Gupta and Sarkar, "ABCD", PLDI 2000 | Each eliminated check carries a certificate re-checked independently; the prover's soundness tests; mutation tests on the prover | `arrays`, `strings` |
| O11 | Escape analysis and scalar replacement of non-escaping records and boxes | Choi et al., OOPSLA 1999 (escape analysis); allocation sinking | `CAPSTAN_GC_GEN_VERIFY`; heap-limit tests (an optimisation may lower heap use, never raise it) | `alloc`, `strings` |
| O12 | Loop transformations: rotation, unrolling by small factors, tail calls where the semantics permit | standard | As O6, plus the stack-limit tests for tail calls | `fib`, loops generally |

"C-level" means instruction counts near `gcc -O2` on `bench/` (the track estimates 1.5–2× C after
O5). Some of GCC's speed comes from assumptions Capstan does not make and this optimiser will not
adopt: signed overflow as undefined behaviour, type-based aliasing, unchecked bounds, and floating
point reassociation. Where GCC gains from those, the gap stays, and the benchmark report says so.

## 5. Invariants every pass preserves

### 5.1 Checks

- A checked instruction becomes unchecked only with a proof reference that an independent checker
  accepts for that compilation. The verifier rejects any unchecked form without one. There is no
  flag that removes checks; `--keep-checks` keeps every check in `-O` as it does in the C backend.
- The trap kind, message, CWE, exit status, source location and order are preserved: no trap moves
  across another trap or an effect, and no effect moves across a trap (trap before effect).
- Overflow, division, shift-count, index, slice, unwrap and heap-limit checks have the semantics the
  C backend gives them. No pass assumes wraparound or undefined behaviour.

### 5.2 Collector

- Every `ref` live at a safepoint (every call and every allocation) is in a location the safepoint's
  root record lists; the verifier and the O2 validator recompute liveness to check it. No interior
  address is live across a safepoint. The collectors are non-moving
  ([GENERATIONAL-GC.md](GENERATIONAL-GC.md)); if one ever moves objects, this design must be revised
  before that collector is used with `-O`.
- Every store of a reference into a heap block is `store.r`, lowered through `store_heap` or
  `store_heap_obj` with the barrier; `tests/gc/barrier_sites.py` keeps checking `native.cap`. No pass
  removes, merges or moves a barrier apart from its store. R10 stays reserved for the barrier.
- Root and safepoint records are produced from the lowered code, so the Seachest image digest
  covers them as it does now.

### 5.3 Stack

- Every function keeps the prologue's stack-limit check (CWE-674). The frame, including spill slots
  and the frames of inlined callees, stays within `NX_MAX_FRAME_WORDS`; a larger frame is refused at
  compile time (CWE-121), never allowed to skip the guard page.

### 5.4 Secrets and labels

- Labels survive in the types until lowering. No pass introduces a branch, an index, a shift or a
  division that depends on a `Secret` value, and `secret_eq` stays a call to the constant-time
  `rt_ct_eq`, which the inliner may inline only as the same branch-free sequence.
- No pass stores a `Secret` value in more places than the default mode does without the design
  recording it. Spill slots holding `Secret` values are part of the O2 validator's report. The RFC's
  constant-time profile (§5) is not claimed by either mode.

### 5.5 Determinism and resources

- The same input gives the same output bytes (the fixpoint depends on it): no iteration over hash
  order, no time, no addresses.
- Optimisation may lower heap, stack and output-buffer use; it never raises them beyond the default
  mode's for the same program.
- Every pass runs within fixed limits (iterations, values, inlining budget) and fails closed with a
  compile error when it reaches one.

## 6. Baseline

Cachegrind instruction counts for the default native mode, from #1088 (commit e33c3eb8,
13 December 2026, Ubuntu 24.04 x86-64, gcc 13.3.0):

| Benchmark | Native Ir | gcc -O2 Ir | Ratio |
|---|---|---|---|
| `alloc` | 8,289,335,115 | 1,172,820,084 | 7.07 |
| `arrays` | 609,859,574 | 71,944,805 | 8.48 |
| `arrays_push` | 1,054,844,959 | 71,944,825 | 14.66 |
| `calls` | 2,352,492,554 | 587,088,948 | 4.01 |
| `fib` | 1,018,946,256 | 300,122,845 | 3.40 |
| `strings` | 18,388,674,422 | 1,366,476,693 | 13.46 |

## 7. What changes elsewhere when O1 lands

- Prerequisite: RFC §21.3 steps 1 to 3, so that the compiler lowers to validated v0.2-M and
  `native.cap` consumes it. O1 reads that validated program, not the syntax tree.
- `compiler/main.cap`: the `-O` flag for `native`. `tests/run.sh`: the new modules in its source
  lists, the verifier's negative tests, a fixpoint and agreement run with `-O`.
- `docs/assurance/execution-boundaries.json`: the new modules registered, and reviews recorded for
  every listed file a stage changes.
- `docs/NATIVE-BACKEND.md` and `NATIVE-BACKEND-ASSURANCE.md`: the mode and its claims, in the same
  pull request. `docs/DESIGN-MAP.md` and `docs/STATUS.md` through the docs lane.

# Native optimiser: design

**Status:** proposed, 13 December 2026, for review by David. Nothing here is implemented. It
answers David's request of 13 December ("Let's speed up the native implementation. I'd ultimately
like us to do C-level compiler optimisation") within the optimisation track he decided on
11 December ([NATIVE-OPTIMISATION-TRACK.md](NATIVE-OPTIMISATION-TRACK.md)). Section 2 lists three
questions only David can answer; stage O1 cannot start in conformance with the RFC until the first
is answered.

Governing rule: vulnerabilities must stay inexpressible. An optimiser may make a program faster;
it may never make a check, a root, a barrier or a limit disappear without a proof that it was not
needed.

## 1. How the optimiser fits the RFC

[The native compiler RFC](NATIVE-COMPILER-ARCHITECTURE-RFC.md) allows a typed SSA/CFG form only as
a derived optimisation representation (§3.4), requires per-result translation validation of every
pass that is not formally verified, with no permissive fallback (§6.2), and keeps the native
backend off the default path until the verified emitter replaces the hand-written one (§22 D2, D8).

The proposed shape:

- **Two native modes.** `capstanc native` (the default) keeps today's code shape exactly. Its bytes
  are what the end-to-end slice checks (`tests/native/e2e_tv.py`, theorem 7 of
  [E2E-SLICE.md](E2E-SLICE.md)), what the #871 record and `lib/hol/x64enc_eval_tests.cap` pin, and
  what `make native` reproduces. `capstanc native -O` selects the optimiser explicitly. Nothing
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

## 2. Open questions for David

**Q1. RFC §3.4 requires the SSA form to be built from validated CCAM; the native backend has no
CCAM to build it from.** §3.4: the derived IR "must be constructed only from a fully validated
CCAM program", translate back to CCAM deterministically, and have the reconstructed CCAM validated
before native lowering. `compiler/native.cap` lowers the checked syntax tree directly, a departure
recorded in `NATIVE-BACKEND-ASSURANCE.md` §2 and RFC §21.2. CCAM lowering exists only for the
v0.1 scalar subset (`COMPILER-CCAM-LOWERING.md`; 6 of the repository's 385 programs when
`NATIVE-BACKEND-ASSURANCE.md` §2 counted them), and the
managed profile v0.2-M (Amendment 1) is proposed but not implemented. The track's O1 ("an SSA
intermediate form between the checked program and native code generation", with the self-compile
fixpoint as its gate) therefore cannot satisfy §3.4 as written: the compiler cannot be lowered to
CCAM. The options as I see them:

- **(a) Extend the recorded deviation.** An RFC amendment (or an entry in
  `NATIVE-BACKEND-ASSURANCE.md` §2 approved by David) lets the experimental native profile build the
  SSA form from the checked tree, in `-O` only, with the closed schema, verifier and per-pass
  validators of this design, until RFC §21.3 step 3 retargets `native.cap` to validated v0.2-M. At
  that point the builder's input becomes validated CCAM and the rest of the optimiser is unchanged.
  The SSA form remains a backend form (§3.5), never a semantic authority.
- **(b) Wait.** O1 starts after CCAM v0.2-M lowering covers the compiler itself (§21.3 step 2).
  Nothing in the native backend gets faster until then.
- **(c) Scalar-only now.** Build SSA from validated CCAM v0.1 for functions inside the scalar subset
  and leave the rest unoptimised. This conforms to §3.4 today but cannot meet the fixpoint gate in
  any meaningful way, and scalar functions are a small part of the benchmarks' time.

The design below is written so that (a) and (b) need the same optimiser: only the builder
(section 3.3) depends on its input. **I have not started O1, because each of these options is
David's decision, and building from the checked tree without (a) would work around §3.4.**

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

## 3. The SSA form

One module per concern, each small enough to review on its own: `compiler/nssa.cap` (data
structures and the textual dump), `compiler/nssa_verify.cap` (verifier), `compiler/nssa_build.cap`
(construction), `compiler/nssa_lower.cap` (lowering to machine code through `native.cap`'s existing
encoder, runtime routines, descriptors and safepoint records). The verifier depends only on
`nssa.cap`.

### 3.1 Schema (closed)

- **Program:** functions, plus the global table and constant data `native.cap` already builds.
- **Function:** a name, typed parameters, a result type, a list of blocks with block 0 as the entry,
  a frame bound, and source spans.
- **Types:** `i64`, `bool`, `ref(k)` (a heap reference with its kind: string, list, map, struct `S`,
  box, closure, `Secret`, and so on, taken from the checker's type), `unit`, and `world` (the effect
  token, below). An unboxed optional is two values (`bool` presence and the payload), as
  `nx_unboxed` already does in slots. Labels (`Tainted`, `Secret`, sink types) are part of `k` and
  are never erased.
- **Values** are numbered, defined exactly once: by a block parameter or by an instruction.
- **Block parameters instead of phi nodes.** RFC §3.4 leaves the choice open; block parameters make
  the verifier's branch rule a plain arity-and-type check. The choice is a proposal for review.
- **Instructions** (closed set; each has a typing rule and an effect class):
  - *pure:* `const`, `copy`, `not`, `cmp.{eq,ne,lt,le,gt,ge}`, `and`, `or`, `xor`, `shl.k` and
    `add.k`/`sub.k`/`mul.k` (the source's `wrapping_add`, `wrapping_sub`, `wrapping_mul` and
    `wrapping_shl`, and nothing else), and the
    unchecked forms `add.p`/`sub.p`/`mul.p`/`div.p`/`rem.p`/`neg.p`/`index.p`, which carry a
    *proof reference* (section 5.1).
  - *may trap:* `add.c`, `sub.c`, `mul.c`, `neg.c`, `div.c`, `rem.c`, `shl.c` (overflow and shift
    count), `index.c`, `slice.c`, `unwrap.c`, `assert`, and `check.k` for every other run-time check
    `native.cap` makes (grants and policies, `char_str`, capacities). Each carries its trap message, CWE, exit status and
    source location exactly as `native.cap` passes them to `check_cc` today.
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
- **Provenance:** every instruction keeps the span of the syntax node it came from, so trap messages
  and `--map` output keep their source locations.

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
9. a `Secret` value used as a branch condition, an index, a shift count or a divisor, or passed to
   anything other than the operations the checker permits on `Secret`.

Each rule has a negative test: a hand-built function that breaks that rule, and only that rule,
must be rejected with that rule's message (`tests/native/nssa_verify_tests.cap`).

### 3.3 Construction

Braun, Buchwald, Hack, Leißa, Mallon and Zwinkau, "Simple and Efficient Construction of Static
Single Assignment Form" (CC 2013). It builds SSA in one pass over the syntax tree, with no
dominance frontiers, by looking variables up through sealed predecessor blocks and removing trivial
parameters. Capstan's control flow is structured (`if`, `while`, `for`, `match`, `break`,
`continue`, `return`, `?`), so every CFG is reducible and Braun et al.'s construction yields
minimal SSA without the extra SCC pass. Cytron, Ferrante, Rosen, Wegman and Zadeck (TOPLAS 1991) is
the alternative if the builder's input becomes a CFG (CCAM) rather than a tree.

The builder preserves evaluation order by construction: it visits operands left to right, as
`native.cap` does, and threads `world` in that order. Short-circuit `&&` and `||` become branches.
Under Q1 option (b), the builder reads validated CCAM instead; CCAM's registers become SSA values
by the same algorithm.

### 3.4 Destruction and lowering

Block parameters become parallel copies at the ends of predecessors, after splitting critical
edges, and the copies are sequentialised with a temporary for cycles (Boissinot, Darte, Rastello,
Dupont de Dinechin and Guillon, "Revisiting Out-of-SSA Translation", CGO 2009). In O1 every value
gets a frame slot, recorded in the frame descriptor if it is a `ref`, and each instruction is
emitted by the routines `native.cap` already uses for the same operation (the same checks, the same
panic sequences, `store_heap` for every heap store, the same safepoint records). O2 replaces
"a slot per value" with register allocation.

## 4. Stages, from O1 to C-level

Every stage keeps the gates of the ones before it. "Fixpoint" means the native compiler built with
`-O` compiles itself to identical bytes; "agreement" means `-O` native output equals the C
backend's (output, exit status, trap message) on every test that `tests/run.sh` runs natively.
Benchmarks are `bench/`, measured by cachegrind instruction counts against `gcc -O2` and
`clang -O2`, and recorded as new rows in `bench/native-limits.tsv` (#1088) for the `-O` mode.

| Stage | Work | Algorithm | Validator and gate | Moves |
|---|---|---|---|---|
| O1 | SSA form, construction, verifier, lowering; no optimisation | Braun et al. 2013; Boissinot et al. 2009 | Verifier on every function of every compile; its negative tests; fixpoint; agreement | nothing (may be slower) |
| O2 | Linear-scan register allocation on SSA | Poletto and Sarkar 1999; Wimmer and Franz, "Linear Scan Register Allocation on SSA Form", CGO 2010 | Allocation validator per compile: at each point every live value is in exactly one location, no two live values share one, every live `ref` at a safepoint is in a slot the root record lists (start from `verification/ccam_aggregate_register_allocation_validator.cap`); fixpoint; agreement | `fib`, `calls`, `arrays` |
| O3 | Range-prover results used natively | `compiler/ranges.cap`'s facts attached to instructions as proof references | An independent checker re-derives each referenced fact on the SSA form (SSA makes `ranges.cap`'s "fixed variable" condition a property of the value); the `ranges` section of `tests/run.sh` and `tests/unit/ranges_props.py` run natively with the same proved counts and the same results under `--keep-checks` | `arrays`, `arrays_push`, `calls` |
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

- `compiler/main.cap`: the `-O` flag for `native`. `tests/run.sh`: the new modules in its source
  lists, the verifier's negative tests, a fixpoint and agreement run with `-O`.
- `docs/assurance/execution-boundaries.json`: the new modules registered, and reviews recorded for
  every listed file a stage changes.
- `docs/NATIVE-BACKEND.md` and `NATIVE-BACKEND-ASSURANCE.md`: the mode and its claims, in the same
  pull request. `docs/DESIGN-MAP.md` and `docs/STATUS.md` through the docs lane.

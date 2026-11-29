# Native backend: assurance case and review packet

**Status:** assurance case for `compiler/native.cap` and `lib/native/rt.cap` as of
29 November 2026, written against `docs/architecture/NATIVE-COMPILER-ARCHITECTURE-RFC.md`
("the RFC"). It states what is claimed, on what evidence, what is not claimed, and
where the implementation departs from the RFC. It is also the starting point for the
independent review: section 7 lists what a reviewer should examine first.

Nothing here is a proof. Every item of evidence is a test, a differential comparison or
an independent check of an output; the RFC (§2.6, §19) is explicit that these are not
substitutes for proof or validation, and this document does not present them as such.

## 1. What is claimed, by RFC release profile (§16)

| Profile | Status | Basis |
|---|---|---|
| Experimental | **met** | — |
| Self-hosted | **met** (Linux x86-64) | the native compiler compiles itself to a byte-identical executable (`make native`); tested on every run |
| C-free production | **partly met** | no C compiler, generated C, C runtime or C library is used to build or run native programs or the native compiler once a native compiler exists; the Python seed can produce that compiler directly. Not yet shown: a CI build with the C toolchain and Python *absent*, and a pinned, independently reproduced seed (§13) |
| Conforming CCAM | **not met** | the backend does not lower through CCAM (section 2) |
| Assured scalar native / assured managed native | **not met** | no translation validation against CCAM, no proof of root completeness |
| Certified | **not met** | no certificate or evidence-carrying manifest (§12) |

A release that includes the native backend may claim **Experimental** and, for Linux
x86-64, **Self-hosted**; nothing higher.

## 2. Departure from the RFC: direct lowering from the checked tree

The RFC's accepted direction (§1, §3.2–§3.5, §20) is *checked source → CCAM → native*,
with CCAM as the single semantic authority. `compiler/native.cap` instead lowers the
checked syntax tree directly to x86-64. This was done to reach a working C-free,
self-hosting compiler over the whole language now; CCAM v0.1 covers a scalar profile
only, and the aggregate, memory and effect profile (CCAM v0.2, RFC §3.3, §17 A1) is not
yet specified.

Consequences, stated plainly:

- The semantic reference for the native backend is mainly the **C backend**
  (differential testing); CCAM is a reference only for its scalar subset (option 3). Agreement with the C backend is evidence that the two compilers
  agree, not that either agrees with a specification.
- §3.2's requirement that the lowerer independently enforce its accepted subset is met
  in part: unsupported nodes are refused, but the backend trusts the checker's types.

Options for the project (a decision for its owner, not for this document):

1. **Record the deviation** as a temporary, explicitly experimental profile, and keep
   the direct backend as the production native path until CCAM v0.2 exists.
2. **Retarget** `native.cap` to lower from validated CCAM once CCAM v0.2 is specified:
   the instruction encoder, ELF writer, runtime, collector and its maps are independent
   of the input representation and can be kept.
3. **Validate per program** in the meantime: where a program lies in the CCAM v0.1
   scalar profile, compare native execution with the CCAM evaluator as well as the C
   backend.

The recommendation is 1 now and 2 as the target. Option 3 is in place for the scalar
subset: `tests/native/ccam_fuzz.py` generates random programs inside the subset that
`verification/ccam_lowering.cap` accepts (integer and boolean locals, checked arithmetic,
short-circuit operators, branches, bounded loops, calls, literal output), runs each in
the CCAM evaluator (`tools/ccam_eval.cap`) and natively, and requires the same output,
the same 64-bit results (printed bit by bit) and the same trap with the matching check.
Values are biased to the edges, including `INT64_MIN % -1 == 0` and `INT64_MIN / -1`
(a trap). The suite runs 1,000 programs, `--full` 20,000; a deliberately wrong evaluator
is detected. Only 6 of the repository's 385 programs lie in the subset today, because
CCAM's output is limited to literals; the subset grows as CCAM does.

## 3. Trusted computing base

A native executable's behaviour depends on:

1. **The front end** (`compiler/{ast,lexer,parser,checker}.cap`), shared with the C
   backend.
2. **The code generator** (`compiler/native.cap`, sections "code generation" onward):
   expression and statement lowering, the record of every pushed temporary's type, frame
   and object descriptors, safepoint records.
3. **The machine-code routines** emitted by `native.cap`: `alloc` (fast path),
   `stralloc`, `concat`, `streq`, `slice`, `char_str`, `int_to_str`, `join`, `list_new`,
   `list_push`, `list_pop_p`, `list_pop_i`, `list_clear`, `box`, `print`, `println`,
   `flush`, `write_all`, `stdin_fill`, `stack_overflow`, the start-up code and the
   bodies of the `INTRINSIC` declarations in `rt.cap` (system calls, `rt_peek`,
   `rt_poke`, `rt_zero`, environment and argument access, the random source).
4. **The runtime in Capstan** (`lib/native/rt.cap`): checked like any program, but trusted
   for its meaning (validators, escapes, maps, the collector, cryptography).
5. **The ELF writer** in `native.cap` and the **Linux kernel** system-call ABI.

Items 2 and 3 are where a defect could break memory safety. Item 4 can be wrong, but
cannot corrupt memory except through `rt_peek`/`rt_poke`, which only the collector uses
and which the compiler refuses in any other file (CWE-284).

## 4. Translation contracts (RFC §4) and their evidence

| Stage | Contract (informal) | Evidence | Status |
|---|---|---|---|
| Checked tree → machine code | values, left-to-right evaluation, short-circuit, every run-time check with the C backend's message, CWE and status | 86 conformance programs and examples identical on stdout, stderr and status; 18 forced check failures; the compiler, compiled natively, identical to the C-built one on 662 runs and on its own source (N2, N3) | tested |
| Runtime functions | each mirrors the named C runtime function | differential tests (validators and escapes on 90,000 slices of source and random bytes, maps, crypto cross-verification, io programs, the language server and formatter drivers) | tested |
| Collector roots | every live reference is discoverable at every collection | 80 programs identical collecting at every allocation with every freed block quarantined (`CAPSTAN_GC_VERIFY`); the compiler compiles itself identically under quarantine, and collecting every 500 allocations (`--full`); executables with their call records or frame descriptors removed are detected | tested, with a run-time check of the consequence; **no proof** |
| Collector heap | blocks, free lists and sweep preserve the heap | bounded-heap runs (`churn` in 16 MiB; the compiler in 64 MiB); block-start bitmap guards tracing | tested; **no proof** |
| Machine code → executable | segment permissions, layout, entry, collector metadata well-formed | `tools/native_check.cap`, an independent validator, on the executables the tests build, with negative controls | **independently checked** per executable |
| Checked tree → machine code, scalar subset | agrees with CCAM, the RFC's semantic authority | random programs in the CCAM subset: same output, 64-bit results and traps under the CCAM evaluator and natively (`tests/native/ccam_fuzz.py`) | tested against the reference machine |
| Self-hosting | the native compiler reproduces itself | native fixpoint; Python seed produces the same executable | tested (not a correctness argument: RFC §13) |

## 5. The collector's contract (RFC §7.3)

| RFC item | Implementation |
|---|---|
| object descriptors and pointer maps | one per struct, enum variant, grant, policy-argument record; atomic and reference-array kinds |
| frame layout and root slots | descriptor at `[rbp - 8]`; reference slots zeroed on entry; parameters listed |
| safepoint placement | every call from a Capstan function body; collection happens only inside allocation |
| live-reference computation | conservative in liveness (a dead reference in a slot or temporary keeps its object), precise in type (no word is treated as a reference unless the compiler says so) |
| relocation | **none**: the collector does not move objects, so no relocation claim is made |
| collection during runtime helpers | helpers' frames carry empty descriptors; every argument they hold is also in the caller's recorded temporaries |
| unwind and trap cleanup | traps stop the program; there is no unwinding |
| collector failure | heap exhaustion stops with the C runtime's CWE-400 check, reported from a reserve beyond the limit; without memory for even that, status 102 |

Deviation from `docs/architecture/NATIVE-CAPSTAN-GC.md` §3: roots are found by walking the
frame-pointer chain with per-call stack maps, not through a separate shadow stack.

## 6. Known gaps and open obligations

1. Lowering through CCAM (section 2).
2. A proof of root completeness: that every reference live at a safepoint is in the
   recorded temporaries or frame descriptor. `CAPSTAN_GC_VERIFY` checks the consequence
   in each test run: it detects a missed root whose object is used again, either when a
   later collection reaches it through a recorded root (a CWE-416 check) or by the
   quarantine pattern appearing in the program's results. It does not detect a missed
   root whose object is never used again, which is harmless, and it runs only where
   tests run it. The check is part of the collector it tests, but it is independent of
   the maps the code generator emits.
3. Constant-time behaviour of `secret_eq`, `hash_verify` and `verify_password` holds in
   the source; it is not verified at the machine-code level (RFC §5).
4. Translation validation of code generation (RFC §6.2) beyond the image and metadata
   checks of `native_check`.
5. A build with the C toolchain and Python absent, and an independently reproduced seed
   (RFC §13).
6. Performance: about two to four times the C build's run time (no register allocation;
   every check kept).
7. Other targets (RFC §14): each needs its own ABI, object, loader and runtime contract.

## 7. For the independent reviewer

Suggested order, highest risk first:

1. **Temporaries and safepoints** (`tpush`, `tpop`, `tdrop`, `tcall`, `safepoint` and every
   use in code generation): a push recorded with the wrong reference flag, or a call
   without a safepoint, is a missing root. Look especially at `nx_authorize`,
   `emit_equal`, compound assignment to list elements, and `sql_query`/`run`.
2. **`emit_alloc` and `rt_gc_alloc`**: size rounding, the 2^48 bound, block headers, the
   start bitmap, zeroing, the slow-path arguments (caller frame, return address, stack).
3. **The collector** (`rt_gc_collect`, `rt_mark_word`, `rt_trace`, `rt_sweep`,
   `rt_free_run`, `rt_take_free`, `rt_take_fit`): marking bounds, the mark-stack
   capacity argument (one word per block; blocks are at least 24 bytes), splitting,
   wiping, retraction of the bump pointer.
4. **Machine-code string and list routines** (`concat`, `slice`, `join`, `list_push`,
   `int_to_str`): bounds, overflow, and which registers survive an allocation.
5. **Intrinsic substitution** (`is_intrinsic`, `nx_function`): bodies are replaced only for
   the listed names declared in `lib/native/rt.cap`; and **the refusal** of calls to
   runtime functions from programs (`nx_call`).
6. **Start-up** (`emit_start`): stack limit, boot heap, heap, bitmap and mark-stack
   reservations, the order in which collection is switched on.
7. **The ELF writer** (`elf_image`), checked independently by `tools/native_check.cap`.

Tools: `capstanc native --map symbols.txt` writes function addresses for gdb;
`CAPSTAN_GC_STRESS=1` collects at every allocation; `CAPSTAN_GC_VERIFY=1` quarantines
freed blocks and reports a freed object that is reached again; `CAPSTAN_GC_STATS=1`
reports heap use; `tools/native_check.cap` validates an executable;
`tests/native/strip_roots.py` removes root maps from an executable, to show that a
missing root is detected.

# Changelog

Every release is gated by `scripts/release-check.sh` and the full test suite
(`tests/run.sh --full`) on Linux (GCC, Clang) and macOS (Clang). See
[docs/TESTING.md](docs/TESTING.md).

## 0.4.0 (unreleased)
- K1.1 linear resources (`docs/SPEC.md`, Declarations): `linear struct` declares a resource that must be given back exactly once, such as a reference count, an enabled device or a DMA mapping. The checker follows each value through branches, `match`, loops, `&&`/`||`, early returns, `break` and `continue`: keeping one past its scope or overwriting or discarding it is `error[CWE-772]`, releasing it twice or inside a loop that may run again is `error[CWE-1341]`, and using it after release is `error[CWE-672]`. Methods borrow their receiver; only the defining module may create a value or end one with `destroy(v)`, which generates no code. Linear values cannot be stored in fields, collections, enum values or constants yet. Checker and parser only: both backends and stage 0 are unchanged apart from the keyword. The CWE atlas gains attempts for CWE-404, 672, 772 and 1341; the K0 study's per-class outcomes are unchanged (CWE-772 remains a kernel override until kernel bindings exist).
- The C-free native backend implements the ten host-I/O builtins (`lib/native/rt.cap`, over eleven one-system-call intrinsics in `compiler/native.cap`), so Shroud's Wayland window builds as a static executable with no C compiler, C runtime or C library. Every scripted-compositor scenario runs from both backends; with `--full`, the native click scenario also runs collecting at every allocation with freed blocks quarantined. `examples/shroud/window.cap` gains `--size W H`.
- Coverage: `compiler/native.cap` gets a line-coverage floor of 98.0% in `tests/coverage_floors.txt` (measured at 99.0% since #743), so the nightly `--full` run fails if the native backend's coverage drops.
- Fix: a grant whose policy takes an enum argument was always refused by the C backend (`grant used with a different policy argument value`, CWE-639), because the argument comparison read the wrong node field and compared no variants. The comparison now covers every variant and its payload, as the native backend already did; `tests/accept/grant_argument_values.cap` pins the accepted case (optional and enum arguments) beside the existing refusal tests. Found while restoring the nightly coverage floors.
- Faster pull-request CI: `tests/run.sh` runs as three shards in parallel (`CAPSTAN_SHARD=hol|native|rest`, checked by `tests/unit/run_shards.py` to cover every section exactly once), and the HOL libraries are tested in parallel. Ordinary pull requests run the `ci`, portable-assurance and anchor-smoke platform matrices on ubuntu-latest/gcc only; merge-train pull requests (`train/*`), pushes to `main`, manual runs and the nightly run all three platforms, so every platform still tests every change before it lands. The nightly run is unchanged (unsharded, `--full`). Seven more workflows cancel superseded pull-request runs.
- Merge train (`tools/merge_train/`): lands approved, green pull requests in batches of up to four through one train pull request, with bisection on failure, since GitHub's merge queue is unavailable to this repository. Not yet in use: running it needs the project owner's approval.
- HOL key-theorem manifest (RFC D4, P-SPEC-01): the release theorems (theorems 1, 4, 5 and 6 of the end-to-end slice) are listed in `lib/hol/manifest.cap`, and each one's *specification closure* (its statement, together with every defined type and constant it reaches and its definition, down to the kernel's primitives) is pinned in the generated `lib/hol/key_theorems.cap` and set out for readers in `docs/architecture/KEY-THEOREMS.md` (`tools/hol_key_theorems.py`). `kt_check` compares the pinned closures with the theorems the kernel proves, in `fn_correct`'s tests and after the library-by-library replay, so a change to any definition a release theorem rests on fails until it is regenerated and reviewed. The kernel identifies a constant by its name together with its definition, so two different constants can print alike. The closure tells them apart and marks a second definition of the same name.
- Compiler mutation testing is gated by a ratchet, a test-policy change approved by the project owner on 1 Dec 2026. `tests/mutation/known-survivors.txt` lists surviving mutants of pre-existing code, keyed by operator and hashes of the line and its neighbours so that line drift does not matter. A campaign fails on an unlisted survivor and on a listed mutant that is now killed (the list only shrinks). The message says whether the code predates the list (kill it, or list it in a reviewed PR) or is new (kill it). Stale entries are reported on every pull request. `tests/mutation/baseline-sites.txt` freezes what "pre-existing" means. The sample size, compilers and thresholds are unchanged.
- Compiler mutation testing: under clang the mutation baseline now compiles generated C with the same extra warning exemptions as `tests/run.sh` (it stopped at `range_call_recursion_grows.cap` on 29 Nov). New tests kill the mutants that survived the nightly runs of 26–29 Nov and their neighbours: safe HTML contexts and five more unsafe ones for `escape_html()`, every debug-switch name in release builds and a debug switch outside them, U+061C and non-ASCII text sharing its bytes, a file ending in a lead byte, a match case that does not return, and range facts from comparisons with the constant on the left (`tests/accept/ranges_constant_left.cap`).
- Nightly coverage gate restored: `tests/coverage.py` accepts GCC 13's `branch N never executed (fallthrough)` records (and pins its gcov parser with a self-test), and now measures the workloads the suite already runs but coverage did not see: the native backend, the import-graph budgets, the native CLI's workspace loading, the shroud, crypto and keel checkers and the interval property tests' driver. New runtime unit tests drive the collector's and runtime's invariant and bound checks, released-page reuse and secret-page reformatting. Every file is back above its floor; no floor was lowered.
- Documentation: `docs/STATUS.md` and the README brought up to date with theorem 7 (translation validation by test, #723), RFC §22.7 (#724, D5 a hard gate) and replay of theorems 1 to 6 within budget (#727); `docs/STATUS.md` also records the first Shroud window (#725), the lane rules (#730), #726, #734 and #739. No code changes.
- HOL replay within CI resources (RFC D5): theorems 1 to 6 of the end-to-end slice are re-derived by the independent checker, library by library, in about 17 minutes with a 3.9 GB peak (`lib/hol/replay_slice_tests.cap`, run by `tests/run.sh --full` within a 40-minute, 6 GB budget enforced by `tests/hol_replay_budget.py`). Proof records point to their premises' records rather than the premise theorems; the kernel can seal a theorem or a step (`hol_seal`, `hol_seal_record`), replacing its record with a reference to a certificate the checker has accepted; the checker keeps accepted statements across certificates and re-derives each in a fresh table; `lib/hol/checkpoint.cap` writes, checks and seals, keeping sub-proofs of 2,000 steps or more so they are checked once; `lib/hol/seal_gen.cap`, generated by `tools/hol_seal_gen.py`, seals every theorem a theory keeps. Before this, building `cap_sem` with logging on was killed above 6 GB.
- Shroud keyboard core for Wayland (`lib/shroud/xkb.cap`, `lib/shroud/keyboard.cap`): a bounded, fail-closed reader for XKB text keymaps (the `wl_keyboard.keymap` format) written in Capstan, so no C keyboard library enters the trusted base; key types, virtual modifiers derived from compat interpretations and modifier maps, Caps Lock, layout groups and key repeat as libxkbcommon computes them. Keys become Shroud key events (Tab, Enter, Space, Escape, Backspace, Delete, arrows, Home, End, Page Up/Down) and UTF-8 text events; repeat runs on the host's monotonic clock with a bounded burst after a stall; `wl_keyboard` frames are decoded with exact-length checks. `tests/shroud/check_xkb.py` compares 46,704 keysym lookups and every repeat flag for US, German, French and US+Russian keymaps with libxkbcommon 1.6 where it is installed (golden digests otherwise), runs 107 behaviour assertions and 300 hostile keymap mutations, also under ASan+UBSan. Not yet: connecting it to the window (needs inbound descriptors), dead keys and Compose.
- Shroud's first native window (S1, Linux/Wayland; `docs/SHROUD-LINUX-HOST.md`): `examples/shroud/window.cap` opens a real window, presents Shroud frames through `wl_shm` and takes pointer input, activation, resize and close. The Wayland client (`lib/shroud/wayland_client.cap`) is Capstan. New opaque host-handle types `DisplayConnection`, `ShmAuthority`, `SharedMemory` and `MonotonicClock`, and ten host-I/O builtins in the C backend and runtime: authority is issued only in `main` or a test (CWE-250), handles cannot be compared, printed or forged, shared memory is budgeted and sealed, sends are all-or-poison and inbound descriptors are refused. Tested against a scripted compositor (real `SCM_RIGHTS` and memfd; seven scenarios, five of them adversarial) and, where installed, a headless Weston. The native backend refuses the new builtins for now.
- Native compiler RFC §22.7, approved by the project owner: assurance traceability. Existing CWE claim records link to the D4 theorem manifest, with exclusion claims scoped to admitted programs, a profile and a threat model; verified optimisations need a correctness proof or a checked certificate, with performance measured separately; a claim-linked trust inventory; replay budgets per theorem, with D5 a hard gate for widening the formal proof (step 7's corpus test is test evidence and may come first); and independent Lean proofs of key security invariants. Documentation only.
- Native compiler RFC Amendment 2 (`docs/architecture/NATIVE-COMPILER-ARCHITECTURE-RFC.md` §22), approved in direction by the project owner: the HOL kernel in Capstan is the proof of record; the verified compiler is defined in the logic and its production emitter generated from the definitions by proof-producing translation, with a byte comparison against `native.cap` as the interim link; theorems are stated from frozen CCAM profiles; Lean restates the key theorem statements and the executable CCAM models are the test oracle; replay within CI resources is a gate; kernel soundness and an in-logic bootstrap are goals; the native backend becomes the default only once the compiler is proved. Documentation audit (`docs/DOCUMENTATION-AUDIT.md`): a single current status page (`docs/STATUS.md`), the proof strategy and stale status lines brought up to date, direction notes on Lean-era documents, historical snapshots marked, and the README updated. No code changes.
- HOL libraries and the first compiler correctness theorems, all through the kernel's ten rules with no new axioms and every theorem proved with no hypotheses: arithmetic and ordered rewriting, order, subtraction and pairs; division with remainder (unique quotient and remainder), exponentiation and binary numerals (2^64 computed by proof); 64-bit words with modular arithmetic, associativity and distributivity, and signed comparison; the conditional and pair surjectivity; lists and binary trees with induction and primitive recursion. On these: model compilers from expressions to a stack machine (with variables, and for assignment programs over a store) and to a register machine, each proved correct (for the register machine, the value lands in the target register and every lower register is preserved), and the little-endian encoding of 64-bit immediates (the eight bytes of a word decode to it). Libraries `lib/hol/*.cap`, 45 test files in the HOL section of `tests/run.sh`; see `docs/architecture/HOL-KERNEL.md`. These are theorems about models, not yet about the production compiler.
- End-to-end translation validation (`tests/native/e2e_tv.py`, `lib/hol/e2e_model.cap`, `tools/e2e_tree.cap`): theorem 7 of `docs/architecture/E2E-SLICE.md`, checked by test. For six programs in `tests/native/e2e/`, the bytes `compiler/native.cap` emits for the function equal the encoding of the model compiler's code, proved in the HOL kernel, apart from the frame descriptor, data and limit addresses, the stack-overflow jump and the panic words, which the model leaves open. Run by `tests/run.sh`.
- HOL correctness of the model compiler for a function (`lib/hol/fn_frame.cap`, `lib/hol/fn_correct.cap`): theorem 6 of `docs/architecture/E2E-SLICE.md`. The prologue, body and epilogue `compiler/native.cap` emits for an int-only function reach `ret` with the returned value in `rax` (0 when the body ends) and the caller's `rsp` and `rbp`, memory outside the frame unchanged, or the overflow panic, as `EXEC` says; when the stack limit is reached, the stack-overflow stop. The machine model gains CF and the prologue's instructions.
- HOL correctness of the model compiler for statements (`lib/hol/compile_s.cap`, `lib/hol/cs_correct.cap`): theorem 5 of `docs/architecture/E2E-SLICE.md`, `|- !n. SC n`. For every well-formed statement, the code `compiler/native.cap` emits for assignment, sequencing, `if`, `while` and `return` does what `EXEC` says: it ends after the statement's code with the new store in the frame, or at the function epilogue with the returned value in `rax`, or at the overflow panic.
- HOL fuel monotonicity for statement execution (`lib/hol/fuel.cap`): a `cap_sem` run that did not run out of fuel gives the same result with any more fuel, the first step of theorem 5 (statements) in `docs/architecture/E2E-SLICE.md`.
- HOL correctness of the model compiler for expressions (`lib/hol/ce_correct.cap`): theorem 4 of `docs/architecture/E2E-SLICE.md`, `|- !tr. CORR tr`. For every expression, the code `compiler/native.cap` emits, run from a frame holding the store, ends after the expression's code with `rax` holding its value, `rsp` and `rbp` restored and memory unchanged outside its own pushes, or at the overflow panic when a checked `+`, `-` or `*` is out of range. With group laws for 64-bit words (`lib/hol/wordring.cap`).
- HOL model compiler for expressions (`lib/hol/compile_e.cap`): `CE`, the instructions `compiler/native.cap` emits for each `cap_sem` expression form, with code placement (`AT`, and its law for appended code) correctness for literals and variables, and the infrastructure for the binary case (run composition, depth, push addresses, separation and frames). The semantics and the machine model are now built on one signed-value theory (`_from` constructors).
- HOL x86-64 machine model (`lib/hol/x64m.cap`): registers, stack memory, flags and a program counter, with 16 instructions and their step rules. Proved: push/pop, and that the checked `+`, `-` and `*` blocks the native backend emits continue with the true result exactly when it is in range and otherwise stop at the overflow panic.
- HOL signed comparison by flags (`lib/hol/x64cmp.cap`): `cmp` followed by `setl`, `setle` or `sete`, the code `compiler/native.cap` emits for `<`, `<=` and `==`, is proved to give the true signed comparison of the operands' values, including when the subtraction overflows.
- HOL semantics of a Capstan subset (`lib/hol/cap_sem.cap`): programs as data (checked `int` expressions, comparisons, assignment, sequencing, `if`, `while`, `return`), expression evaluation by tree recursion and statement execution by fuel, with traps defined by the true integer result as `docs/SPEC.md` specifies. Proved: the rule for every expression and statement form, checked `+` of literals (the true sum or a stop), and a loop example.
- HOL linear arithmetic (`lib/hol/arith_dp.cap`): a proof-producing decision procedure for implications between linear inequalities and equations over the natural numbers, with nonlinear subterms as atoms. Untrusted Fourier-Motzkin search finds a certificate; the kernel checks its replay. It proves in one call the inequalities that the overflow proofs needed by hand, and refuses false goals.
- HOL x86-64 model, first part (`lib/hol/x64.cap`): `add`, `sub` and `imul` on a register file, with the overflow flag defined by the true signed result as in the Intel manual. Proved: each flag equals the checked-arithmetic rule (`OF_ADD = add_ovf`, `OF_SUB = sub_ovf`, `OF_IMUL = mul_ovf`), the destination holds the true result when the flag is clear, and no other register changes. A test checks that the native backend compiles checked `+`, `-` and `*` to exactly these instructions followed by `jno`.
- HOL checked arithmetic, stage 2 (`lib/hol/sval.cap`): the signed value `sval` of a 64-bit word and the range `in_range64` = [-2^63, 2^63). Proved with no hypotheses: every signed value is in range and `sval` is injective; the sign-bit overflow rule for `+` holds exactly when the true integer sum is out of range, and otherwise the word sum's signed value is the true sum; the same for `-` (through `(a - b) + b = a`); and for `*`, the word product's signed value is the true product whenever that is in range. The replay test re-derives the subtraction theorem in the independent checker. `lib/hol/wordlaws.cap` gains `word_laws_from`, and `lib/hol/int.cap` the laws `(i + j) - j = i` and `(i - j) + j = i`.
- HOL integers (`lib/hol/int.cap`): a new type `int` of equivalence classes of pairs of natural numbers, as in HOL Light, with addition, negation, subtraction, multiplication, the embedding of the naturals and the order; their ring laws (commutativity, associativity, identities, inverse, distributivity) and order laws (a total order compatible with addition), and the embedding injective and preserving +, * and <=. No new axioms; the independent replay checker re-derives integer theorems through the type definition. This is the ground for stating Capstan's checked `int` arithmetic exactly.
- HOL checked arithmetic, stage 1: the overflow rules for signed 64-bit `+` and `-` by the sign bit (as the x86-64 overflow flag computes them), with laws: `add_ovf` is symmetric, opposite signs never overflow `+` and equal signs never overflow `-`, `a - a` never traps, and `a + 0 = a` without trapping (`lib/hol/checked.cap`). The exact correspondence with the integer range, and multiplication, come next.
- HOL proof replay at scale: the proof file shares structure (each type, term node and step written once, by number) and the independent checker hash-conses its terms, so all five compiler correctness theorems (stack, stack with variables, statements, registers, byte encoding) now replay; the stack compiler's 606,000 steps take about 30 seconds. The kernel gains a read-only raw view of terms (`RawTm`, opaque) and scratch marks the kernel never reads.
- HOL kernel proof logging: each theorem can record the rule and inputs that derived it, for replay by an independent checker; on only when the constant `K_LOG` is true (off by default, results unchanged, the record private like the rest of a theorem). The kernel's reliance on single-threaded use (its identity probe) is recorded; Capstan has no threads.
- HOL proof kernel in Capstan (`lib/hol/kernel.cap`, `docs/architecture/HOL-KERNEL.md`): an LCF-style checker for higher-order logic (HOL Light's ten primitive rules, conservative definitions of constants and types, the eta, choice and infinity axioms). Theorems are opaque values only the kernel can build; bound variables are de Bruijn indices, so substitution cannot capture; constants are identified by name and definition, so the kernel has no global state. 22 tests, including 11 refused unsound steps; six planted soundness bugs are each caught; forging a theorem is a compile error. The first step towards proving the compiler in Capstan. Built on it, untrusted: basic logic (`bool.cap`), rewriting (`rewrite.cap`), classical logic with excluded middle derived from the choice axiom (`classical.cap`), and a tautology checker (`taut.cap`); a term parser (`parse.cap`), existential reasoning (`quant.cap`), and the natural numbers from the axiom of infinity with the Peano properties and the primitive recursion theorem (`nums.cap`). Constant and type identities are compared exactly and linked once proved equal (union-find, with an exact same-object test), about 185 times faster than re-comparing definitions, with no cryptographic assumption.
- Native collector verification mode (`CAPSTAN_GC_VERIFY`): freed blocks are quarantined (never reused, filled with a pattern), so a missed root is reported with a CWE-416 check when a later collection reaches the freed object, or shows as the pattern in the program's results. The N5 tests now run all 80 programs collecting at every allocation in this mode, and the native compiler compiles itself in it; executables with their call records or frame descriptors removed (`tests/native/strip_roots.py`) are detected.
- Native backend against CCAM: `tools/ccam_eval.cap` runs a checked program in the CCAM reference evaluator, and `tests/native/ccam_fuzz.py` requires random programs in the CCAM scalar subset to give the same output, 64-bit results and traps under CCAM and natively (1,000 programs per run, 20,000 with `--full`; a deliberately wrong evaluator is detected). This is option 3 of the native backend assurance case.
- CWE catalogue: every one of the 956 weaknesses in CWE 5.0 is now tested by the atlas or assessed in `tests/cwe/catalogue.csv`, with what Capstan could do about it and where the measure belongs (`docs/CWE-CATALOGUE.md`; the test suite fails if a CWE 5.0 weakness is missing). The atlas gains 89 attempts (344 weaknesses, 390 attempts) and three new gaps: `validate_path()` accepts macOS `..namedfork` paths (CWE-72), credentials in source comments are not scanned (CWE-615), and `validate_int()` accepts leading zeros (CWE-1389). An `absent` attempt may now name the diagnostic it must produce.
- Native backend assurance: `docs/assurance/NATIVE-BACKEND-ASSURANCE.md` states, against the native compiler RFC, which release profiles the native backend meets (Experimental; Self-hosted on Linux x86-64) and which it does not, records its direct lowering from the checked tree as a departure from the RFC's CCAM pipeline, lists the trusted computing base and the evidence for each translation contract, and gives a review order for an independent reviewer. `tools/native_check.cap`, sharing no code with the emitter, validates each native executable: ELF headers, segment permissions (no writable code, no executable data or stack), layout, entry point, and the collector's safepoint, root and frame tables. The tests run it on the executables they build and check that tampered images are rejected.
- Native backend, whole language (milestone N6): secrets and the crypto builtins (`hash`, `hash_verify`, `hash_password`, `verify_password`, `needs_rehash`, `secret_env`, `secret_eq`) and `assert`, in Capstan, mirroring the C runtime; password records made natively verify in the C build and the reverse. All 86 conformance programs and examples compile natively and behave identically. The native collector wipes every block it frees. Programs that call the native runtime's internal functions are refused (CWE-284).
- Native collector (milestone N5): native programs have a precise, non-moving mark-and-sweep garbage collector written in Capstan (`lib/native/rt.cap`). The compiler emits a layout descriptor for every object kind, a descriptor of every frame's reference slots, and a safepoint record at every call, so nothing is scanned conservatively; a block-start bitmap means a mistake could only retain garbage, never touch a non-object. Collection follows allocation volume (max(4 MiB, live)); free lists by size with splitting; `CAPSTAN_GC_STRESS` and `CAPSTAN_GC_STATS` as in the C runtime. 74 programs behave identically collecting at every allocation; `tests/gc/churn.cap` runs in 16 MiB; the compiler compiles itself in 64 MiB. Also: `capstanc native --map` writes a symbol map for debuggers; programs cannot call the runtime's internal `rt_*` functions (CWE-284); literal integer constants are folded; `Map.remove` deletes by backward shift instead of rehashing every key.
- Native backend (`compiler/native.cap`, `capstan native --x64`): the production compiler writes x86-64 Linux executables itself, with no C compiler, assembler, linker or C library. Every run-time check of the C backend is kept, with the same message, CWE and status; code pages are never writable and the stack is not executable; deep recursion stops with the CWE-674 check. Its runtime is `lib/native/rt.cap`, ordinary checked Capstan, plus machine-code routines generated by the backend. Milestone N1: the compiler's lexer, compiled natively, gives identical tokens and diagnostics on all 698 repository sources; 56 of 86 conformance programs and examples compile natively and behave identically, and the rest are refused with a diagnostic. No collector yet (N5). See `docs/NATIVE-BACKEND.md`.
- C-free self-hosting (native milestones N2-N4): the compiler, compiled natively, matches the C-built compiler on every test source and compiles itself natively to an executable that reproduces itself byte for byte (`make native`, `build/capstanc-native`, 500 KB, no C library). Stage 1 under the Python seed emits the same executable directly. The native runtime gains `Map` (insertion order; SipHash-1-3 under a random key, CWE-407), list `insert`, `remove_at`, `clear` and `sort`, and `write_file`; 62 of 86 conformance programs and examples now compile natively.
- Native backend: enums and `match`, policies, grants and protected functions (the C backend's CWE-863, CWE-639 and CWE-367 checks at every protected call), `escape_html`, `escape_csv`, `escape_json`, `validate_path`, `validate_range`, `taint_char`, `read_line`, `read_bytes`, `flush`, and the `sql_query` and `run` demonstration sinks. 80 of 86 conformance programs and examples compile natively and behave identically; secrets and the crypto builtins remain. The language server and formatter, compiled natively, pass their own test drivers.
- Add an experimental direct Linux x86-64 ELF backend for checked scalar Capstan programs with metered control flow and full signed 64-bit results.
- Require explicit finite source-level bounds for command-line arguments, file reads, standard-input lines and environment secrets; runtime checks preflight limits before allocating or copying input.
- Shroud: retain and enforce sfnt table-local spans for cmap subtables, loca entries and hmtx metrics; reject in-file adjacent-table borrowing with deterministic regression fixtures
- CCAM research prototype: add a bounded process-lifetime region-heap model with nominal record/array references, array bounds/initialisation, opaque validated references, byte/object/work budgets and temporary-allocation peak limits; not yet integrated into normative CCAM or native code generation
- Security assurance: make v1.0 a C-free, evidence-gated release on Linux, macOS and Windows; add mandatory CWE/security acceptance criteria, explicit unknown/residual evidence states and a per-release assurance scorecard. Current C-backend status remains explicit; this is a release requirement, not a claim of implementation.
- Security: password verifier accepts only the canonical 123-byte, 600,000-iteration PBKDF2-SHA256 record profile and caps password inputs at 256 bytes; malformed, noncanonical, oversized and legacy-cost records are rejected before KDF work. The format is unreleased in 0.4.0, so no legacy-record compatibility is promised; development credentials using older profiles must be recreated before upgrade.
- Anchor A0: headless IDE workbench prototype using Shroud S0; static navigation and read-only preview only, with no live compiler connection or project commands executed
- Anchor direction: WYSIWYG Shroud designer with Capstan source as the authoritative representation, plus a curated, version-pinned catalogue of security-reviewed components
- Anchor catalogue contract: immutable package/dependency identity, signed provenance, scoped assurance claims, offline verification with explicit revocation freshness, transitive capability accounting and authentication-specific review gates
- Security: reject embedded-NUL `secret_env` names at compile time and runtime; cap `read_line()` input at 1 MiB with a fail-closed CWE-789 diagnostic and boundary regressions
- Authorisation: reject policies with more than eight struct-identity roles at compile time instead of accepting code that later fails closed at runtime
- Security: the compiler refuses to proceed when interprocedural taint summaries exhaust their fixpoint budget; a deep helper-chain regression prevents CWE-20 laundering through incomplete analysis
- Assurance: CI and release assembly fail when active or qualified claims have stale reviews/evidence; empty claim inventories are invalid, and stale MEM-001 is downgraded pending re-review
- Assurance: claim reviews and evidence now report stale status when covered implementation or evidence artifacts change after their recorded Git revision
- Shroud, the cross-platform GUI library, begins (`lib/shroud/`, design in `docs/SHROUD.md`), written
  entirely in Capstan: an anti-aliased integer rasteriser, a hardened TrueType parser, strict UTF-8
  text, constraint layout, sixteen widgets, keyboard navigation and focus, an accessibility tree
  with WCAG 2.2 checks, and light and dark themes. Text fields yield `Tainted`, deceptive
  characters in untrusted text are shown rather than obeyed (CWE-451), and danger buttons are
  guarded against clickjacking (CWE-1021). It renders headless to PNG until the platform embedders
  arrive. Checked against exact polygon areas, fontTools, Python's UTF-8 decoder and zlib, fuzzed
  with damaged fonts, and pinned by golden frames that are identical on every platform. It bundles
  Latin subsets of the DejaVu Sans fonts (Bitstream Vera licence), which the SBOM now lists.
- CI: pushes are tested only on `main` (branches through their pull requests), and a newer commit on
  a pull request cancels the older run, so bursts of commits no longer queue dozens of runs
- `AGENTS.md` for OpenAI Codex, identical to `CLAUDE.md` (a test checks): every change through a
  pull request, claims on the coordination issue, and every commit and comment names its agent
- IDE supply-chain design (DESIGN-MAP section 5): a live SBOM including the toolchain, continuous
  checks against every vulnerability source with reachability and VEX, and remediation by default
  behind signature, capability, cooling-off, test and compatibility gates
- Collector returns empty pages to the operating system beyond a reserve, and reuses them for any
  size class before requesting new memory; empty pages are no longer swept. A program that builds
  and drops 140 MB ends at 53 MB resident instead of 180 MB and runs 2.6 times faster
- `List<bool>` stores its elements as C `bool` rather than `uint8_t`: a byte store may alias
  anything, so the C compiler reloaded the list's length and storage after every write. The
  `arrays` benchmark runs 16% fewer instructions.
- Maps hash their keys with SipHash-1-3 under a random key chosen once per process, instead of
  FNV-1a: keys an attacker chooses can no longer be made to collide and turn every lookup into a
  scan (hash flooding, CWE-407). Iteration order is unchanged (insertion order). Checked against
  the published SipHash vectors and an independent implementation; about 5% slower on the
  map-heaviest benchmark.
- `int_to_str` writes digits itself instead of calling `snprintf` (which was 38% of the `strings`
  benchmark): that benchmark goes from 1.9× C to 1.2×, and one more libc formatting call leaves the
  runtime. Checked against `snprintf` on every power-of-ten boundary and a million random values.
- T3 begins: SHA-256, HMAC-SHA256 and PBKDF2-HMAC-SHA256 written in Capstan (`lib/crypto.cap`),
  checked against hashlib on generated inputs, the FIPS 180-4 examples, and the runtime's C
  `hash()` and `hash_password()`; not yet used by those builtins (that needs T1, the standard
  library mechanism).
- Range analysis across calls: each integer parameter gets the range of its arguments at every
  call site in the program (recursion included, by an iterated and widened fixpoint), so checks in
  helpers called with small values are left out. A function called anywhere with any value gets
  nothing; `--keep-checks` still keeps every check.
- `escape_json(t)`: any text made safe inside a JSON string (always valid JSON, and safe inside an
  HTML `<script>`), and `taint_char(c)`: a byte that stays untrusted, so escapes in untrusted text
  (`%41`, `\u0041`) can be decoded without laundering it. Both requested by the language server.
- `read_file()` is bounded: it gives `none` for a file longer than its limit (default 2^30, or
  `read_file(path, max)`), so `/dev/zero` or an endless pipe cannot exhaust memory (CWE-400), and
  opening a FIFO with no writer no longer blocks. The compiler, formatter and language server read
  source files of at most 16 MiB.
- Security fixes from an attack review of the compiler (each with a regression test and an atlas
  entry): bytes of untrusted input stay untrusted when used as list indexes, slice bounds or map
  keys (CWE-20); shells, interpreters and launchers named in `run()` take only literal arguments
  (CWE-78); every computed `run()` argument follows `"--"`, and `validate_path()` refuses a leading
  `-` (CWE-88); `escape_html()` output is rejected in unquoted, URL, event-handler and style
  attributes and in script, style and comment blocks (CWE-79); `hash()` of a `Secret` is an error
  (CWE-532); bidirectional and zero-width characters are rejected in source (CWE-1007, Trojan
  Source); grants are re-evaluated at each protected call (CWE-367)
- Threat model brought up to date with signed releases, SBOMs and attestations
- `read_bytes(n)` and `flush()`: read exactly `n` bytes of standard input (untrusted, like
  `read_line`; `n` outside 0..2^30 stops with CWE-789) and write out what has been printed, so a
  Capstan program can hold a framed conversation over a pipe. The language server needs both.
- Parser error recovery: after a syntax error the parser resumes at the next statement or
  declaration, so one run reports every independent syntax error (at most 50, so the output stays
  bounded). Needed by the language server.
- The Capstan Challenge, drafted (docs/CHALLENGE.md, DESIGN-MAP section 8): a planned yearly
  prize for writing a vulnerability Capstan claims is impossible, subject to funding for a
  foundation to administer the language; until then, confirmed findings are credited in its hall
  of fame
- Bitwise operators `& | ^ ~ << >> >>>`, hexadecimal literals and `wrapping_add/sub/mul/shl`
  (trusted-base stage T2). Shift counts must be 0..63 (CWE-1335); `<<` that loses bits stops
  (CWE-190); mixing a bitwise operator with another operator needs parentheses (CWE-783);
  bitwise operators on `bool` are rejected (CWE-480). Taint flows through all of them, and the
  range analysis proves shift counts and masks.
- `capstan lsp`, the first version of the language server (DESIGN-MAP section 5, phase A), written
  in Capstan and built with the compiler's own lexer, parser and checker: editors get exactly the
  compiler's diagnostics, with CWE codes linked to cwe.mitre.org. JSON-RPC over stdio with
  Content-Length framing, a JSON parser and writer in Capstan, full and incremental sync, UTF-16
  and UTF-8 positions, imports; JSON-RPC errors for malformed input and bounded sizes (CWE-400);
  no `trust()`. Tested for agreement with the compiler on every test program, protocol behaviour,
  sanitizers and fuzzing (`tests/lsp/`). Pure Capstan, using `read_bytes()` and `flush()`
- K0, the initial Linux kernel CVE study (`tools/k0/`, docs/K0-KERNEL-CVES.md); its original
  population, cross-field classifier precedence and kernel projections are under correction, and
  its headline figures are withdrawn
  pending a complete pinned source snapshot and independent review
- K1 kernel-mode design (DESIGN-MAP section 7) aimed at what K0 found Capstan does not yet prevent:
  ownership and linear resources, data guarded by its lock, RCU as a type, execution contexts, lock
  levels, structured concurrency, typed views, checked shifts, entry-point policies, speculation
  hardening, bounded loops and declared formats; K0 projects the effect on the same CVEs
- K0 review: the checked-in 2025 labels were produced by the same AI assistant that wrote the
  classifier; independent human relabelling remains outstanding. Held-out/tuning agreement is an
  internal diagnostic, not accuracy or validation evidence, and the fixed sample files apply only to
  the 2025 publication population. The prior population scan omitted delayed publications and the
  kernel UAF/double-free projection was unsupported by application memory-safety guarantees. The old
  counts and percentages are superseded, not current assurance.
- K1.8 extended (speculatively constant-time secrets, automatic per-processor mitigations, CFI) and
  K1.10, proof against a specification: contracts, lock invariants, protocols, termination,
  non-interference between security domains, refinement for the core, an independent proof checker,
  and the guarantee Capstan will claim, with its stated limits
- Testing measured, not assumed: line coverage of the compiler, formatter and runtime with
  enforced floors (`tests/coverage.py`, docs/COVERAGE.md), and mutation testing of the compiler
  (`tests/mutate_compiler.py`); ASan and UBSan on fuzzed programs; every conformance program and
  safety stop at -O0/-O2/-O3 with GCC and Clang; interval-arithmetic property tests; a lint table
  for every credential format, magic-number name and comment marker; end-to-end input/output tests
- 31 diagnostics that no test had triggered (eight security checks) now have tests
- Fixed: `read_line()` lost the bytes after a NUL and merged lines; `read_file()` stopped the
  program on a directory instead of giving none, and trusted the reported size (pipes, /proc)
- Fixed: `escape_log()` let C1 controls (8-bit CSI), bidirectional overrides, line separators and
  invalid UTF-8 through (CWE-117/150); `read_file()`/`write_file()` refuse paths with NUL bytes (CWE-158)
- Fixed: generated C for a function ending in `exit()` warned under -Werror; stage 0 resolved a
  local that shares an enum's name to the enum
- Struct methods
- String interpolation: `$"Hello {name}"`, with every taint and context rule preserved
- Range analysis: overflow, division and bounds checks are left out only where proved
  unnecessary (186 of the compiler's own 855); `--keep-checks` keeps them all.
  The heap is capped at 2^48 bytes, which bounds every length.
- Unboxed `int?` for `if (let v = m.get(k))` and `xs.pop()`
- Benchmarks: `calls` now measures 33 million unfoldable calls; naive Fibonacci is `fib`
- `capstan fmt` formatter (written in Capstan, whitespace-only, verified token for token),
  with `--check` for CI; the repository is formatted and the suite enforces it
- Conformance areas in the specification, with coverage enforced on every run
- Release pipeline: the full suite on every platform before a release is published
- Supply-chain evidence on every release: CycloneDX 1.6 and SPDX 2.3 SBOMs (`scripts/sbom.py`,
  schema-validated), SLSA build provenance (GitHub artifact attestations), keyless Sigstore
  signatures, per-platform reproducibility reports (fixpoint and stage2/stage3 checksums), and
  `scripts/verify-release.sh` to check a download, optionally rebuilding it; workflows pin every
  action by commit and are read-only by default, with write access only where needed
- CWE gap closures: `Html`/`LogText` context types, `sensitive struct`, credential-format
  literal scanning, laundering through collections, heap limit, secret wiping,
  `escape_csv`, `validate_path`, `validate_range`, six new lints

## 0.3.0
- Enums with exhaustive `match`; modules; diagnostics with columns, excerpts and suggestions;
  `x++`; list and map operations; packed `List<bool>`
- CWE red-team atlas covering 254 weaknesses

## 0.2.0
- Garbage collector, stack-overflow guard, `#line` source mapping
- Commercial-grade test suite: crypto vectors, differential and mutation fuzzing,
  sanitizers, GC stress, limits, benchmarks
- Apache-2.0 licence

## 0.1.0
- Self-hosting compiler with CWE-numbered safety diagnostics, taint tracking, secrets,
  policies and grants, agile hashing

# The native backend

`compiler/native.cap` turns a checked Capstan program straight into an x86-64
Linux executable. No C compiler, assembler, linker or C library is involved: the
compiler writes the ELF file itself, and the program makes its own system calls.

```sh
capstan native --x64 program.cap -o program      # or: capstanc native -o program --rt lib/native/rt.cap program.cap
capstan native --x64 --count-instructions program.cap -o program   # counts the instructions it executes
make native                                      # build/capstanc-native: the compiler, compiled by itself, C-free
```

## The C-free compiler

`make native` compiles the compiler with the native backend, then has that
executable compile the compiler again, and checks that the result compiles itself
to an identical file. From then on Capstan builds itself with no C compiler,
assembler, linker or C library: `build/capstanc-native` is a 500 KB static
executable that makes its own system calls, and rebuilds itself in under 0.2 s.

The bootstrap no longer needs a C compiler either. Stage 0 (`bootstrap/capstan0.py`)
runs the compiler under Python, and that stage-1 compiler can emit the native
compiler directly; `tests/run.sh` checks that the result is byte-identical to the
native fixpoint. The C backend and the C runtime remain, as the reference for
differential testing and for platforms the native backend does not target yet.

What is not done: it targets only x86-64 Linux (N7), and it is about two to four
times slower than the C build at `-O2` (no register allocation; every check kept;
password hashing takes about 4 s against 0.3 s).

It is the production route to a C-free Capstan (DESIGN-MAP section 4, `docs/C-FREE-BOOTSTRAP.md`).
The C backend stays as the reference: every native test builds the same program
with both backends and requires identical standard output, standard error and exit status.

## The Helm kernel target

`capstanc native --kernel` builds the same program as a Helm kernel image instead of a Linux
executable: QEMU boots it directly through a PVH note, and the runtime's few system calls are
answered inside the image. The Linux output is unchanged. See
`docs/architecture/HELM-H0C-BOOT.md`; `tests/helm/boot.sh` is its test.

## Status (29 November 2026)

| Milestone | Criterion | Status |
|---|---|---|
| **N1** lexer | `compiler/lexer.cap`, compiled natively, lexes every `.cap` file in the repository with tokens and diagnostics identical to the C build | **done**: every repository source; corrupted sources fuzzed in `--full` |
| **N2** front end | the parser and checker, compiled natively, give the same diagnostics, status and generated C as the C-built compiler on every test, example, library and tool source | **done**: 662 `check`/`build` runs identical |
| **N3** compiler | `capstanc`, compiled natively, writes C output byte-identical to the C-built compiler's for its own source | **done**: 949,521 bytes, identical |
| **N4** C-free self-hosting | the natively compiled compiler compiles itself natively, and that executable reproduces itself byte for byte (a native fixpoint): no C toolchain in the loop | **done**: `make native`; the Python seed also emits the same executable directly, so a bootstrap needs no C compiler at any step |
| **N5** collector | a precise garbage collector for native programs; every program behaves identically when collecting at every allocation | **done**: 80 programs under `CAPSTAN_GC_STRESS=1 CAPSTAN_GC_VERIFY=1`; `tests/gc/churn.cap` (about 1 GB of garbage) within 16 MiB; the compiler compiles itself within 64 MiB, and identically when collecting every 500 allocations |
| **N6** whole language | every conformance program and example compiles natively | **done**: 86 of 86, identical; crypto cross-verified with the C build |
| N7 retire C | tools, Shroud and the test programs run natively on Linux; the C backend remains only as the differential oracle; macOS and Windows targets | the language server and the formatter run natively and pass their own test drivers |

`tests/run.sh` reports the current coverage on every run ("N of M conformance
programs and examples compile natively and behave identically").

## What a native program looks like

- **Values.** Integers, booleans (0 or 1) and references to heap objects are one
  64-bit word. Since #1061, scalar optionals (`int?` and `bool?`) in locals and struct
  fields are two words (value and presence); parameters, results and payloads retain
  the one-word boxed ABI, with `none` represented by 0 and conversions at boundaries.
  Strings are `[length][bytes][NUL]`; lists are `[length][capacity][items]`;
  struct fields follow declaration order, with two words for each scalar optional.
- **Calls.** Arguments are pushed left to right; the result returns in `rax`; the
  caller removes the arguments. Temporaries live on the stack, so operands are always
  evaluated left to right, as the language requires.
- **Checks.** Every run-time check the C backend makes is made here, with the same
  message, CWE and status 101: overflow in `+ - * / << unary -`, division by zero,
  shift counts, list and string indexes, slices, `char_str`, allocation limits, and the
  bounds on `args()` and `read_file()`. The C backend's range analysis may leave out a
  check it has proved cannot fail; the native backend keeps every check.
- **Deep recursion** stops with the C runtime's CWE-674 message: each function
  compares the stack pointer with a limit derived from `RLIMIT_STACK` at start-up.
  What the program printed before is written out first, as at every other stop.
- **Memory.** A garbage-collected heap (below), reserved at start-up to the C
  runtime's heap limit (`CAPSTAN_MAX_HEAP`, or three quarters of physical memory);
  exceeding it stops the program with the same CWE-400 check. The standard output
  and input buffers are mapped beside the heap and the environment is read on the
  start-up heap, so the limit counts only what the program allocates, from one
  byte up. If the address space refuses the heap, its bitmap or its mark stack,
  start-up gives back what it reserved and tries half, down to 1 MiB; a program
  that then runs out of that smaller heap stops with `capstan: out of memory`,
  status 102, as the C runtime does when the system refuses memory, not with the
  limit's CWE-400.
- **Pages.** Code is mapped read+execute, data read+write, and the stack is not
  executable: no page is ever both writable and executable.
- **Unsupported constructs are refused.** A program using something the backend
  cannot compile yet gets an error naming it, and no executable is written.

## The collector

Precise, non-moving mark and sweep, written in Capstan (`lib/native/rt.cap`, "the
collector"), following `docs/architecture/NATIVE-CAPSTAN-GC.md`: no conservative stack
scanning, and no word is treated as a reference unless the compiler says it is one.

- **Objects** are `[descriptor | mark bit][size][payload]`. The descriptor, emitted by
  the compiler for each struct, enum variant, grant and policy-argument record, says
  which payload words are references; strings and boxes have none; a list's element
  array is all references or none, according to its element type.
- **Frames.** Every frame keeps a descriptor at `[rbp - 8]` listing its reference slots
  and parameters, which are zeroed on entry. Every call records a **safepoint**: its
  return address and which of the words pushed on the stack at that moment are
  references. The collector walks the frame-pointer chain and reads exactly those
  words, plus a table of data words that hold references (constants, buffers).
- **Defence in depth.** A block-start bitmap means a word is followed only if it is
  the start of a live block, so a mistake in the maps could keep garbage alive but
  never make the collector touch something that is not an object.
- **Allocation** is a machine-code fast path (an exact-size free block, or bumping);
  everything else is Capstan: free lists by size, splitting of larger blocks (when no
  small block serves, about 256 bytes are taken from the large list at once and cut into
  blocks of the size asked, so the search is paid once for the group), and a
  collection once max(4 MiB, live bytes) have been allocated since the last, so the
  heap stays within about twice the live data. Near a heap limit the collection comes
  sooner, after half of what is left above the heap: blocks are never moved, so the top
  of the heap is kept free for a block larger than any hole. Short runs of dead blocks keep their
  sizes for exact reuse; runs of 4 KiB or more merge. Once more than an eighth of the heap
  limit is bumped, a run of two or more blocks also merges when its blocks average more than
  48 bytes, or when it is longer than 256 bytes and its block sizes differ by more than 16,
  so that the holes between long-lived blocks can serve requests larger than any one dead
  block, while runs of short strings of about one size keep the sizes they will be asked for
  again; while such merged blocks of 512 bytes or less exist (a fixed word of its own,
  RT_D_MERGED), the allocator's fast path splits them (through the slow path) before it grows
  the heap. Every block is at least 24 bytes: emit_alloc clamps the block size before the
  fast path reads the free-list head for it.
  A run at the top of the heap is returned to the bump pointer.
- `CAPSTAN_GC_STRESS=N` collects every N allocations; `CAPSTAN_GC_STATS` prints the
  same summary line as the C runtime at exit. When the heap limit is reached, a small
  reserve beyond it is used to report the CWE-400 check; the summary line at exit is built
  in the same reserve, so a program that ends with its heap at the limit still reports it.
- Collection is generational (docs/architecture/GENERATIONAL-GC.md): marks are sticky, a
  minor collection starts from the blocks the write barrier remembered (header bit 1, kept on
  the mark stack between collections). `CAPSTAN_GC_GEN=0` makes every collection full;
  `CAPSTAN_GC_GEN_VERIFY=1` checks invariant (I) and compares each minor collection with a
  full mark. The summary line reports `minor=` and `full=` counts.
- `CAPSTAN_GC_VERIFY` (native only, for testing) checks root completeness while a program
  runs: freed blocks are quarantined, not reused. Each is marked as freed, its payload
  filled with a pattern. If a later collection reaches one through a recorded root, an
  earlier collection missed a reference to it, and the program stops with a CWE-416
  check; a program that reads one sees the pattern (a wrong value or a fault on the
  address), which the differential tests catch. The heap only grows in this mode.
- The collector's own code allocates nothing, and reaches memory only through two
  intrinsics (`rt_peek`, `rt_poke`) that the compiler refuses to compile anywhere but
  in `lib/native/rt.cap` (CWE-284).

Compared with the C collector on the same work: compiling the compiler peaks at
39 MB of heap (C: 28 MB), and `tests/gc/churn.cap` at 6 MB.

Marking is one loop over the mark stack, with the heap bounds read once, and the sweep
links short runs of dead blocks onto the free lists itself; both check every word they
touch against bounds shown once for the loop, and `tests/native/checked_collector.py`
plants a fault for each of those checks. Instructions (cachegrind, x86-64) with the runtime
of `main` at 9f2a52c1 and with the allocator changes, the program and its output unchanged:

| Program | Before | After | Change |
|---|---|---|---|
| the compiler compiling itself to C | 57.48e9 | 33.21e9 | −42% |
| `bench/alloc.cap` | 16.51e9 | 8.17e9 | −51% |
| `bench/strings.cap` | 28.68e9 | 18.39e9 | −36% |
| `tests/native/map_remove_all.cap` | 8.15e9 | 6.22e9 | −24% |
| `tests/gc/churn.cap` | 82.71e9 | 39.35e9 | −52% |

Last-level cache misses and peak RSS are within about 1% of before in each, and L1 data
misses too, except in `map_remove_all.cap` (−3%) and `churn.cap` (−4%). `tests/native/map_remove_after_peak.cap`, which took more
than a minute before (each removal was linear in the map's past peak size), takes 7.18e9.

## Secrets and cryptography

`hash`, `hash_verify`, `hash_password`, `verify_password`, `needs_rehash`,
`secret_env` and `secret_eq` are Capstan in `lib/native/rt.cap`, mirroring the C
runtime: algorithm-tagged SHA-256; PBKDF2-HMAC-SHA256 at 600,000 iterations with a
16-byte salt from `getrandom` (status 103 without secure randomness); the exact
123-byte record format and parser; constant-time comparison. The hashing is
`lib/crypto.cap` (checked against the published vectors and hashlib), included with
an `rt_c_` prefix. `tests/native/crypto.cap` checks that hashes match the C build,
that a record made by either build verifies in the other, and that both reject the
same malformed records. `secret_env` copies only the value out of the environment, and
the collector wipes every block it frees, so secret material does not linger in freed
memory (the C runtime wipes only secret allocations).

## Enums, policies and grants

An enum value is a tag word followed by the payload words of its variant (variants
share the payload slots). `match` is a chain of tag tests, like the C backend's
if/else chain; a `match` with no `else` that meets an impossible tag stops with the
C runtime's CWE-617 check. `==` and `!=` compare variants.

A grant records its policy, the struct arguments in their roles (at most eight, as
in the C runtime) and the value of every argument. A protected function checks, at
entry and with the C backend's messages, that the grant came from its policy
(CWE-863), that each struct argument is the object the policy saw in that role and
each other argument has the value it saw (CWE-639), and then evaluates the policy
again on those arguments, so a grant whose conditions have since changed is refused
(CWE-367).

## The runtime, and where it is written

The native runtime is in two parts.

1. **`lib/native/rt.cap`, in Capstan.** The validators (`validate_ident`,
   `validate_int`), the escapes (`escape_c`, `escape_log`), `read_file`, `args`, the
   panic message, and the start-up checks of `CAPSTAN_MAX_HEAP` and
   `CAPSTAN_GC_STRESS`. This is ordinary checked Capstan: its own arithmetic, indexes
   and slices are checked like any program's. Each function names the C runtime
   function it mirrors, and `tests/run.sh` compares them on real sources and random bytes.
   `Map` is here too: keys in insertion order, an open-addressing index, and
   SipHash-1-3 under a random per-process key (getrandom), as in the C runtime, so
   chosen keys cannot be made to collide (CWE-407); it is checked against an
   independent model that reproduces the published SipHash vectors. Each key's
   hash is kept, and `remove` marks the entry dead in constant time (dead entries
   are squeezed out when they are half of the map), as in the C runtime.
   `escape_log`, `escape_html` and `read_line` build their result from slices of
   the input (text that needs no escape is returned as it is), so untrusted input
   costs memory close to the size of the result. So are list
   `insert`, `remove_at`, a stable merge sort, and `write_file`; `escape_html`,
   `escape_csv` (with the spreadsheet-formula guard, CWE-1236), `escape_json`,
   `validate_path`, `validate_range`, `taint_char`, `read_line`, `read_bytes`, and the
   `sql_query` and `run` demonstration sinks. The host-I/O builtins used by Shroud's
   Wayland window (`host_display`, `display_send`, `shm_create` and the rest;
   [SHROUD-LINUX-HOST.md](SHROUD-LINUX-HOST.md)) are here too, mirroring the C
   runtime's host section: deadlines, retries, the HostError mapping and the
   parsing of received control messages are Capstan, over eleven one-call
   intrinsics (`socket`, `connect`, `fcntl`, `sendmsg`, `recvmsg`, `poll`,
   `clock_gettime`, `memfd_create`, `ftruncate`, `pwrite64`, and a pixel-packing copy).
2. **Machine-code routines, emitted by `compiler/native.cap`.** The small core that
   Capstan cannot express in itself: the bump allocator, string and list primitives
   (`concat`, equality, `slice`, `join`, `push`, `pop`, `clear`), `int_to_str`,
   buffered output, and the system calls. The declarations in `rt.cap` marked
   `INTRINSIC` have bodies there only for the checker; the backend substitutes these
   routines, and does so only for those exact names, declared in that file.

There is no hand-written assembly and no C anywhere in a native executable. The
trusted computing base is the compiler (as for the C backend) plus the machine-code
routines in `native.cap`, which are generated by reviewable Capstan code and tested
against the C runtime.

## Counting executed instructions

`capstan native --x64 --count-instructions` (`capstanc native --count-instructions`) builds an
instrumented image that reports, as the last line of its standard error at exit, exactly how many
instructions it executed in its own image:

```
count: instructions=1015279273
```

It replaces valgrind's instruction count (cachegrind's `Ir`), which can no longer run a Capstan
program: ASLR and DEP are mandatory, valgrind's code cache is writable and executable, and no
switch turns the check off (decisions 12 and 13 of 15 December 2026). The instrumented image runs with
ASLR and DEP on, has no writable and executable memory, and is deterministic. The choice is made
when the program is compiled; nothing at run time turns it on or off, and an image built without
the flag is byte-for-byte what it was before the flag existed.

**What is counted.** Every instruction the image executes, from its first at the entry point to
the `exit_group` system call, that one included: the program, the machine-code routines, the
runtime in `lib/native/rt.cap` (compiled by this backend like the program), and the collector. A
system call counts as one instruction; what the kernel does is not counted, and nothing outside
the image runs (no vDSO, no dynamic loader). Each iteration of a `rep`-prefixed string instruction
counts as one (at least one per execution), as a single-stepping debugger and cachegrind count
them, so a copy of n bytes costs n. The instrumentation and the report are not counted. The
figure is exactly what single-stepping the uninstrumented image with ptrace or gdb `stepi`
counts, with ASLR on (`tests/native/icount.py`).

**How.** Every basic block starts with an increment of its own 8-byte counter (`push rax; mov
rax, [rip + c]; lea rax, [rax + 1]; mov [rip + c], rax; pop rax`), which changes no flag and no
register, so it can stand where flags are live. Blocks end after every jump, conditional jump,
call, return, system call and `ud2`, and before every label, so control enters a block only at its
increment (a call returns to the next block's increment, and the collector's safepoint table names
that address). Before a `rep` instruction, `rcx - 1` is added to a separate counter (skipped by
`jrcxz` when `rcx` is 0); after `repe cmpsb`, which can stop early, the count left in `rcx` is
taken off again (`not rcx` and `lea`, again without touching the flags). When the code is
complete, the backend decodes it (`ic_decode`, a length decoder for the instructions it emits)
and counts each block's instructions, leaving out the instrumentation. The build fails, rather
than miscounting, if an instruction cannot be decoded, if a branch does not end its block, if a
branch target or a safepoint is not a block's increment, or if a `rep` instruction has no
accounting. The weights are written to the sealed data; the counters follow the data as zeroed
memory (the program header's size covers them, the file holds none of them), outside every range
Seachest seals, because they change at run time. At every way out (main's result, `exit()`, a
failed run-time check, a stack overflow, the heap limit, no randomness) the report routine sums
count × weight over the blocks and adds the `rep` counter, then writes the line from a buffer on
the stack: it allocates nothing, so it works with the heap full.

**Determinism.** The figure depends only on the program, its input (arguments, standard input,
files) and its environment, never on ASLR, the machine or its load. The start-up code reads the
environment (for the `CAPSTAN_` settings), so its size changes the figure: the benchmark gate
runs with exactly `CAPSTAN_MAX_HEAP=1G` and nothing else. Three things a program can do make the
figure vary between runs by design: reading the clock, reading randomness (`os_random_bytes`,
Seachest's DRBG), and Seachest's jitter entropy source, whose calibration loops on timing; a
program that uses them is measured for its other work only. The same holds for `Map`, which
hashes with SipHash under a random per-process key (CWE-407): its probe sequences, and with them
the figure, vary from run to run (by about 0.02% for a map-heavy program). **An instrumented
image keeps every protection of a plain one** (decision 19: no build mode may weaken a
protection), so the key stays random, and a benchmark whose count is gated does not use `Map`
(`bench/strings.cap` compares words with a table indexed by number). `--count-instructions` can
be combined with `--release`; it is refused with `--kernel` and with any other command than
`native`.

**Cost.** An instrumented image runs about twice as long as the plain one, and its text is about
twice the size (20 bytes per block).

## How it is tested

`tests/run.sh`, section "native backend":

- every conformance program and example that the backend accepts, built both ways,
  identical on all three output channels, including the programs that are meant to
  stop (stack overflow, heap limit, bad environment settings);
- `tests/native/features.cap` (structs, optionals, lists, strings, recursion, signed
  division and shifts, escapes, validators) and `tests/native/checks.cap` (each of 18
  run-time checks made to fail in turn);
- `tests/native/unsupported.cap`: refusal with a diagnostic and no executable;
- **N1**: `tests/native/lexdump.cap` with `compiler/ast.cap` and `compiler/lexer.cap`,
  over every `.cap` file in the repository; with `--full`, also over randomly
  corrupted sources (bad escapes, invalid UTF-8, Trojan Source characters);
- `tests/io`: standard input and files against their expected output;
- the language server and the formatter, compiled natively, against their own test
  drivers (LSP sessions and fuzzed framing; whitespace fuzz);
- **N5**: every conformance program and example collecting at every allocation;
  `churn` within 16 MiB; the compiler compiling itself within 64 MiB (and, with
  `--full`, collecting every 500 allocations);
- `--count-instructions`: every conformance program and example (except the two built with
  `--release`) instrumented as well, with exactly the plain build's output, messages and status
  and one count line added; `tests/native/icount.py`: the figure equals single-stepping the plain
  image with ptrace (ASLR on) for loops, string copies and comparisons, collections (minor and
  full), main's result, `exit()`, a failed check, a bad exit status and a stack overflow; a loop
  of n iterations counts c + k·n exactly; runs and builds are reproducible; refusals hold;
- **N2**: the natively compiled compiler against the C-built one, `check` and
  `build`, on every test, example, library and tool source;
- **N3** and **N4**: the native compiler's C output for its own source, the native
  fixpoint, and the Python seed emitting the same executable.

## Speed

Unoptimised: no register allocation and every check kept. On the N1 workload the
native lexer takes about twice as long as the C build at `-O2` (202 ms against
107 ms for 80 files). Its executable is smaller (62 KB against 79 KB) and has no
dependencies.

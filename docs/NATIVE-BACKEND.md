# The native backend

`compiler/native.cap` turns a checked Capstan program straight into an x86-64
Linux executable. No C compiler, assembler, linker or C library is involved: the
compiler writes the ELF file itself, and the program makes its own system calls.

```sh
capstan native --x64 program.cap -o program      # or: capstanc native -o program --rt lib/native/rt.cap program.cap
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

`capstanc native --program -o NAME.cap` builds a program that such a kernel runs in user mode, in memory
of its own. The output is Capstan source: a function `NAME_image()` that returns the program's image, to be
given to the kernel's build like any other file. A program is made for no fixed address. The compiler links
it twice, for two places, and writes down every position where the two differ, so that the kernel can put it
anywhere. Only the functions that a program can reach are in it, and one that uses Seachest is refused for
now. What a program may ask of the kernel is in `kernel/helm/ask.cap`; how it is kept in is described in
[the robot RFC](schooner/RFC-schooner-robot.md), section 6.2. The code is in `compiler/native_schooner.cap`.

With `--arm64` both are made for a 64-bit ARM processor, and only for Schooner: there is no Linux target for ARM.
For Macs with ARM processors there is `--macos`, described in [NATIVE-MACOS.md](NATIVE-MACOS.md).
`compiler/native_arm.cap` writes each of the backend's operations in ARM instructions, and
`compiler/native_schooner_arm.cap` has what the kernel does differently there (section 9.1 of the same RFC).
`tests/helm/arm.py` holds programs built this way against the same programs on x86-64.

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
- **ASLR and DEP** (decisions 4 and 5 of 15 December 2026). Before anything else, on the
  start-up heap, `rt_platform_check` (`lib/native/rt.cap`) checks the process and the program
  refuses to run, with `capstan: refusing to run: ...` and status 104, as the C runtime does
  (`runtime/capstan_platform.h`): when the personality (the `personality` system call) has `ADDR_NO_RANDOMIZE`, or any flag outside
  the C runtime's allow-list
  (`setarch -R`) or `READ_IMPLIES_EXEC`; when `/proc/sys/kernel/randomize_va_space` is not 2 (full randomisation: decision 6 of 15
  December 2026);
  when its own program headers (read where the executable is mapped, through the checked
  accessor `rt_image_word`) have a
  writable and executable `PT_LOAD`, an executable `PT_GNU_STACK` or none, or a `PT_INTERP` or
  `PT_DYNAMIC` (a native executable loads no library, so none without DEP can be called); or
  when any line of `/proc/self/maps` is both writable and executable, or the stack is
  executable. What it cannot read is refused, and so is a maps file over 128 KiB (with status
  104, before the start-up heap could run out). Each check works on a value and is tested on its
  own, and removing any of them fails `tests/platform/native_checks.py`. It reads no `/proc/self` file of mode 0400, which a
  set-user-ID process cannot read, so set-user-ID programs are checked in full and run. The Helm kernel target makes no such check.
  `bin/capstan native` also checks the executable it writes (`tools/aslr_dep_check.py
  --native`) and keeps none that fails.
  **Not yet done: position independence.** The executable is `ET_EXEC`, with its code at
  0x400000 and its data at 0x10000000; only its stack, heap and buffers are randomised. Code
  addresses data by absolute immediates and the collector's tables hold absolute addresses, so
  a position-independent executable needs RIP-relative addressing throughout the backend and a
  start-up relocation of the data's address words (outside the sealed image Seachest hashes).
  Until then the native backend does not meet §15.1 of the specification in full (Annex E.1.2).
  The CCAM routes (`capstan native` without `--x64`, and `--direct`) have no runtime of their own;
  they start with the same checks in `runtime/capstan_startup_x64.s` (decision 17), which the
  driver links as the entry point of the assembler route and appends to a `--direct` image
  (`tools/ccam_startup.py`). `tools/aslr_dep_check.py --ccam` refuses a CCAM executable whose
  entry point is not that code; `tests/platform/test_ccam_startup.c`, `mutate_ccam_startup.py` and
  `ccam_startup.py` test each check and both routes.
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
- `CAPSTAN_GC_VERIFY` (for testing; the C runtime has it too, as a quarantine of freed blocks
  checked for writes at every collection, except that those `CAPSTAN_GC_STRESS` forces check only
  once the quarantine has doubled, and at exit, `runtime/capstan_gc.h`) checks root completeness while a program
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

## Actors

A program with actors (`docs/architecture/CONCURRENCY-ACTORS-V1.md`) runs on the runtime's "actors" section,
on as many threads as the machine has processors, or as `CAPSTAN_WORKERS` says. Each actor has a heap of its own with its declared limit, which the collector above handles
one at a time. The compiler writes a table for each actor: its limits, its handlers, and where in their
arguments a link, credit, reply, budget, `Secret` or host handle can be. A message is a copy of its
arguments with their aliases and cycles. The copier needs nothing from the compiler: every block's
descriptor says where its references are. Function calls and loop turns count steps in a program with
actors, and only there. Input, timers and the network are waited for with one `poll`, and a file operation is done
by a thread that has nothing else to do.

**Threads.** Each thread has a stack with a guard page below it and its own copy of the runtime's fixed words, which
`fs` points at. So each has one heap in use, and no heap is in use on two threads. A program without actors has one copy,
at a fixed address, and pays nothing for this. Everything that threads share is changed by the owner of one lock: queues,
mailboxes, credits, budgets and what heaps have promised to messages. A handler runs without the lock, on its own heap.
So does a file operation, the copying of a message of more than 64 KiB, and a collection. A handler that fills its heap
claims more of it a part at a time, so that a message on its way to the same actor finds the room it was
promised. A thread with nothing to do sleeps in `futex`, and one of them in `poll`; neither can be reached from a program. A
failed check stops the whole program from whichever thread finds it, and one of them is reported.

**Memory order.** The runtime relies on this much of x86-64, and on nothing else:

| Step | Instructions | What it relies on |
|---|---|---|
| Take the lock | `lock cmpxchg`, or `xchg` once others wait | one indivisible step; no later read or write is done before it |
| Give the lock up | `xchg` | the same, and every earlier write is seen by whoever reads what it wrote |
| Look whether the lock is free before taking it | plain load | nothing: only a hint |
| Whether this thread has the lock | plain load of the owner's word | a thread sees its own last write to it; no other thread writes this thread's name there |
| Seachest's process flags | `lock cmpxchg` | one indivisible step, so no flag is lost |
| Sleep until there is work | `futex` on a word changed under the lock | the kernel compares and sleeps in one step |

What each instruction does to the word and the register is proved (`lib/hol/x64atomic.cap`). That it is one step for all
processors, and its order, are assumptions about the processor. `tests/native/litmus.py` tries them on the machine it
runs on, with the same bytes, and shows that the forbidden outcomes do appear once an instruction is taken away. That is
evidence, not proof.

The scheduler makes the same decisions as the C runtime's: with one `CAPSTAN_SCHED_SEED` both print the
same `CAPSTAN_SCHED_TRACE`. A program without actors contains none of this.

**On a Mac**, with an ARM processor, `x26` holds the address of the thread's words instead of `fs`, and libSystem makes the
threads, puts them to sleep and wakes them (`os_sync_wait_on_address`, a comparison and a sleep in one step like `futex`).
An ARM processor may let one thread see another's writes in another order than they were made in, so each step names the
order it needs:

| Step | Instruction | What it relies on |
|---|---|---|
| Take the lock | `casal`, or `swpal` once others wait | acquire: no later read or write of this thread is done before it |
| Give the lock up | `swpal` | release: every earlier write is seen by whoever then takes the lock |
| Look whether the lock is free; whether this thread has it | plain load | as above: nothing but what one word says |
| The words, stack and heap of a new thread | `pthread_create` | what was written before it is seen by the new thread |
| A thread has ended | `stlr` of its last word, read with `ldaddal` | release and acquire: what it wrote is seen by whoever waits for its end |
| Seachest's flags and calibration | `casal` | one indivisible step on one word |

The output's lock is taken and given up with the same instructions. `tests/mac/litmus.py` tries them as the compiler writes
them. The emulator that the automatic tests use has the order of the x86-64 machine below it, so only a real Mac can show
what the test looks for: that the forbidden outcomes never appear, and do appear when the order is taken away. The proofs in
`lib/hol/x64atomic.cap` are about x86-64 alone.

There are no actors in Schooner's kernel or in its programs, on either processor: the compiler refuses them there
(`refuse_actors` in `compiler/checker.cap`).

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
- **N2**: the natively compiled compiler against the C-built one, `check` and
  `build`, on every test, example, library and tool source;
- **N3** and **N4**: the native compiler's C output for its own source, the native
  fixpoint, and the Python seed emitting the same executable.

## Speed

Unoptimised: no register allocation and every check kept. On the N1 workload the
native lexer takes about twice as long as the C build at `-O2` (202 ms against
107 ms for 80 files). Its executable is smaller (62 KB against 79 KB) and has no
dependencies.
